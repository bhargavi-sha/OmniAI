"""Exercise PDF extraction and chunking on small, medium, and large local PDFs."""

from io import BytesIO
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from backend.app import create_app
from backend.app.document_processing.service import chunk_pdf_pages, extract_pdf_pages


class DeterministicEmbeddingModel:
    """Fast deterministic substitute for SentenceTransformer in the Chroma integration test."""

    def encode(self, texts, **_kwargs):
        return np.stack([self._vector(text) for text in texts])

    def encode_query(self, text, **_kwargs):
        return self._vector(text)

    @staticmethod
    def _vector(text):
        vector = np.zeros(384, dtype=np.float32)
        for token in text.casefold().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            vector[int.from_bytes(digest[:4], "little") % 384] += 1
        norm = np.linalg.norm(vector)
        if norm:
            vector /= norm
        return vector


def build_text_pdf(page_texts):
    """Build a minimal text PDF without adding a PDF-writing dependency."""
    page_ids = [3 + (index * 2) for index in range(len(page_texts))]
    font_id = 3 + (len(page_texts) * 2)
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        ("<< /Type /Pages /Kids [" + " ".join(f"{page_id} 0 R" for page_id in page_ids)
         + f"] /Count {len(page_texts)} >>").encode("ascii"),
    ]
    for index, text in enumerate(page_texts):
        page_id = page_ids[index]
        content_id = page_id + 1
        escaped_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 9 Tf 40 750 Td ({escaped_text}) Tj ET".encode("ascii")
        objects.extend([
            (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
             f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>").encode("ascii"),
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream",
        ])
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{object_id} 0 obj\n".encode("ascii"))
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(output)


class PDFChunkingTest(unittest.TestCase):
    def assert_pdf_chunks(self, page_texts, chunk_size, chunk_overlap):
        extracted = extract_pdf_pages(build_text_pdf(page_texts))
        chunks = chunk_pdf_pages(extracted, "sample.pdf", chunk_size, chunk_overlap)
        self.assertTrue(chunks)
        self.assertTrue(all(len(chunk["text"]) <= chunk_size for chunk in chunks))
        self.assertTrue(all(chunk["metadata"]["document_name"] == "sample.pdf" for chunk in chunks))
        self.assertTrue(all(chunk["metadata"]["page_number"] == chunk["page_number"] for chunk in chunks))
        self.assertTrue(all(chunk["start_index"] is not None for chunk in chunks))
        self.assertEqual([chunk["chunk_index"] for chunk in chunks], list(range(len(chunks))))
        return extracted, chunks

    def test_short_pdf_stays_as_a_single_chunk(self):
        extracted, chunks = self.assert_pdf_chunks(["A short paragraph with useful information."], 500, 60)
        self.assertEqual(len(extracted), 1)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0]["page_number"], 1)

    def test_medium_multi_page_pdf_preserves_page_metadata_and_overlap(self):
        pages = [
            "Page one heading. " + ("A sentence with medium document information. " * 35),
            "Page two heading. " + ("A different sentence on the second page. " * 35),
        ]
        extracted, chunks = self.assert_pdf_chunks(pages, 500, 80)
        self.assertEqual(len(extracted), 2)
        self.assertEqual({chunk["page_number"] for chunk in chunks}, {1, 2})
        page_one_chunks = [chunk for chunk in chunks if chunk["page_number"] == 1]
        self.assertGreater(len(page_one_chunks), 1)
        self.assertTrue(any(
            first["text"][-50:] in second["text"]
            for first, second in zip(page_one_chunks, page_one_chunks[1:])
        ))

    def test_large_pdf_produces_embedding_ready_chunks(self):
        pages = [f"Section {index}. " + (f"Topic {index} explains a useful fact. " * 180) for index in range(1, 6)]
        extracted, chunks = self.assert_pdf_chunks(pages, 800, 120)
        self.assertEqual(len(extracted), 5)
        self.assertGreater(len(chunks), 25)
        self.assertTrue(all({"document_name", "page_number", "chunk_index", "start_index"} <= set(chunk["metadata"]) for chunk in chunks))

    def test_overlap_must_be_less_than_chunk_size(self):
        with self.assertRaisesRegex(ValueError, "smaller than chunk_size"):
            chunk_pdf_pages([{"page_number": 1, "text": "some text"}], "sample.pdf", 100, 100)

    @patch(
        "backend.app.ai_services.embedding_service.LocalEmbeddingService._load_model",
        return_value=DeterministicEmbeddingModel(),
    )
    def test_upload_persists_chunks_and_page_metadata(self, _mock_embedding_model):
        with tempfile.TemporaryDirectory() as temp_dir:
            app = create_app({
                "TESTING": True,
                "DATABASE_PATH": str(Path(temp_dir) / "documents.sqlite3"),
                "DOCUMENT_STORAGE_DIR": str(Path(temp_dir) / "pdfs"),
                "PDF_CHUNK_SIZE": 300,
                "PDF_CHUNK_OVERLAP": 50,
            })
            client = app.test_client()
            pdf_bytes = build_text_pdf(["Embedding preparation content. " * 35, "Second source page. " * 30])
            response = client.post("/api/documents/upload", data={
                "file": (BytesIO(pdf_bytes), "Research notes.pdf"),
            }, content_type="multipart/form-data")
            self.assertEqual(response.status_code, 201, response.get_json())
            self.assertGreater(response.json["chunk_count"], 2)
            self.assertEqual(response.json["embedding_dimensions"], 384)

            duplicate = client.post("/api/documents/upload", data={
                "file": (BytesIO(pdf_bytes), "Renamed duplicate.pdf"),
            }, content_type="multipart/form-data")
            self.assertEqual(duplicate.status_code, 200)
            self.assertTrue(duplicate.json["duplicate"])
            self.assertEqual(duplicate.json["id"], response.json["id"])

            document = client.get(f"/api/documents/{response.json['id']}")
            self.assertEqual(document.status_code, 200)
            self.assertEqual(document.json["filename"], "Research_notes.pdf")
            self.assertEqual({chunk["metadata"]["page_number"] for chunk in document.json["chunks"]}, {1, 2})
            self.assertTrue(all(chunk["metadata"]["document_name"] == "Research_notes.pdf" for chunk in document.json["chunks"]))
            self.assertTrue(all(len(chunk["text"]) <= 300 for chunk in document.json["chunks"]))
            self.assertEqual(client.get("/api/documents").json["documents"][0]["chunk_count"], response.json["chunk_count"])

            search = client.post("/api/documents/search", json={
                "query": "embedding preparation content",
                "document_id": response.json["id"],
                "limit": 3,
            })
            self.assertEqual(search.status_code, 200, search.get_json())
            self.assertTrue(search.json["results"])
            self.assertEqual(search.json["results"][0]["metadata"]["document_id"], response.json["id"])

            with patch("backend.app.routes.documents.complete", return_value={
                "text": "The document describes embedding preparation content.",
                "model": "test-local-model",
            }) as generate_answer:
                answer = client.post("/api/documents/ask", data={
                    "document_id": response.json["id"],
                    "question": "What does the document say about embedding preparation content?",
                })
            self.assertEqual(answer.status_code, 200, answer.get_json())
            self.assertTrue(answer.json["grounded"])
            self.assertEqual(answer.json["sources"][0]["document_name"], "Research_notes.pdf")
            self.assertTrue(answer.json["source_pages"])
            prompt = generate_answer.call_args.args[0][1]["content"]
            self.assertIn("[Source", prompt)
            self.assertIn("Embedding preparation content", prompt)

            app.config["RAG_MAX_DISTANCE"] = 0.0
            with patch("backend.app.routes.documents.complete") as generate_unsupported:
                abstention = client.post("/api/documents/ask", data={
                    "document_id": response.json["id"],
                    "question": "Tell me about space travel.",
                })
            self.assertEqual(abstention.status_code, 200)
            self.assertFalse(abstention.json["grounded"])
            self.assertIn("couldn't find", abstention.json["answer"])
            generate_unsupported.assert_not_called()

            restarted_app = create_app({
                "TESTING": True,
                "DATABASE_PATH": str(Path(temp_dir) / "documents.sqlite3"),
                "DOCUMENT_STORAGE_DIR": str(Path(temp_dir) / "pdfs"),
                "CHROMA_DIR": str(Path(temp_dir) / "chroma"),
                "EMBEDDING_MODEL_CACHE_DIR": r"D:\AIModels\OmniAI\embeddings",
            })
            restarted_client = restarted_app.test_client()
            restored_search = restarted_client.post("/api/documents/search", json={
                "query": "embedding preparation content",
                "document_id": response.json["id"],
            })
            self.assertEqual(restored_search.status_code, 200, restored_search.get_json())
            self.assertTrue(restored_search.json["results"])

            deleted = restarted_client.delete(f"/api/documents/{response.json['id']}")
            self.assertEqual(deleted.status_code, 200, deleted.get_json())
            self.assertEqual(restarted_client.get("/api/documents").json["documents"], [])
            self.assertEqual(list((Path(temp_dir) / "pdfs").glob("*.pdf")), [])
            app.extensions["document_embeddings"].close()
            restarted_app.extensions["document_embeddings"].close()


if __name__ == "__main__":
    unittest.main()

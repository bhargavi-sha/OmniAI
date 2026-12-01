"""CPU-only Sentence Transformers embeddings and persistent local Chroma storage."""

from pathlib import Path
import threading
from contextlib import nullcontext

import chromadb
from chromadb.config import Settings

from backend.app.errors import EmbeddingServiceError, InferenceBusyError


class LocalEmbeddingService:
    def __init__(self, model_id, model_cache_dir, chroma_dir, collection_name="omniai_pdf_chunks", inference_gate=None, cpu_threads=4):
        self.model_id = model_id
        self.model_cache_dir = Path(model_cache_dir)
        self.chroma_dir = Path(chroma_dir)
        self.collection_name = collection_name
        self.inference_gate = inference_gate
        self.cpu_threads = max(1, int(cpu_threads))
        self._model = None
        self._client = None
        self._collection = None
        self._model_lock = threading.Lock()
        self._store_lock = threading.Lock()

    def _load_model(self):
        if self._model is not None:
            return self._model
        with self._model_lock:
            if self._model is not None:
                return self._model
            try:
                from huggingface_hub import snapshot_download
                from huggingface_hub.errors import LocalEntryNotFoundError
                from sentence_transformers import SentenceTransformer
                import torch

                torch.set_num_threads(self.cpu_threads)
                self.model_cache_dir.mkdir(parents=True, exist_ok=True)
                try:
                    model_path = snapshot_download(
                        repo_id=self.model_id,
                        cache_dir=str(self.model_cache_dir),
                        local_files_only=True,
                    )
                except LocalEntryNotFoundError:
                    model_path = snapshot_download(
                        repo_id=self.model_id,
                        cache_dir=str(self.model_cache_dir),
                        local_files_only=False,
                    )
                self._model = SentenceTransformer(str(model_path), device="cpu")
                self._model.eval()
                return self._model
            except Exception as exc:
                raise EmbeddingServiceError(
                    f"Could not load the local embedding model '{self.model_id}'. "
                    "On first use, connect to the internet once to download its files; then retry."
                ) from exc

    def _get_collection(self):
        if self._collection is None:
            with self._store_lock:
                if self._collection is None:
                    try:
                        self.chroma_dir.mkdir(parents=True, exist_ok=True)
                        self._client = chromadb.PersistentClient(
                            path=str(self.chroma_dir),
                            settings=Settings(anonymized_telemetry=False),
                        )
                        self._collection = self._client.get_or_create_collection(
                            name=self.collection_name,
                            metadata={"hnsw:space": "cosine", "embedding_model": self.model_id},
                            embedding_function=None,
                        )
                    except Exception as exc:
                        raise EmbeddingServiceError("Could not open the local ChromaDB collection.") from exc
        return self._collection

    def add_chunks(self, document_id, document_name, chunks):
        if not chunks:
            raise EmbeddingServiceError("The document has no chunks to embed.")
        collection = self._get_collection()
        try:
            slot = self.inference_gate.slot("document embedding") if self.inference_gate else nullcontext()
            with slot:
                model = self._load_model()
                vectors = model.encode(
                    [chunk["text"] for chunk in chunks],
                    batch_size=16,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                    device="cpu",
                )
            metadata = []
            for chunk in chunks:
                item = {
                    "document_id": document_id,
                    "document_name": document_name,
                    "page_number": int(chunk["page_number"]),
                    "chunk_index": int(chunk["chunk_index"]),
                    "embedding_model": self.model_id,
                }
                if chunk.get("start_index") is not None:
                    item["start_index"] = int(chunk["start_index"])
                metadata.append(item)
            ids = [f"{document_id}:{chunk['chunk_index']}" for chunk in chunks]
            with self._store_lock:
                collection.upsert(
                    ids=ids,
                    documents=[chunk["text"] for chunk in chunks],
                    embeddings=vectors.tolist(),
                    metadatas=metadata,
                )
            return {"count": len(chunks), "dimensions": int(vectors.shape[1]), "model": self.model_id}
        except (EmbeddingServiceError, InferenceBusyError):
            raise
        except Exception as exc:
            raise EmbeddingServiceError("Could not create or store local document embeddings.") from exc

    def search(self, query, limit=5, document_id=None):
        collection = self._get_collection()
        try:
            count = collection.count()
            if count == 0:
                return []
            slot = self.inference_gate.slot("document search") if self.inference_gate else nullcontext()
            with slot:
                model = self._load_model()
                vector = model.encode_query(
                    query,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                    device="cpu",
                )
            kwargs = {"query_embeddings": [vector.tolist()], "n_results": min(max(1, int(limit)), count)}
            if document_id:
                kwargs["where"] = {"document_id": document_id}
            found = collection.query(**kwargs)
            ids = (found.get("ids") or [[]])[0]
            documents = (found.get("documents") or [[]])[0]
            metadatas = (found.get("metadatas") or [[]])[0]
            distances = (found.get("distances") or [[]])[0]
            return [{
                "id": ids[index],
                "text": documents[index],
                "metadata": metadatas[index],
                "distance": distances[index] if index < len(distances) else None,
            } for index in range(len(ids))]
        except (EmbeddingServiceError, InferenceBusyError):
            raise
        except Exception as exc:
            raise EmbeddingServiceError("Could not search the local document embeddings.") from exc

    def has_document(self, document_id, expected_count=1):
        try:
            found = self._get_collection().get(
                where={"document_id": document_id}, limit=max(1, int(expected_count)), include=["metadatas"]
            )
            return len(found.get("ids") or []) >= max(1, int(expected_count))
        except Exception as exc:
            raise EmbeddingServiceError("Could not check the local document embeddings.") from exc

    def delete_document(self, document_id):
        try:
            collection = self._get_collection()
            with self._store_lock:
                collection.delete(where={"document_id": document_id})
        except Exception as exc:
            raise EmbeddingServiceError("Could not remove the document's local embeddings.") from exc

    def close(self):
        """Release the embedded Chroma client, useful during shutdown and tests."""
        client, self._client = self._client, None
        self._collection = None
        if client is not None:
            try:
                client.close()
            except Exception as exc:
                raise EmbeddingServiceError("Could not close the local ChromaDB client.") from exc

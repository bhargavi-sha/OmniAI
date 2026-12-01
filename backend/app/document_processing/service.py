from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, BadZipFile
from docx import Document
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.app.errors import APIError

_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}


def extract_text(upload, max_bytes=25 * 1024 * 1024, max_pages=500, max_chars=30_000):
    ext = Path(upload.filename).suffix.lower()
    if ext not in _EXTENSIONS:
        raise APIError("Supported document formats are TXT, Markdown, PDF, and DOCX.")
    data = upload.stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise APIError(f"Documents must be {max_bytes // (1024 * 1024)} MB or smaller.", 413, "file_too_large")
    if not data:
        raise APIError("The uploaded document is empty.")
    try:
        if ext in {".txt", ".md"}:
            text = data.decode("utf-8-sig").strip()
        elif ext == ".pdf":
            pages = extract_pdf_pages(data, max_pages=max_pages, max_chars=max_chars)
            text = "\n".join(page["text"] for page in pages).strip()
        else:
            with ZipFile(BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000 or sum(item.file_size for item in entries) > 100 * 1024 * 1024:
                    raise APIError("The DOCX expands beyond the supported size limit.")
            doc = Document(BytesIO(data))
            text = "\n".join(p.text for p in doc.paragraphs if p.text).strip()
        if len(text) > max_chars:
            raise APIError(f"Document text exceeds the {max_chars}-character limit.")
        return text
    except APIError:
        raise
    except BadZipFile as exc:
        raise APIError("Could not read the document; check it is valid and readable.") from exc
    except Exception as exc:
        raise APIError("Could not read the document; check it is valid and readable.") from exc


def extract_pdf_pages(data, max_pages=500, max_chars=1_000_000):
    """Validate a PDF and return its extracted text with one-based page numbers."""
    if not data:
        raise APIError("The uploaded PDF is empty.")
    if b"%PDF-" not in data[:1024]:
        raise APIError("The file is not a valid PDF. Choose a readable PDF document.")
    try:
        reader = PdfReader(BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise APIError("Encrypted PDFs are not supported. Upload an unencrypted PDF.")
        if len(reader.pages) == 0:
            raise APIError("The PDF contains no pages.")
        if len(reader.pages) > max_pages:
            raise APIError(f"PDFs may contain at most {max_pages} pages.")
        pages = []
        total_chars = 0
        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            total_chars += len(text)
            if total_chars > max_chars:
                raise APIError(f"Extracted PDF text exceeds the {max_chars:,}-character safety limit.")
            pages.append({"page_number": page_number, "text": text})
        if not any(page["text"] for page in pages):
            raise APIError("No selectable text was found in this PDF. Scanned image PDFs need OCR, which is not enabled.")
        return pages
    except APIError:
        raise
    except Exception as exc:
        raise APIError("Could not read the PDF. It may be damaged or use unsupported encryption.") from exc


def chunk_pdf_pages(pages, document_name, chunk_size=1000, chunk_overlap=150):
    """Split extracted PDF pages while retaining source page and character offsets."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        add_start_index=True,
    )
    chunks = []
    for page in pages:
        text = page["text"]
        if not text.strip():
            continue
        split_docs = splitter.create_documents(
            [text],
            metadatas=[{"document_name": document_name, "page_number": page["page_number"]}],
        )
        for doc in split_docs:
            start_index = doc.metadata.get("start_index")
            chunks.append({
                "chunk_index": len(chunks),
                "page_number": page["page_number"],
                "start_index": start_index,
                "text": doc.page_content,
                "metadata": {
                    "document_name": document_name,
                    "page_number": page["page_number"],
                    "chunk_index": len(chunks),
                    "start_index": start_index,
                },
            })
    return chunks

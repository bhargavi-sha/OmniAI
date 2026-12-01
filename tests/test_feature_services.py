"""Fast, offline coverage for Flask features and local AI service boundaries."""

from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from backend.app.ai_services.embedding_service import LocalEmbeddingService
from backend.app.ai_services.lm_studio_client import LMStudioClient
from backend.app.audio_processing import service as audio_service
from backend.app.document_processing.service import chunk_pdf_pages, extract_pdf_pages
from backend.app.errors import APIError, LMStudioUnavailable


def test_health_and_loopback_request_guards(client):
    assert client.get("/").status_code == 200
    for feature in ("chat", "documents", "articles", "audio"):
        assert client.get(f"/{feature}").status_code == 200
    assert client.get("/missing-feature").status_code == 404
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/health", headers={"Host": "remote.example"}).status_code == 403
    assert client.get(
        "/api/health", headers={"Host": "localhost", "Origin": "http://remote.example"}
    ).status_code == 403


def test_chat_generates_and_persists_conversation(client, app):
    response = client.post("/api/chat", json={"messages": [{"role": "user", "content": "Explain local AI."}]})
    assert response.status_code == 200
    assert response.json["reply"] == "A locally generated answer."
    conversation_id = response.json["conversation_id"]
    history = client.get(f"/api/chat/conversations/{conversation_id}")
    assert [turn["role"] for turn in history.json["messages"]] == ["user", "assistant"]
    assert client.get("/api/chat/conversations").json["conversations"][0]["id"] == conversation_id
    assert app.extensions["test_local_model"].calls


@pytest.mark.parametrize("payload", [None, {"messages": []}, {"messages": [{"role": "user", "content": "  "}]}])
def test_chat_rejects_invalid_messages(client, payload):
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 400


def test_article_generation_uses_shared_local_model_and_history(client, app):
    response = client.post("/api/articles/generate", json={
        "topic": "Lokale KI", "language": "German", "style": "Informative",
        "length": "short", "audience": "Einsteiger",
    })
    assert response.status_code == 200
    assert response.json["model"] == "test-local-model"
    assert "German" in app.extensions["test_local_model"].calls[-1][0][1]["content"]
    article_id = response.json["id"]
    assert client.get(f"/api/articles/{article_id}").json["language"] == "German"
    assert client.get("/api/articles").json["articles"][0]["id"] == article_id
    assert client.delete(f"/api/articles/{article_id}").json["deleted"]


def test_article_route_rejects_unsupported_language(client):
    response = client.post("/api/articles/generate", json={"topic": "Topic", "language": "French"})
    assert response.status_code == 400


def test_lm_studio_openai_compatible_flow_is_local_and_handles_no_model():
    client = LMStudioClient("http://127.0.0.1:1234/v1", api_key="lm-studio")
    with patch.object(client, "_json_request", side_effect=[
        {"data": [{"id": "qwen-local"}]},
        {"model": "qwen-local", "choices": [{"message": {"content": "Hello"}}]},
    ]) as send:
        result = client.complete([{"role": "user", "content": "Hi"}])
    assert result == {"text": "Hello", "model": "qwen-local"}
    assert send.call_args_list[0].args == ("/models",)
    assert send.call_args_list[1].args[0] == "/chat/completions"
    assert send.call_args_list[1].args[1]["model"] == "qwen-local"

    with patch.object(client, "_json_request", return_value={"data": []}):
        with pytest.raises(LMStudioUnavailable, match="no available model"):
            client.complete([{"role": "user", "content": "Hi"}])
    with pytest.raises(RuntimeError, match="local HTTP /v1"):
        LMStudioClient.validate_base_url("https://api.example/v1")


def test_local_embedding_chroma_persistence_and_rag_sources(app, client):
    service: LocalEmbeddingService = app.extensions["document_embeddings"]
    document_id = "test-document"
    pages = [{"page_number": 1, "text": "The project stores local documents in SQLite and indexes them for retrieval."}]
    chunks = chunk_pdf_pages(pages, "local-notes.pdf", chunk_size=300, chunk_overlap=20)
    service.add_chunks(document_id, "local-notes.pdf", chunks)
    results = service.search("Where are local documents stored?", limit=2, document_id=document_id)
    assert results and results[0]["metadata"]["document_id"] == document_id
    assert "SQLite" in results[0]["text"]

    repo = app.extensions["chat_repository"]
    repo.save_document(document_id, "local-notes.pdf", "generated.pdf", "hash-test", 10, pages, chunks)
    answer = client.post("/api/documents/ask", data={
        "document_id": document_id, "question": "Where are local documents stored?",
    })
    assert answer.status_code == 200
    assert answer.json["grounded"] is True
    assert answer.json["sources"][0]["document_name"] == "local-notes.pdf"
    assert answer.json["source_pages"] == [1]
    assert "SQLite" in app.extensions["test_local_model"].calls[-1][0][1]["content"]


def test_pdf_extraction_rejects_invalid_pdf_and_chunks_keep_pages():
    with pytest.raises(APIError, match="valid PDF"):
        extract_pdf_pages(b"not a PDF")
    chunks = chunk_pdf_pages([
        {"page_number": 2, "text": "A useful document sentence. " * 20},
    ], "sample.pdf", chunk_size=100, chunk_overlap=20)
    assert chunks
    assert all(chunk["metadata"]["page_number"] == 2 for chunk in chunks)


def test_audio_transcription_route_mocks_whisper_and_cleans_temp_files(client, app, monkeypatch, tmp_path):
    model = SimpleNamespace(transcribe=lambda *_args, **_kwargs: (
        iter([SimpleNamespace(text=" Test transcript.")]), SimpleNamespace(language="en")
    ))
    seen_paths = []

    def fake_chunks(path, *_args):
        seen_paths.append(Path(path))
        yield np.zeros(16000, dtype=np.float32), 0, 0.0

    monkeypatch.setattr(audio_service, "_load_model", lambda *_args: model)
    monkeypatch.setattr(audio_service, "_iter_audio_chunks", fake_chunks)
    response = client.post("/api/audio/transcribe", data={
        "file": (BytesIO(b"fake wav payload"), "sample.wav"), "language": "en",
    }, content_type="multipart/form-data")
    assert response.status_code == 200, response.json
    assert response.json["text"] == "Test transcript."
    assert response.json["language"] == "en"
    assert seen_paths and not seen_paths[0].exists()
    assert list((tmp_path / "audio-tmp").iterdir()) == []


def test_audio_rejects_unsupported_format_before_model_use(client):
    response = client.post("/api/audio/transcribe", data={
        "file": (BytesIO(b"data"), "sample.exe"),
    }, content_type="multipart/form-data")
    assert response.status_code == 400

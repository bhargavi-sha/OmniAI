"""Opt-in check against the already-cached local Sentence Transformers model."""

import os
from pathlib import Path

import pytest

from backend.app.ai_services.embedding_service import LocalEmbeddingService


@pytest.mark.local_model
def test_cached_sentence_transformer_generates_local_embeddings_and_searches(tmp_path, monkeypatch):
    if os.getenv("OMNIAI_RUN_LOCAL_MODEL_TESTS") != "1":
        pytest.skip("Set OMNIAI_RUN_LOCAL_MODEL_TESTS=1 to load the cached embedding model.")
    cache_dir = Path(os.getenv("OMNIAI_EMBEDDING_MODEL_CACHE", r"D:\AIModels\OmniAI\embeddings"))
    if not cache_dir.exists():
        pytest.skip(f"Embedding cache not found: {cache_dir}")
    # Ensures this integration check cannot fetch model weights from a remote host.
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")

    service = LocalEmbeddingService(
        model_id="sentence-transformers/all-MiniLM-L6-v2",
        model_cache_dir=cache_dir,
        chroma_dir=tmp_path / "chroma",
        cpu_threads=2,
    )
    try:
        result = service.add_chunks("local-model-check", "offline-check.pdf", [{
            "chunk_index": 0,
            "page_number": 1,
            "start_index": 0,
            "text": "A cached Sentence Transformers model creates local document embeddings.",
        }])
        matches = service.search("How are local document embeddings created?", document_id="local-model-check")
        assert result["dimensions"] == 384
        assert result["count"] == 1
        assert matches and matches[0]["metadata"]["embedding_model"] == service.model_id
    finally:
        service.close()

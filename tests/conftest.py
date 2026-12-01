"""Shared lightweight fixtures: local Chroma with deterministic fake vectors."""

import hashlib

import numpy as np
import pytest

from backend.app import create_app
from backend.app.ai_services.embedding_service import LocalEmbeddingService


class DeterministicEncoder:
    """Stand-in for SentenceTransformer; keeps embeddings deterministic and offline."""

    dimensions = 384

    def _encode_one(self, text):
        vector = np.zeros(self.dimensions, dtype=np.float32)
        for token in text.casefold().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            vector[int.from_bytes(digest[:4], "little") % self.dimensions] += 1.0
        norm = np.linalg.norm(vector)
        if norm:
            vector /= norm
        return vector

    def encode(self, texts, **_kwargs):
        return np.stack([self._encode_one(text) for text in texts])

    def encode_query(self, text, **_kwargs):
        return self._encode_one(text)


class StubLocalModel:
    def __init__(self):
        self.calls = []

    def complete(self, messages, temperature=0.7, max_tokens=1024):
        self.calls.append((messages, temperature, max_tokens))
        return {"text": "A locally generated answer.", "model": "test-local-model"}


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(LocalEmbeddingService, "_load_model", lambda _self: DeterministicEncoder())
    application = create_app({
        "TESTING": True,
        "DATABASE_PATH": str(tmp_path / "omniai.sqlite3"),
        "DOCUMENT_STORAGE_DIR": str(tmp_path / "documents"),
        "AUDIO_TEMP_DIR": str(tmp_path / "audio-tmp"),
        "CHROMA_DIR": str(tmp_path / "chroma"),
        "EMBEDDING_MODEL_CACHE_DIR": str(tmp_path / "models"),
    })
    model = StubLocalModel()
    application.extensions["lm_studio_client"] = model
    application.extensions["test_local_model"] = model
    yield application
    application.extensions["document_embeddings"].close()


@pytest.fixture
def client(app):
    return app.test_client()

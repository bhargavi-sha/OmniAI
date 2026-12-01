import os


def env_int(name, default):
    try:
        return int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc


def env_float(name, default):
    try:
        return float(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number.") from exc


class Config:
    MAX_DOCUMENT_UPLOAD_BYTES = env_int("OMNIAI_MAX_UPLOAD_BYTES", 25 * 1024 * 1024)
    MAX_AUDIO_UPLOAD_BYTES = env_int("OMNIAI_MAX_AUDIO_UPLOAD_BYTES", 25 * 1024 * 1024)
    # Multipart framing overhead is bounded separately; routes enforce the raw file limit.
    MAX_CONTENT_LENGTH = max(MAX_DOCUMENT_UPLOAD_BYTES, MAX_AUDIO_UPLOAD_BYTES) + 1024 * 1024
    LM_STUDIO_BASE_URL = os.getenv("OMNIAI_LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/")
    LM_STUDIO_MODEL = os.getenv("OMNIAI_LM_STUDIO_MODEL", "").strip()
    LM_STUDIO_API_KEY = os.getenv("OMNIAI_LM_STUDIO_API_KEY", "").strip()
    LM_STUDIO_TIMEOUT = env_int("OMNIAI_LM_STUDIO_TIMEOUT", 120)
    OMNIAI_INFERENCE_WAIT_SECONDS = env_float("OMNIAI_INFERENCE_WAIT_SECONDS", 2.0)
    WHISPER_MODEL_SIZE = os.getenv("OMNIAI_WHISPER_MODEL_SIZE", "tiny").strip()
    WHISPER_CACHE_DIR = os.getenv("OMNIAI_WHISPER_CACHE_DIR", r"D:\AIModels\Whisper").strip() or None
    WHISPER_CPU_THREADS = env_int("OMNIAI_WHISPER_CPU_THREADS", 4)
    WHISPER_CHUNK_SECONDS = env_int("OMNIAI_WHISPER_CHUNK_SECONDS", 300)
    MAX_AUDIO_DURATION_SECONDS = env_int("OMNIAI_MAX_AUDIO_DURATION_SECONDS", 14400)
    MAX_DOCUMENT_CHARS = env_int("OMNIAI_MAX_DOCUMENT_CHARS", 30000)
    MAX_CHAT_CHARS = env_int("OMNIAI_MAX_CHAT_CHARS", 12000)
    OMNIAI_DATABASE_PATH = os.getenv("OMNIAI_DATABASE_PATH", "").strip()
    OMNIAI_DOCUMENT_STORAGE_DIR = os.getenv("OMNIAI_DOCUMENT_STORAGE_DIR", "").strip()
    OMNIAI_AUDIO_TEMP_DIR = os.getenv("OMNIAI_AUDIO_TEMP_DIR", "").strip()
    MAX_PDF_PAGES = env_int("OMNIAI_MAX_PDF_PAGES", 500)
    MAX_PDF_EXTRACTED_CHARS = env_int("OMNIAI_MAX_PDF_EXTRACTED_CHARS", 1_000_000)
    PDF_CHUNK_SIZE = env_int("OMNIAI_PDF_CHUNK_SIZE", 1000)
    PDF_CHUNK_OVERLAP = env_int("OMNIAI_PDF_CHUNK_OVERLAP", 150)
    EMBEDDING_MODEL_ID = os.getenv("OMNIAI_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2").strip() or "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_MODEL_CACHE_DIR = os.getenv("OMNIAI_EMBEDDING_MODEL_CACHE", r"D:\AIModels\OmniAI\embeddings").strip() or r"D:\AIModels\OmniAI\embeddings"
    EMBEDDING_CPU_THREADS = env_int("OMNIAI_EMBEDDING_CPU_THREADS", 4)
    CHROMA_DIR = os.getenv("OMNIAI_CHROMA_DIR", "").strip()
    RAG_TOP_K = env_int("OMNIAI_RAG_TOP_K", 5)
    RAG_MAX_DISTANCE = env_float("OMNIAI_RAG_MAX_DISTANCE", 0.9)


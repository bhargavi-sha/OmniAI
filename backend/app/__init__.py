from pathlib import Path
import threading
from urllib.parse import urlsplit
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from backend.app.config import Config
from backend.app.errors import APIError
from backend.app.ai_services.lm_studio_client import LMStudioClient
from backend.app.ai_services.embedding_service import LocalEmbeddingService
from backend.app.ai_services.inference_gate import InferenceGate
from backend.app.database.chat_repository import ChatRepository
from backend.app.errors import ArticleDatabaseError, ChatDatabaseError, DocumentDatabaseError, EmbeddingServiceError, InferenceBusyError
from backend.app.routes import register_routes


def create_app(test_config=None):
    assets = Path(__file__).resolve().parents[2] / "frontend" / "assets"
    app = Flask(__name__, static_folder=str(assets), static_url_path="/assets")
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    database_path = app.config.get("DATABASE_PATH") or app.config.get("OMNIAI_DATABASE_PATH")
    default_database = Path(__file__).resolve().parents[2] / "instance" / "omniai.sqlite3"
    app.config["DATABASE_PATH"] = str(database_path or default_database)
    configured_upload_dir = app.config.get("DOCUMENT_STORAGE_DIR") or app.config.get("OMNIAI_DOCUMENT_STORAGE_DIR")
    app.config["DOCUMENT_STORAGE_DIR"] = str(
        configured_upload_dir or Path(__file__).resolve().parents[2] / "instance" / "documents"
    )
    configured_audio_temp_dir = app.config.get("AUDIO_TEMP_DIR") or app.config.get("OMNIAI_AUDIO_TEMP_DIR")
    app.config["AUDIO_TEMP_DIR"] = str(
        configured_audio_temp_dir or Path(__file__).resolve().parents[2] / "instance" / "audio-tmp"
    )
    app.config["CHROMA_DIR"] = str(
        app.config.get("CHROMA_DIR") or Path(__file__).resolve().parents[2] / "instance" / "chroma"
    )
    chunk_size = int(app.config["PDF_CHUNK_SIZE"])
    chunk_overlap = int(app.config["PDF_CHUNK_OVERLAP"])
    if chunk_size < 1 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise RuntimeError("OMNIAI_PDF_CHUNK_SIZE must be positive and overlap must be non-negative and smaller than the chunk size.")
    if not 1 <= int(app.config["RAG_TOP_K"]) <= 20 or not 0 <= float(app.config["RAG_MAX_DISTANCE"]) <= 2:
        raise RuntimeError("OMNIAI_RAG_TOP_K must be 1-20 and OMNIAI_RAG_MAX_DISTANCE must be between 0 and 2.")
    app.config["MAX_CONTENT_LENGTH"] = int(app.config["MAX_CONTENT_LENGTH"])
    LMStudioClient.validate_base_url(app.config["LM_STUDIO_BASE_URL"])
    app.extensions["lm_studio_client"] = LMStudioClient(
        app.config["LM_STUDIO_BASE_URL"], model=app.config.get("LM_STUDIO_MODEL") or None,
        timeout=app.config["LM_STUDIO_TIMEOUT"], api_key=app.config.get("LM_STUDIO_API_KEY") or None,
    )
    app.extensions["inference_gate"] = InferenceGate(app.config["OMNIAI_INFERENCE_WAIT_SECONDS"])
    app.extensions["chat_repository"] = ChatRepository(app.config["DATABASE_PATH"])
    app.extensions["document_embeddings"] = LocalEmbeddingService(
        model_id=app.config["EMBEDDING_MODEL_ID"],
        model_cache_dir=app.config["EMBEDDING_MODEL_CACHE_DIR"],
        chroma_dir=app.config["CHROMA_DIR"],
        inference_gate=app.extensions["inference_gate"],
        cpu_threads=app.config["EMBEDDING_CPU_THREADS"],
    )
    app.extensions["document_upload_lock"] = threading.Lock()
    try:
        app.extensions["chat_repository"].initialize()
    except ChatDatabaseError:
        app.logger.exception("Chat history database initialization failed")

    @app.errorhandler(APIError)
    def handle_api_error(error):
        return jsonify({"error": error.message, "code": error.code}), error.status_code

    @app.errorhandler(ChatDatabaseError)
    def handle_chat_database_error(error):
        app.logger.error("Chat history database operation failed: %s", error)
        return jsonify({"error": str(error), "code": "chat_database_error"}), 503

    @app.errorhandler(DocumentDatabaseError)
    def handle_document_database_error(error):
        app.logger.error("Document metadata database operation failed: %s", error)
        return jsonify({"error": str(error), "code": "document_database_error"}), 503

    @app.errorhandler(ArticleDatabaseError)
    def handle_article_database_error(error):
        app.logger.error("Article history database operation failed: %s", error)
        return jsonify({"error": str(error), "code": "article_database_error"}), 503

    @app.errorhandler(EmbeddingServiceError)
    def handle_embedding_error(error):
        app.logger.error("Local embedding operation failed: %s", error)
        return jsonify({"error": str(error), "code": "embedding_service_error"}), 503

    @app.errorhandler(InferenceBusyError)
    def handle_inference_busy_error(error):
        response = jsonify({"error": str(error), "code": "inference_busy"})
        response.headers["Retry-After"] = "2"
        return response, 503

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description, "code": error.name.lower().replace(" ", "_")}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled backend error")
        return jsonify({"error": "An unexpected server error occurred.", "code": "internal_server_error"}), 500

    @app.before_request
    def restrict_local_access():
        # Reject DNS-rebinding Host headers and browser cross-origin API requests.
        host = request.host.lower()
        hostname = host.rsplit(":", 1)[0] if host.count(":") == 1 else host
        if hostname not in {"127.0.0.1", "localhost"}:
            return jsonify({"error": "OmniAI is available only on this computer.", "code": "local_only"}), 403
        origin = request.headers.get("Origin")
        if request.path.startswith("/api/") and origin:
            parsed = urlsplit(origin)
            origin_host = (parsed.hostname or "").lower()
            origin_port = parsed.port or (443 if parsed.scheme == "https" else 80)
            request_port = request.environ.get("SERVER_PORT")
            if parsed.scheme != "http" or origin_host != hostname or str(origin_port) != str(request_port):
                return jsonify({"error": "Cross-origin requests are not allowed.", "code": "cross_origin_denied"}), 403

    register_routes(app)
    return app


from backend.app.routes.audio import audio_bp
from backend.app.routes.articles import articles_bp
from backend.app.routes.chat import chat_bp
from backend.app.routes.documents import documents_bp
from backend.app.routes.frontend import frontend_bp
from backend.app.routes.health import health_bp


def register_routes(app):
    for bp in (frontend_bp, health_bp, chat_bp, documents_bp, articles_bp, audio_bp):
        app.register_blueprint(bp)

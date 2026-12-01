from flask import Blueprint, current_app, jsonify, request
from backend.app.ai_services.article_service import generate_article as create_article
from backend.app.errors import APIError, ArticleNotFound

articles_bp = Blueprint("articles", __name__, url_prefix="/api/articles")


@articles_bp.post("/generate")
def generate_article():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise APIError("Request body must be a JSON object.")
    topic = payload.get("topic")
    audience = payload.get("audience", "General readers")
    language = payload.get("language", "English")
    style = payload.get("style", "Informative")
    length = payload.get("length", "medium")
    if not isinstance(topic, str) or not topic.strip() or len(topic) > 2000:
        raise APIError("topic is required and must be at most 2000 characters.")
    if not isinstance(audience, str) or not audience.strip() or len(audience) > 200:
        raise APIError("audience is required and must be at most 200 characters.")
    if not isinstance(language, str) or language not in {"English", "German"}:
        raise APIError("language must be English or German.")
    if not isinstance(style, str) or style not in {"Informative", "Conversational", "Professional", "Persuasive", "Academic", "Narrative"}:
        raise APIError("Choose a supported writing style.")
    if not isinstance(length, str) or length not in {"short", "medium", "long"}:
        raise APIError("length must be short, medium, or long.")
    result = create_article(topic.strip(), audience.strip(), language, style, length)
    saved = current_app.extensions["chat_repository"].save_article(
        topic.strip(), language, style, length, audience.strip(), result["text"]
    )
    return jsonify({
        "article": result["text"], "model": result["model"], "language": language,
        "style": style, "length": length, **saved,
    })


@articles_bp.get("")
def list_articles():
    return jsonify({"articles": current_app.extensions["chat_repository"].list_articles()})


@articles_bp.get("/<article_id>")
def get_article(article_id):
    try:
        article = current_app.extensions["chat_repository"].get_article(article_id)
    except ArticleNotFound as exc:
        raise APIError(str(exc), 404, "article_not_found") from exc
    return jsonify(article)


@articles_bp.delete("/<article_id>")
def delete_article(article_id):
    try:
        current_app.extensions["chat_repository"].delete_article(article_id)
    except ArticleNotFound as exc:
        raise APIError(str(exc), 404, "article_not_found") from exc
    return jsonify({"deleted": True, "article_id": article_id})

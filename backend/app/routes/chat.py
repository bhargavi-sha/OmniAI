from flask import Blueprint, current_app, jsonify, request
from backend.app.ai_services.chat_service import complete
from backend.app.errors import APIError, ChatDatabaseError, ConversationNotFound

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")
_ROLES = {"system", "user", "assistant"}


@chat_bp.post("")
def chat():
    payload = request.get_json(silent=True)
    messages = payload.get("messages") if isinstance(payload, dict) else None
    valid = (isinstance(messages, list) and 1 <= len(messages) <= 50 and all(
        isinstance(m, dict) and m.get("role") in _ROLES
        and isinstance(m.get("content"), str) and m["content"].strip()
        for m in messages
    ))
    if not valid:
        raise APIError("Send 1 to 50 messages with valid roles and non-empty text.")
    total_chars = sum(len(message["content"]) for message in messages)
    max_chars = current_app.config["MAX_CHAT_CHARS"]
    if total_chars > max_chars:
        raise APIError(f"Conversation text exceeds the {max_chars}-character limit.")
    if messages[-1]["role"] != "user":
        raise APIError("The final message must be a user message.")
    conversation_id = payload.get("conversation_id")
    if conversation_id is not None and (not isinstance(conversation_id, str) or not conversation_id.strip() or len(conversation_id) > 64):
        raise APIError("conversation_id must be a valid conversation identifier.")
    temperature, max_tokens = payload.get("temperature", 0.7), payload.get("max_tokens", 1024)
    if not isinstance(temperature, (int, float)) or not 0 <= temperature <= 2:
        raise APIError("temperature must be between 0 and 2.")
    if not isinstance(max_tokens, int) or not 1 <= max_tokens <= 8192:
        raise APIError("max_tokens must be an integer from 1 to 8192.")
    result = complete(messages, float(temperature), max_tokens)
    conversation_id = current_app.extensions["chat_repository"].save_turn(
        conversation_id, messages[-1]["content"], result["text"]
    )
    return jsonify({"reply": result["text"], "model": result["model"], "conversation_id": conversation_id})


@chat_bp.get("/conversations")
def list_conversations():
    return jsonify({"conversations": current_app.extensions["chat_repository"].list_conversations()})


@chat_bp.get("/conversations/<conversation_id>")
def get_conversation(conversation_id):
    try:
        return jsonify(current_app.extensions["chat_repository"].get_conversation(conversation_id))
    except ConversationNotFound as exc:
        raise APIError(str(exc), 404, "conversation_not_found") from exc


@chat_bp.delete("/conversations/<conversation_id>")
def delete_conversation(conversation_id):
    try:
        current_app.extensions["chat_repository"].delete_conversation(conversation_id)
    except ConversationNotFound as exc:
        raise APIError(str(exc), 404, "conversation_not_found") from exc
    return jsonify({"deleted": True})

from pathlib import Path
from flask import Blueprint, abort, send_from_directory

FRONTEND_DIR = Path(__file__).resolve().parents[3] / "frontend"
frontend_bp = Blueprint("frontend", __name__)


@frontend_bp.get("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@frontend_bp.get("/<feature>")
def feature_page(feature):
    if feature not in {"chat", "documents", "articles", "audio"}:
        abort(404)
    return send_from_directory(FRONTEND_DIR, "workspace.html")

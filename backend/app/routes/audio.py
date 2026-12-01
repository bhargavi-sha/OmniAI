from flask import Blueprint, current_app, jsonify, request
from backend.app.audio_processing.service import transcribe
from backend.app.errors import APIError
from io import BytesIO
from werkzeug.utils import secure_filename

audio_bp = Blueprint("audio", __name__, url_prefix="/api/audio")


@audio_bp.post("/transcribe")
def transcribe_audio():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise APIError("Upload an audio file in the file field.")
    safe_name = upload.filename.replace("\\", "/").rsplit("/", 1)[-1]
    if not secure_filename(safe_name):
        raise APIError("The uploaded filename is invalid.")
    max_bytes = int(current_app.config.get("MAX_AUDIO_UPLOAD_BYTES", current_app.config["MAX_DOCUMENT_UPLOAD_BYTES"]))
    content = upload.stream.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise APIError(f"Audio files must be {max_bytes // (1024 * 1024)} MB or smaller.", 413, "file_too_large")
    upload.stream = BytesIO(content)
    language = request.form.get("language", "").strip() or None
    if language and not 2 <= len(language) <= 10:
        raise APIError("language must be a short language code, such as en.")
    return jsonify(transcribe(upload, language=language,
        model_size=current_app.config["WHISPER_MODEL_SIZE"],
        cache_dir=current_app.config["WHISPER_CACHE_DIR"],
        cpu_threads=current_app.config["WHISPER_CPU_THREADS"],
        chunk_seconds=current_app.config["WHISPER_CHUNK_SECONDS"],
        max_duration_seconds=current_app.config["MAX_AUDIO_DURATION_SECONDS"],
        temp_dir=current_app.config["AUDIO_TEMP_DIR"],
        inference_gate=current_app.extensions.get("inference_gate")))

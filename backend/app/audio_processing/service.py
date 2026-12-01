from functools import lru_cache
from pathlib import Path
import re
import tempfile
from contextlib import nullcontext
from backend.app.errors import APIError, InferenceBusyError

_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm", ".mp4"}
_MODELS = {"tiny", "base", "small"}
_SAMPLE_RATE = 16_000
_DEFAULT_CHUNK_SECONDS = 300
_DEFAULT_MAX_DURATION_SECONDS = 4 * 60 * 60
_LANGUAGE_NAMES = {
    "ar": "Arabic", "de": "German", "en": "English", "es": "Spanish",
    "fr": "French", "hi": "Hindi", "it": "Italian", "ja": "Japanese",
    "nl": "Dutch", "pl": "Polish", "pt": "Portuguese", "ru": "Russian",
    "sv": "Swedish", "tr": "Turkish", "uk": "Ukrainian", "zh": "Chinese",
}


def _remove_repeated_boundary(previous_text, next_text):
    """Remove a short repeated phrase caused by the audio overlap between chunks."""
    previous_words, next_words = previous_text.split(), next_text.split()
    normalize = lambda word: re.sub(r"\W", "", word, flags=re.UNICODE).casefold()
    max_overlap = min(24, len(previous_words), len(next_words))
    for size in range(max_overlap, 1, -1):
        if [normalize(word) for word in previous_words[-size:]] == [normalize(word) for word in next_words[:size]]:
            return " ".join(next_words[size:])
    return next_text


def _iter_audio_chunks(audio_path, chunk_seconds, max_duration_seconds):
    """Decode audio incrementally, yielding short float arrays to cap RAM use."""
    try:
        import av
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("Audio decoding dependencies are missing; install requirements.txt.") from exc

    chunk_samples = _SAMPLE_RATE * int(chunk_seconds)
    overlap_samples = _SAMPLE_RATE * 2
    pending, pending_samples = [], 0
    previous_tail = None
    total_samples = 0
    chunk_index = 0

    try:
        with av.open(str(audio_path), mode="r") as container:
            if not container.streams.audio:
                raise ValueError("The uploaded file contains no audio stream.")
            resampler = av.AudioResampler(format="s16", layout="mono", rate=_SAMPLE_RATE)

            def decoded_frames(frame):
                return resampler.resample(frame)

            for frame in container.decode(audio=0):
                for decoded in decoded_frames(frame):
                    samples = decoded.to_ndarray().reshape(-1).astype(np.float32) / 32768.0
                    cursor = 0
                    while cursor < samples.size:
                        if total_samples + min(samples.size - cursor, chunk_samples - pending_samples) > max_duration_seconds * _SAMPLE_RATE:
                            raise APIError(f"Audio recordings may not exceed {max_duration_seconds // 3600} hours.", 413, "audio_too_long")
                        take = min(samples.size - cursor, chunk_samples - pending_samples)
                        pending.append(samples[cursor:cursor + take])
                        pending_samples += take
                        total_samples += take
                        cursor += take
                        if pending_samples == chunk_samples:
                            core = np.concatenate(pending)
                            overlap = previous_tail if previous_tail is not None else np.empty(0, dtype=np.float32)
                            yield np.concatenate((overlap, core)), chunk_index, len(overlap) / _SAMPLE_RATE
                            previous_tail = core[-overlap_samples:].copy()
                            leftover = samples[cursor:]
                            pending = [leftover] if leftover.size else []
                            pending_samples = int(leftover.size)
                            total_samples += pending_samples
                            cursor += pending_samples
                            chunk_index += 1

            for decoded in resampler.resample(None):
                samples = decoded.to_ndarray().reshape(-1).astype(np.float32) / 32768.0
                if total_samples + samples.size > max_duration_seconds * _SAMPLE_RATE:
                    raise APIError(f"Audio recordings may not exceed {max_duration_seconds // 3600} hours.", 413, "audio_too_long")
                pending.append(samples)
                pending_samples += samples.size
                total_samples += samples.size

            if pending_samples:
                core = np.concatenate(pending)
                overlap = previous_tail if previous_tail is not None else np.empty(0, dtype=np.float32)
                yield np.concatenate((overlap, core)), chunk_index, len(overlap) / _SAMPLE_RATE
    except APIError:
        raise
    except Exception as exc:
        raise ValueError("Audio could not be decoded. Check that the file is a supported, readable recording.") from exc

    if total_samples == 0:
        raise ValueError("The uploaded file contains no decodable audio samples.")


@lru_cache(maxsize=1)
def _load_model(size, cache_dir, cpu_threads):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Audio dependency is missing; install requirements.txt.") from exc
    if cache_dir:
        Path(cache_dir).mkdir(parents=True, exist_ok=True)
    try:
        return WhisperModel(
            size,
            device="cpu",
            compute_type="int8",
            cpu_threads=cpu_threads,
            num_workers=1,
            download_root=cache_dir,
        )
    except Exception as exc:
        raise RuntimeError(
            f"Could not load the local faster-whisper '{size}' model. Check its local cache and allow the first model download."
        ) from exc


def transcribe(upload, language=None, model_size="tiny", cache_dir=None, cpu_threads=4,
               chunk_seconds=_DEFAULT_CHUNK_SECONDS, max_duration_seconds=_DEFAULT_MAX_DURATION_SECONDS,
               inference_gate=None, temp_dir=None):
    ext = Path(upload.filename).suffix.lower()
    if ext not in _EXTENSIONS:
        raise APIError("Supported audio formats are WAV, MP3, M4A, FLAC, OGG, WEBM, and MP4.")
    if model_size not in _MODELS:
        raise APIError("Whisper model must be tiny, base, or small.")
    if language is not None and not re.fullmatch(r"[a-z]{2,3}", language.strip().lower()):
        raise APIError("language must be a short language code such as en or de.")
    language = language.strip().lower() if language else None
    if int(chunk_seconds) < 30 or int(max_duration_seconds) < int(chunk_seconds):
        raise APIError("Audio chunk and maximum-duration settings are invalid.", 500, "audio_configuration_error")
    temp_path = None
    try:
        if temp_dir:
            Path(temp_dir).mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix="omniai-audio-", suffix=ext, dir=temp_dir, delete=False) as temp:
            temp_path = temp.name
            upload.save(temp)
        if Path(temp_path).stat().st_size == 0:
            raise APIError("The uploaded audio file is empty.")
        pieces, detected_language = [], language.lower() if language else None
        duration_seconds = 0.0
        model = None
        chunks = iter(_iter_audio_chunks(temp_path, int(chunk_seconds), int(max_duration_seconds)))
        while True:
            try:
                slot = inference_gate.slot("audio transcription") if inference_gate else nullcontext()
                with slot:
                    if model is None:
                        model = _load_model(model_size, cache_dir, int(cpu_threads))
                    audio_chunk, chunk_index, overlap_seconds = next(chunks)
                    segments, info = model.transcribe(
                        audio_chunk,
                        language=detected_language,
                        beam_size=1,
                        vad_filter=True,
                        condition_on_previous_text=False,
                    )
                    chunk_text = " ".join(segment.text.strip() for segment in segments if segment.text.strip())
                    if detected_language is None:
                        detected_language = info.language
            except StopIteration:
                break
            duration_seconds += max(0.0, len(audio_chunk) / _SAMPLE_RATE - overlap_seconds)
            if chunk_index and overlap_seconds and pieces:
                chunk_text = _remove_repeated_boundary(pieces[-1], chunk_text)
            if chunk_text:
                pieces.append(chunk_text)
        language_name = _LANGUAGE_NAMES.get(detected_language, detected_language)
        return {"text": " ".join(pieces).strip(), "language": detected_language,
                "language_name": language_name.title() if language_name else None,
                "duration_seconds": round(duration_seconds, 2), "model": f"faster-whisper/{model_size}"}
    except APIError:
        raise
    except InferenceBusyError:
        raise
    except RuntimeError as exc:
        raise APIError(str(exc), 503, "transcription_unavailable") from exc
    except ValueError as exc:
        raise APIError(str(exc), 422, "transcription_failed") from exc
    except Exception as exc:
        raise APIError("Audio transcription failed; verify the file and try again.",
                       422, "transcription_failed") from exc
    finally:
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)

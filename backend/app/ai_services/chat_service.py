from flask import current_app
from backend.app.errors import APIError, LMStudioError, LMStudioUnavailable


def complete(messages, temperature=0.7, max_tokens=1024):
    try:
        gate = current_app.extensions.get("inference_gate")
        if gate is None:
            return current_app.extensions["lm_studio_client"].complete(messages, temperature, max_tokens)
        with gate.slot("text generation"):
            return current_app.extensions["lm_studio_client"].complete(messages, temperature, max_tokens)
    except LMStudioUnavailable as exc:
        raise APIError(str(exc), 503, "lm_studio_unavailable") from exc
    except LMStudioError as exc:
        raise APIError(str(exc), 502, "lm_studio_error") from exc

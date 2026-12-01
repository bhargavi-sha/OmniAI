import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from backend.app.errors import LMStudioError, LMStudioUnavailable


class LMStudioClient:
    def __init__(self, base_url, model=None, timeout=120, api_key=None):
        self.base_url, self.model, self.timeout, self.api_key = base_url.rstrip("/"), model, int(timeout), api_key

    @staticmethod
    def validate_base_url(base_url):
        parsed = urlsplit(base_url)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or not parsed.path.rstrip("/").endswith("/v1")):
            raise RuntimeError("LM Studio URL must be a local HTTP /v1 URL, e.g. http://127.0.0.1:1234/v1.")

    def _json_request(self, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = Request(self.base_url + path, data=data, headers=headers,
                      method="GET" if data is None else "POST")
        try:
            with urlopen(req, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read(2048).decode("utf-8", errors="replace")
            raise LMStudioError(f"LM Studio returned HTTP {exc.code}: {detail or exc.reason}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise LMStudioUnavailable(f"Cannot reach LM Studio at {self.base_url}. Start its local server and load a model.") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LMStudioError("LM Studio returned invalid JSON.") from exc

    def complete(self, messages, temperature=0.7, max_tokens=1024):
        model = self.model
        if not model:
            models = self._json_request("/models").get("data", [])
            if not models or not models[0].get("id"):
                raise LMStudioUnavailable("LM Studio has no available model. Load a local model first.")
            model = models[0]["id"]
        result = self._json_request("/chat/completions", {
            "model": model, "messages": messages, "temperature": temperature,
            "max_tokens": max_tokens, "stream": False,
        })
        choices = result.get("choices") or []
        content = (choices[0].get("message") or {}).get("content") if choices else None
        if not isinstance(content, str):
            raise LMStudioError("LM Studio returned no text response.")
        return {"text": content, "model": result.get("model", model)}

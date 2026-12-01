"""Serialize local model work so CPU/RAM intensive inference does not overlap."""

from contextlib import contextmanager
import threading

from backend.app.errors import InferenceBusyError


class InferenceGate:
    def __init__(self, wait_seconds=2.0):
        self.wait_seconds = max(0.0, float(wait_seconds))
        self._lock = threading.Lock()

    @contextmanager
    def slot(self, workload):
        if not self._lock.acquire(timeout=self.wait_seconds):
            raise InferenceBusyError(
                f"Local AI is busy with another task. Wait for it to finish, then retry {workload}."
            )
        try:
            yield
        finally:
            self._lock.release()

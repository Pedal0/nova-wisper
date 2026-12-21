from __future__ import annotations

import threading


def __init__(self, timeout: float = 10.0) -> None:
    self.root = None
    self._ready = threading.Event()
    self._error: Exception | None = None
    self._thread = threading.Thread(target=self._run, name="nova-tk", daemon=True)
    self._thread.start()
    if not self._ready.wait(timeout) or self.root is None:
        raise RuntimeError(f"Tk unavailable: {self._error}")

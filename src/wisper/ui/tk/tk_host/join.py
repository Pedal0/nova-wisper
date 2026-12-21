from __future__ import annotations


def join(self, timeout: float | None = None) -> bool:
    self._thread.join(timeout)
    return not self._thread.is_alive()

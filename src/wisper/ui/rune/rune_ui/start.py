from __future__ import annotations


def start(self, timeout: float = 15.0) -> bool:
    """True once the UI said it is ready; False if it did not within `timeout` (or died)."""
    return self._ready.wait(timeout)

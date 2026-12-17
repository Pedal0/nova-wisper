from __future__ import annotations

import numpy as np


def _drain(self, start: int = 0) -> np.ndarray:
    """Return the remaining buffer and clear it."""
    with self._lock:
        self._discard_before(start)
        buf = (
            np.concatenate(self._frames)
            if self._frames
            else np.zeros(0, dtype=np.float32)
        )
        self._frames = []
        self._discarded = 0
    return buf

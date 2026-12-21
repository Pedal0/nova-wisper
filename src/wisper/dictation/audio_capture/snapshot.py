from __future__ import annotations

import numpy as np


def snapshot(self, start: int = 0) -> np.ndarray:
    """Copy the uncommitted tail, releasing frames before the absolute sample offset."""
    with self._lock:
        self._discard_before(start)
        if not self._frames:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(self._frames)

from __future__ import annotations

import numpy as np


def _on_frames(self, indata: np.ndarray) -> None:
    """Called by the sounddevice callback (real-time thread)."""
    if not self._capturing:
        return
    with self._lock:
        self._frames.append(indata.reshape(-1).astype(np.float32, copy=True))

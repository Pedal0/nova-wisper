from __future__ import annotations

import time

import numpy as np


def _commit_chunk(self, seg: np.ndarray, split: int) -> None:
    """Transcribe seg[:split], buffer the text, drop that audio."""
    self._commit(self._decode(seg[:split]), split)
    self._last_partial = ""
    self._next_preview = time.monotonic() + self.partial_interval_sec
    self.overlay.update(self._committed)

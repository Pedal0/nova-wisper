from __future__ import annotations

import numpy as np


def _completed_phrase(self, seg: np.ndarray) -> int:
    """Find a pause even if speech resumed while the previous decode was running."""
    hop = max(1, self.sample_rate // 50)
    frames = seg[:seg.size // hop * hop].reshape(-1, hop)
    if not frames.size:
        return 0
    level = min(self.silence_threshold, float(np.sqrt(np.mean(seg ** 2))) * .1)
    quiet = np.sqrt(np.mean(frames ** 2, axis=1)) <= level
    edges = np.diff(np.r_[0, quiet, 0].astype(np.int8))
    starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
    pauses = ends[((ends - starts) * hop >= self.silence_sec * self.sample_rate)
                  & (starts * hop >= self.sample_rate // 2)]
    return int(pauses[-1] * hop) if pauses.size else 0

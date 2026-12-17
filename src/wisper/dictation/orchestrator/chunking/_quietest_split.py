from __future__ import annotations

import numpy as np


def _quietest_split(self, seg: np.ndarray) -> int:
    """Sample index of the lowest-energy ~0.25s window in the middle of seg.

    ponytail: coarse hop scan — a breath between words is enough of a dip;
    if speech is truly continuous the cut may land mid-word.
    """
    win = int(self.sample_rate * 0.25)
    lo = int(seg.size * 0.3)
    hi = int(seg.size * 0.9) - win
    best, best_rms = seg.size, float("inf")
    for s in range(lo, max(hi, lo + 1), win // 2):
        rms = float(np.sqrt(np.mean(seg[s:s + win] ** 2)))
        if rms < best_rms:
            best_rms, best = rms, s + win // 2
    return best

from __future__ import annotations

import numpy as np


def spans(mask: np.ndarray, gap: int = 0) -> list[tuple[int, int]]:
    """(start, end) of each run of True, runs less than `gap` apart joined."""
    edges = np.flatnonzero(np.diff(np.concatenate([[False], mask, [False]]).astype(np.int8)))
    joined = []
    for start, end in edges.reshape(-1, 2).tolist():
        if joined and start - joined[-1][1] < gap:
            joined[-1] = (joined[-1][0], end)
        else:
            joined.append((start, end))
    return joined

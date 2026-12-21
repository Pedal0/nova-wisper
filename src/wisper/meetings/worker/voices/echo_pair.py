from __future__ import annotations

import re

import numpy as np


def echo_pair(a: dict, b: dict, first: np.ndarray, second: np.ndarray) -> bool:
    """Only flag coincident, matching speech with strong waveform correlation."""
    from scipy.signal import correlate
    if a["source"] == b["source"] or a.get("overlap") or b.get("overlap"):
        return False
    words = lambda text: re.findall(r"\w+", text.casefold())
    if len(words(a["text"])) < 3 or words(a["text"]) != words(b["text"]):
        return False
    size = min(first.size, second.size, 8 * 16000)
    if size < 16000:
        return False
    x, y = first[:size:4], second[:size:4]
    x, y = x - x.mean(), y - y.mean()
    norm = float(np.linalg.norm(x) * np.linalg.norm(y))
    if norm < 1e-8:
        return False
    scores = correlate(x, y, mode="full", method="fft")
    middle = len(x) - 1
    return float(np.max(np.abs(scores[max(0, middle - 2000):middle + 2001]))) / norm >= .7

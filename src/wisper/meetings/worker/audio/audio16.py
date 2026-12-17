from __future__ import annotations

from pathlib import Path

import numpy as np

from wisper.meetings.worker.audio.read_audio import read_audio


def audio16(path: Path, start: float = 0, end: float | None = None) -> np.ndarray:
    samples, rate = read_audio(path, start, end)
    if rate != 16000:
        from scipy.signal import resample_poly
        from math import gcd
        factor = gcd(rate, 16000)
        samples = resample_poly(samples, 16000 // factor, rate // factor)
    return np.ascontiguousarray(samples, dtype=np.float32)

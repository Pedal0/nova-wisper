from __future__ import annotations

import numpy as np


def at_least_half_second(audio: np.ndarray) -> np.ndarray:
    return np.pad(audio, (0, 8000 - audio.size)) if audio.size < 8000 else audio

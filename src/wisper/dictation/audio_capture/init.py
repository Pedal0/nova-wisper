from __future__ import annotations

import threading

import numpy as np
import sounddevice as sd


def __init__(self, sample_rate: int = 16000, device: str = "") -> None:
    self.sample_rate = sample_rate
    self.device = device
    self._frames: list[np.ndarray] = []
    self._discarded = 0
    self._lock = threading.Lock()
    self._capturing = False
    self._stream: sd.InputStream | None = None

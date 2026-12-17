from __future__ import annotations

import threading
from pathlib import Path


def __init__(self, model_dir: str, *, device: str = "cpu", language: str = "auto",
             transcript_mode: str = "clean", num_threads: int = 4, variant: str = "nano") -> None:
    self._dir = Path(model_dir)
    self._device = device
    self._language = None if language == "auto" else language
    self._mode = transcript_mode
    self._threads = num_threads
    self._variant = variant
    self._lock = threading.RLock()
    self._model = self._processor = None
    self._word_times = False
    self.load()

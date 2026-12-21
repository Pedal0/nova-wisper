from __future__ import annotations

from pathlib import Path


def __init__(self, model_dir: str, device: str = "cpu") -> None:
    self._dir = Path(model_dir)
    self._device = device
    self._recognizer: sherpa_onnx.OfflineRecognizer | None = None
    self.load()

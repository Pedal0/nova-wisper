from __future__ import annotations

import numpy as np


def transcribe(self, samples: np.ndarray, sample_rate: int = 16000) -> str:
    return self._run(samples, sample_rate, timed=False)

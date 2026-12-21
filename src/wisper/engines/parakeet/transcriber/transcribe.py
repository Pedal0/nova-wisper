import numpy as np


def transcribe(self, samples: np.ndarray, sample_rate: int = 16000) -> str:
    """samples: float32 mono in [-1, 1]. Returns the text (may be empty)."""
    result = self._result(samples, sample_rate)
    return (result.text or "") if result else ""

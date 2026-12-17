import numpy as np


def transcribe_timed(self, samples: np.ndarray, sample_rate: int = 16000) -> list[tuple[str, float, float]]:
    """(token, start s, duration s) per token; a token starting with a space starts a word."""
    result = self._result(samples, sample_rate)
    return list(zip(result.tokens, result.timestamps, result.durations)) if result else []

from __future__ import annotations

import numpy as np


def transcribe_timed(self, samples: np.ndarray, sample_rate: int = 16000) -> list[tuple[str, float, float]] | None:
    """(" word", start s, duration s) per word, as the Parakeet transcriber gives its tokens.

    None when words cannot be timed (no torchaudio, alignment failure): dictation then splits at pauses.
    """
    if not self._word_times:
        return None
    return self._run(samples, sample_rate, timed=True)

from __future__ import annotations

import numpy as np


def _decode(self, samples: np.ndarray) -> str:
    if not samples.size or not np.any(samples):
        return ""
    previous = self._preview_audio
    if previous is not None and samples.size >= previous.size and np.array_equal(samples[:previous.size], previous):
        tail = samples[previous.size:]
        # Only digital silence is safe to skip; an amplitude cutoff can erase quiet words.
        if not tail.size or (not np.any(previous[-self.sample_rate // 10:]) and not np.any(tail)):
            return self._last_partial
    return self.transcriber.transcribe(samples).strip()

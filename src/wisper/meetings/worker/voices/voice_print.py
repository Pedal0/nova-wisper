from __future__ import annotations

import numpy as np

from wisper.meetings.voices.normalized import normalized
from wisper.meetings.worker.constants import SHORTEST_PRINT


def voice_print(extractor, samples: np.ndarray) -> list | None:
    """The voice print of someone speaking alone, None when it is too short to tell."""
    if samples.size < SHORTEST_PRINT * 16000:
        return None
    try:
        stream = extractor.create_stream()
        stream.accept_waveform(16000, samples)
        stream.input_finished()
        return normalized(extractor.compute(stream)).tolist() if extractor.is_ready(stream) else None
    except Exception:
        return None  # the diarizer's channel still tells who speaks

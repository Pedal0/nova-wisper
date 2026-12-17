from __future__ import annotations

from pathlib import Path

import numpy as np

from wisper.meetings.store.local_audio import local_audio
from wisper.meetings.worker.audio.audio16 import audio16


def audio_window(folder: Path, track: dict, start: float, end: float) -> np.ndarray:
    """Read bounded context across PCM chunks; clock gaps remain silence."""
    result = np.zeros(max(0, round((end - start) * 16000)), dtype=np.float32)
    for chunk in track["chunks"]:
        lo, hi = max(start, chunk["start"]), min(end, chunk["start"] + chunk["duration"])
        if hi <= lo:
            continue
        samples = audio16(local_audio(folder, chunk["file"]), lo - chunk["start"], hi - chunk["start"])
        destination = round((lo - start) * 16000)
        count = min(round((hi - lo) * 16000), samples.size, result.size - destination)
        if count > 0:
            result[destination:destination + count] = samples[:count]
    return result

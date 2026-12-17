from __future__ import annotations

from pathlib import Path
import wave

import numpy as np


def read_audio(path: Path, start: float = 0, end: float | None = None) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wav:
        if wav.getsampwidth() != 2:
            raise ValueError("Audio PCM16 requis")
        rate = wav.getframerate()
        first = min(wav.getnframes(), max(0, round(start * rate)))
        last = wav.getnframes() if end is None else min(wav.getnframes(), max(first, round(end * rate)))
        wav.setpos(first)
        pcm = np.frombuffer(wav.readframes(last - first), dtype="<i2")
        samples = pcm.reshape(-1, wav.getnchannels()).mean(axis=1, dtype=np.float32)
        samples *= 1 / 32768
        return samples, rate

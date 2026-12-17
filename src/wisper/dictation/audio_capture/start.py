from __future__ import annotations

import sounddevice as sd


def start(self) -> None:
    if self._stream is not None:
        self._stream.stop()
        self._stream.close()
        self._stream = None
    with self._lock:
        self._frames = []
        self._discarded = 0
    try:
        self._stream = sd.InputStream(
            device=self.device or None,
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            callback=self._callback,
        )
        self._capturing = True
        self._stream.start()
    except Exception:
        self._capturing = False
        try:
            if self._stream is not None:
                self._stream.close()
        finally:
            self._stream = None
        raise

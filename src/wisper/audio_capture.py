from __future__ import annotations

import threading

import numpy as np
import sounddevice as sd


class AudioCapture:
    """16kHz mono microphone capture. The callback only accumulates frames."""

    def __init__(self, sample_rate: int = 16000, device: str = "") -> None:
        self.sample_rate = sample_rate
        self.device = device
        self._frames: list[np.ndarray] = []
        self._discarded = 0
        self._lock = threading.Lock()
        self._capturing = False
        self._stream: sd.InputStream | None = None

    def _on_frames(self, indata: np.ndarray) -> None:
        """Called by the sounddevice callback (real-time thread)."""
        if not self._capturing:
            return
        with self._lock:
            self._frames.append(indata.reshape(-1).astype(np.float32, copy=True))

    def _callback(self, indata, frames, time, status) -> None:  # noqa: ANN001
        self._on_frames(indata)

    def _discard_before(self, start: int) -> None:
        remaining = max(0, start - self._discarded)
        count = 0
        for frame in self._frames:
            if remaining < frame.size:
                break
            remaining -= frame.size
            self._discarded += frame.size
            count += 1
        del self._frames[:count]
        if remaining and self._frames:
            self._frames[0] = self._frames[0][remaining:].copy()
            self._discarded += remaining

    def snapshot(self, start: int = 0) -> np.ndarray:
        """Copy the uncommitted tail, releasing frames before the absolute sample offset."""
        with self._lock:
            self._discard_before(start)
            if not self._frames:
                return np.zeros(0, dtype=np.float32)
            return np.concatenate(self._frames)

    def _drain(self, start: int = 0) -> np.ndarray:
        """Return the remaining buffer and clear it."""
        with self._lock:
            self._discard_before(start)
            buf = (
                np.concatenate(self._frames)
                if self._frames
                else np.zeros(0, dtype=np.float32)
            )
            self._frames = []
            self._discarded = 0
        return buf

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

    def stop(self, start: int = 0) -> np.ndarray:
        """Clean stop: close the stream and return its uncommitted tail."""
        self._capturing = False
        if self._stream is not None:
            stream = self._stream
            self._stream = None
            try:
                stream.stop()
            finally:
                stream.close()
        return self._drain(start)

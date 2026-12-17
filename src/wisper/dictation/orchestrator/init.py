from __future__ import annotations

import threading
from collections.abc import Callable

import numpy as np


def __init__(
    self,
    audio,
    transcriber,
    overlay,
    injector,
    partial_interval_sec: float = 2.0,
    inject_min_chars: int = 1,
    note_callback: Callable[[str | None], None] | None = None,
    app_callback: Callable[[str], None] | None = None,
    realtime_typing: bool = True,
    silence_sec: float = 0.6,
    silence_threshold: float = 0.01,
    max_chunk_sec: float = 12.0,
    sample_rate: int = 16000,
    live_preview: bool = True,
    error_callback: Callable[[Exception], None] | None = None,
) -> None:
    self.audio = audio
    self.transcriber = transcriber
    self.overlay = overlay
    self.injector = injector
    self.partial_interval_sec = partial_interval_sec
    self.inject_min_chars = inject_min_chars
    self.note_callback = note_callback
    self.app_callback = app_callback
    self.realtime_typing = realtime_typing
    self.silence_sec = silence_sec
    self.silence_threshold = silence_threshold
    self.max_chunk_sec = max_chunk_sec
    self.sample_rate = sample_rate
    self.live_preview = live_preview
    self.error_callback = error_callback
    self._lifecycle_lock = threading.RLock()
    self._cancelled = threading.Event()
    self._capturing = False
    self._partial_stop = threading.Event()
    self._partial_thread: threading.Thread | None = None
    self._offset = 0          # samples already transcribed and dropped
    self._committed = ""      # transcribed chunks, buffered until key release
    self._last_partial = ""
    self._preview_audio: np.ndarray | None = None
    self._next_preview = 0.0
    # Word times available (the model process may still answer None: Cohere without torchaudio).
    self._timed = hasattr(transcriber, "transcribe_timed")
    self._lowercase_next = False  # last cut fell inside a sentence
    self._heard = None            # (tokens, seconds) of the last decode that heard words, from _offset

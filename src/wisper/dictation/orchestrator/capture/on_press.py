from __future__ import annotations

import threading
import time


def on_press(self) -> None:
    # A previous release may still be decoding on the hotkey callback thread.
    if not self._lifecycle_lock.acquire(blocking=False):
        return
    try:
        if self._capturing:
            return
        self._cancelled.clear()
        self._offset = 0
        self._committed = ""
        self._last_partial = ""
        self._preview_audio = None
        self._next_preview = time.monotonic() + self.partial_interval_sec
        self._timed = hasattr(self.transcriber, "transcribe_timed")  # the model may have been switched
        self._lowercase_next = False
        self._heard = None
        self.audio.start()
        self._capturing = True
        self.overlay.show()
        self._partial_stop.clear()
        self._partial_thread = threading.Thread(target=self._partial_loop, daemon=True)
        self._partial_thread.start()
    finally:
        self._lifecycle_lock.release()

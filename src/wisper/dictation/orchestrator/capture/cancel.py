from __future__ import annotations


def cancel(self) -> None:
    """Stop capture/decoding before pausing or quitting; discard pending text."""
    self._cancelled.set()
    self._partial_stop.set()
    with self._lifecycle_lock:
        try:
            if self._capturing:
                self._capturing = False
                self.audio.stop()
        finally:
            self._join_partial()
            self._preview_audio = None
            self.overlay.hide()

from __future__ import annotations

import logging
import time

logger = logging.getLogger(__name__)


def on_release(self) -> None:
    with self._lifecycle_lock:
        if not self._capturing:
            return
        self._capturing = False
        self._partial_stop.set()
        released = time.perf_counter()
        routed = False
        try:
            # Stop the microphone immediately, not after a slow model finishes.
            stopped_offset = self._offset
            samples = self.audio.stop(stopped_offset)
            self.overlay.processing()
            self._join_partial()
            if self._cancelled.is_set():
                return
            self._settle()
            # Parakeet int8 sometimes returns nothing for real speech: keep what the preview showed.
            tail = self._continued(self._decode(samples[self._offset - stopped_offset:]) or self._last_partial)
            full = self._committed + (" " if self._committed and tail else "") + tail
            if not self._cancelled.is_set():
                self.overlay.final(full)
                if self._cancelled.is_set():
                    return
                self._route(full)
                routed = True
                logger.info("Dictation finalized in %.3fs (%d characters)", time.perf_counter() - released, len(full))
        except Exception:
            logger.exception("Final transcription failed; no text injected")
            raise
        finally:
            self._join_partial()
            self._preview_audio = None
            if not routed:
                self.overlay.hide()

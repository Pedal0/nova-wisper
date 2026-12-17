from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)


def _partial_loop(self) -> None:
    # Detect completed phrases promptly even when previews are spaced several seconds apart.
    while not self._partial_stop.wait(min(.1, self.partial_interval_sec)):
        try:
            self._tick_partial()
        except Exception as exc:
            logger.exception("error in partial transcription loop")
            self._cancelled.set()
            self._partial_stop.set()
            failed_thread = threading.current_thread()
            def abort(error=exc):
                with self._lifecycle_lock:
                    # A release may already have cleaned up this capture.
                    if self._partial_thread is failed_thread:
                        self.cancel()
                        if self.error_callback:
                            self.error_callback(error)
            threading.Thread(target=abort, daemon=True).start()
            return

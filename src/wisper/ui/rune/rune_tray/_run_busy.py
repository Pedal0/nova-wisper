from __future__ import annotations

import logging
import threading
from collections.abc import Callable

logger = logging.getLogger(__name__)


def _run_busy(self, busy: str, action: Callable[[], None], on_success: Callable[[], None] | None = None) -> bool:
    """Runs a slow action on a thread; False (and nothing runs) while another one is in progress."""
    with self._lock:
        if self._busy:
            return False
        self._busy = busy
        self.idle.clear()
    self.push()

    def run() -> None:
        try:
            action()
            if on_success:
                on_success()
        except Exception:
            logger.exception("tray action %s failed", busy)
        finally:
            with self._lock:
                self._busy = None
            self.push()
            self.idle.set()

    threading.Thread(target=run, daemon=True).start()
    return True

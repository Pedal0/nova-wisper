from __future__ import annotations

import logging
import threading
from collections.abc import Callable

logger = logging.getLogger(__name__)


def _dispatch(self, fn: Callable[[], None]) -> None:
    # The blocking callback runs in the low-level hook thread and must
    # return fast (Windows drops slow hooks) — heavy work goes to a thread.
    def run() -> None:
        try:
            fn()
        except Exception:
            logger.exception("hotkey callback raised an exception")
    threading.Thread(target=run, daemon=True).start()

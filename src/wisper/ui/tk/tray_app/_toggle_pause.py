from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)


def _toggle_pause(self) -> None:
    if self._pause_busy or self._on_pause_toggle is None:
        return
    self._pause_busy = True
    self._icon.update_menu()
    target_paused = not self._paused

    def run() -> None:
        try:
            self._on_pause_toggle(target_paused)
            self._paused = target_paused
        except Exception:
            logger.exception("pause toggle failed")
        finally:
            self._pause_busy = False
            self._icon.update_menu()

    threading.Thread(target=run, daemon=True).start()

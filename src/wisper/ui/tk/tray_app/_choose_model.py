from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)


def _choose_model(self, key: str) -> None:
    if self._model_busy or self._on_model is None:
        return
    self._model_busy = True
    self._icon.update_menu()

    def run() -> None:
        try:
            self._on_model(key)
        except Exception:
            logger.exception("model switch failed")
        finally:
            self._model_busy = False
            self._icon.update_menu()

    # Loading a model takes seconds: keep the tray responsive.
    threading.Thread(target=run, daemon=True).start()

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _copy(self, text: str) -> None:
    if self._win and self._win.winfo_exists():
        self._win.clipboard_clear()
        self._win.clipboard_append(text)
        logger.debug("Note copied to clipboard")

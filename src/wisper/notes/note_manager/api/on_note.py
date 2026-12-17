from __future__ import annotations

import logging
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)


def on_note(self, text: str | None) -> None:
    """Thread-safe.  text=None → just open notepad.  text=str → save + open."""
    def add_note():
        if text:
            entry = {
                "id": str(uuid.uuid4()),
                "text": text.strip(),
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            self._notes.append(entry)
            if self._save():
                logger.debug("Note saved: %r", text)
        self._open_or_refresh()
    self._schedule(add_note)

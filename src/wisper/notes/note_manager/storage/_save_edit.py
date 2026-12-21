from __future__ import annotations

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def _save_edit(self, note_id: str, new_text: str) -> None:
    for note in self._notes:
        if note.get("id") == note_id:
            note["text"] = new_text
            note["edited_at"] = datetime.now().isoformat(timespec="seconds")
            break
    if self._save():
        logger.debug("Note edited: %r", new_text)
        self._refresh_list()

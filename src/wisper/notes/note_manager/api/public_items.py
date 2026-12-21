from __future__ import annotations

from datetime import datetime

from wisper.notes.stamp import stamp


def public_items(self) -> list[dict]:
    """Newest first, with display dates; what the Rune UI receives."""
    now = datetime.now()
    return [{"id": n.get("id", ""), "text": n.get("text", ""), "stamp": stamp(n.get("created_at", ""), now)}
            for n in reversed(self._notes)]

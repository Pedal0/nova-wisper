from __future__ import annotations

from datetime import datetime

from wisper.notes.constants import _MONTHS


def stamp(created_at: str, now: datetime) -> str:
    """The note's date as the Rune Notes window shows it; empty for a legacy note without one."""
    try:
        when = datetime.fromisoformat(created_at)
    except (TypeError, ValueError):
        return ""
    clock = when.strftime("%H:%M")
    days = (now.date() - when.date()).days
    if days == 0:
        return f"Aujourd’hui, {clock}"
    if days == 1:
        return f"Hier, {clock}"
    year = "" if when.year == now.year else f" {when.year}"
    return f"{when.day} {_MONTHS[when.month - 1]}{year}, {clock}"

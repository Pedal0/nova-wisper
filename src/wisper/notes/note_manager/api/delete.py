from __future__ import annotations



def delete(self, note_id: str) -> None:
    """Thread-safe: a deletion from the Rune Notes window."""
    self._schedule(lambda: self._delete(note_id))

from __future__ import annotations



def edit(self, note_id: str, text: str) -> None:
    """Thread-safe: an edit from the Rune Notes window."""
    self._schedule(lambda: self._save_edit(note_id, text.strip()))

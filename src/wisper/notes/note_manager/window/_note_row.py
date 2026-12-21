from __future__ import annotations

from datetime import datetime
import tkinter as tk

from wisper.notes.constants import _NOTE_BG


def _note_row(self, entry: dict) -> None:
    note_id = entry.get("id", "")
    text = entry.get("text", "")
    created_at = entry.get("created_at", "")

    try:
        stamp = datetime.fromisoformat(created_at).strftime("%d/%m/%Y  %H:%M")
    except (ValueError, TypeError):
        stamp = created_at

    card = tk.Frame(self._scroll_frame, bg=_NOTE_BG, padx=10, pady=6)
    card.pack(fill="x", padx=6, pady=3)
    card.columnconfigure(0, weight=1)

    self._render_read_mode(card, note_id, text, stamp)

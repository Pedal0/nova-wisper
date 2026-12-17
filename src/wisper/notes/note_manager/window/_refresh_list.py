from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from wisper.notes.constants import _BG, _EMPTY_FG


def _refresh_list(self) -> None:
    if self._publish:
        self._publish(self.public_items(), False)
        return
    sf = self._scroll_frame
    if sf is None:
        return
    for widget in sf.winfo_children():
        widget.destroy()

    if not self._notes:
        tk.Label(
            sf,
            text='No notes yet.\nSay  "nova note <text>"  to capture an idea.',
            bg=_BG,
            fg=_EMPTY_FG,
            font=tkfont.Font(family="Segoe UI", size=9),
            justify="center",
        ).pack(pady=30)
        return

    # Newest first
    for entry in reversed(self._notes):
        self._note_row(entry)

    # Scroll to top so the newest note is visible
    if self._canvas_widget:
        self._canvas_widget.yview_moveto(0)

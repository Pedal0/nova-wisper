from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from wisper.notes._action_label import _action_label
from wisper.notes.constants import _EDITOR_BG, _FG, _NOTE_BG, _SAVE_FG, _SEP, _STAMP_FG


def _start_edit(
    self, card: tk.Frame, note_id: str, current_text: str, stamp: str
) -> None:
    # Swap the card contents to edit mode without rebuilding the whole list.
    for widget in card.winfo_children():
        widget.destroy()

    # Timestamp row (read-only in edit mode)
    meta = tk.Frame(card, bg=_NOTE_BG)
    meta.grid(row=0, column=0, sticky="ew")
    meta.columnconfigure(0, weight=1)
    tk.Label(
        meta,
        text=stamp,
        bg=_NOTE_BG,
        fg=_STAMP_FG,
        font=tkfont.Font(family="Segoe UI", size=8),
        anchor="w",
    ).grid(row=0, column=0, sticky="w")

    # Text editor
    editor = tk.Text(
        card,
        height=3,
        wrap="word",
        bg=_EDITOR_BG,
        fg=_FG,
        insertbackground=_FG,
        selectbackground=_SEP,
        font=tkfont.Font(family="Segoe UI", size=10),
        relief="flat",
        padx=4,
        pady=4,
    )
    editor.insert("1.0", current_text)
    editor.mark_set("insert", "end")
    editor.grid(row=1, column=0, sticky="ew", pady=(4, 4))
    editor.focus_set()

    # Save / Cancel row
    btn_row = tk.Frame(card, bg=_NOTE_BG)
    btn_row.grid(row=2, column=0, sticky="e")

    def _do_save() -> None:
        new_text = editor.get("1.0", "end-1c").strip()
        if new_text:
            self._save_edit(note_id, new_text)
        else:
            self._refresh_list()  # empty → cancel

    # Keyboard shortcuts: Ctrl+Enter to save, Escape to cancel
    editor.bind("<Control-Return>", lambda _e: _do_save())
    editor.bind("<Escape>", lambda _e: self._refresh_list())

    save_lbl = _action_label(btn_row, "Save", _SAVE_FG, _do_save)
    save_lbl.grid(row=0, column=0, padx=(0, 6))

    cancel_lbl = _action_label(btn_row, "Cancel", _STAMP_FG, self._refresh_list)
    cancel_lbl.grid(row=0, column=1)

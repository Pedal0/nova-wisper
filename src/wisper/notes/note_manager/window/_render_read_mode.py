from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from wisper.notes._action_label import _action_label
from wisper.notes.constants import _DEL_FG, _FG, _NOTE_BG, _STAMP_FG


def _render_read_mode(
    self, card: tk.Frame, note_id: str, text: str, stamp: str
) -> None:
    # Top row: timestamp | Copy | Edit | ✕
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

    copy_lbl = _action_label(
        meta, "Copy", _STAMP_FG, lambda: self._copy(text)
    )
    copy_lbl.grid(row=0, column=1, sticky="e", padx=(6, 0))

    edit_lbl = _action_label(
        meta, "Edit", _STAMP_FG,
        lambda: self._start_edit(card, note_id, text, stamp),
    )
    edit_lbl.grid(row=0, column=2, sticky="e", padx=(6, 0))

    del_lbl = _action_label(
        meta, "✕", _DEL_FG, lambda: self._delete(note_id)
    )
    del_lbl.grid(row=0, column=3, sticky="e", padx=(6, 0))

    # Note body
    tk.Label(
        card,
        text=text,
        bg=_NOTE_BG,
        fg=_FG,
        font=tkfont.Font(family="Segoe UI", size=10),
        anchor="w",
        justify="left",
        wraplength=290,
    ).grid(row=1, column=0, sticky="w", pady=(3, 0))

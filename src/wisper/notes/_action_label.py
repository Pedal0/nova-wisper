from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable

from wisper.notes.constants import _FG, _NOTE_BG


def _action_label(
    parent: tk.Widget,
    text: str,
    fg: str,
    command: Callable[[], None],
) -> tk.Label:
    """Small clickable label with a hover highlight."""
    lbl = tk.Label(
        parent,
        text=text,
        bg=_NOTE_BG,
        fg=fg,
        font=tkfont.Font(family="Segoe UI", size=8),
        cursor="hand2",
    )
    lbl.bind("<Button-1>", lambda _e: command())
    lbl.bind("<Enter>", lambda _e: lbl.config(fg=_FG))
    lbl.bind("<Leave>", lambda _e: lbl.config(fg=fg))
    return lbl

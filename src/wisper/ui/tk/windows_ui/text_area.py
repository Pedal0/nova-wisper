import tkinter as tk

from wisper.ui.tk.windows_ui.constants import FG, PANEL


def text_area(parent, **kwargs):
    kwargs.setdefault("height", 8)
    return tk.Text(parent, wrap="word", bg=PANEL, fg=FG, insertbackground=FG,
                   font=("Segoe UI", 10), padx=10, pady=10, relief="flat", undo=True, **kwargs)

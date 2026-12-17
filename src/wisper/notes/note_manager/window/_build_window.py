from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from wisper.notes.constants import _BG, _FG, _SEP


def _build_window(self) -> None:
    win = tk.Toplevel()
    win.title("Nova Notes")
    win.geometry("360x460")
    win.minsize(280, 200)
    win.configure(bg=_BG)
    win.wm_attributes("-topmost", True)
    # Close button hides the window; notes are preserved.
    win.protocol("WM_DELETE_WINDOW", win.withdraw)
    self._win = win

    # Header
    hdr = tk.Frame(win, bg=_BG)
    hdr.pack(fill="x", padx=14, pady=(14, 6))
    tk.Label(
        hdr,
        text="Nova Notes",
        font=tkfont.Font(family="Segoe UI", size=12, weight="bold"),
        bg=_BG,
        fg=_FG,
    ).pack(side="left")

    # Separator line
    tk.Frame(win, bg=_SEP, height=1).pack(fill="x", padx=8, pady=(0, 6))

    # Scrollable note list
    outer = tk.Frame(win, bg=_BG)
    outer.pack(fill="both", expand=True, padx=8, pady=(0, 10))

    vbar = tk.Scrollbar(outer, orient="vertical")
    vbar.pack(side="right", fill="y")

    canvas = tk.Canvas(
        outer, bg=_BG, highlightthickness=0, bd=0, yscrollcommand=vbar.set
    )
    canvas.pack(side="left", fill="both", expand=True)
    vbar.config(command=canvas.yview)
    self._canvas_widget = canvas

    inner = tk.Frame(canvas, bg=_BG)
    self._scroll_frame = inner
    win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    # Keep inner frame as wide as the canvas
    canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
    inner.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
    )

    # Mousewheel: only active while cursor is over the list
    def _on_wheel(e: tk.Event) -> None:
        canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_wheel))
    canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

    self._refresh_list()

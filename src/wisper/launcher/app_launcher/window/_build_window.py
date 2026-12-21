from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from wisper.launcher.constants import _BG, _FG, _STAMP_FG, _SEP


def _build_window(self) -> None:
    win = tk.Toplevel()
    win.title("App Launcher")
    win.geometry("420x560")
    win.minsize(360, 420)
    win.configure(bg=_BG)
    win.wm_attributes("-topmost", True)
    # Closing hides the window so settings are preserved
    win.protocol("WM_DELETE_WINDOW", win.withdraw)
    self._win = win

    # ── Header ─────────────────────────────────────────────────────────────
    hdr = tk.Frame(win, bg=_BG)
    hdr.pack(fill="x", padx=14, pady=(14, 6))
    tk.Label(
        hdr,
        text="App Launcher",
        font=tkfont.Font(family="Segoe UI", size=12, weight="bold"),
        bg=_BG, fg=_FG,
    ).pack(side="left")

    tk.Frame(win, bg=_SEP, height=1).pack(fill="x", padx=8, pady=(0, 8))

    # ── LLM Configuration ──────────────────────────────────────────────────
    self._build_llm_section(win)

    tk.Frame(win, bg=_SEP, height=1).pack(fill="x", padx=8, pady=(8, 8))

    # ── Registered apps + add form ─────────────────────────────────────────
    self._build_apps_section(win)

    # ── Status bar ─────────────────────────────────────────────────────────
    self._status_var = tk.StringVar(value="")
    self._status_label = tk.Label(
        win,
        textvariable=self._status_var,
        bg=_BG, fg=_STAMP_FG,
        font=tkfont.Font(family="Segoe UI", size=8),
        anchor="w",
    )
    self._status_label.pack(fill="x", padx=12, pady=(4, 8))

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from wisper.launcher.constants import _BG, _FG, _ITEM_BG, _STAMP_FG, _DEL_FG, _EMPTY_FG


def _refresh_app_list(self) -> None:
    frame = self._app_list_frame
    if frame is None:
        return
    for widget in frame.winfo_children():
        widget.destroy()

    if not self._apps:
        tk.Label(
            frame,
            text='No apps yet. Add one below.\nSay "nova open Discord" to launch.',
            bg=_BG, fg=_EMPTY_FG,
            font=tkfont.Font(family="Segoe UI", size=9),
            justify="center",
        ).pack(pady=12)
        return

    for app in self._apps:
        row = tk.Frame(frame, bg=_ITEM_BG, padx=8, pady=4)
        row.pack(fill="x", pady=2, padx=2)
        row.columnconfigure(0, weight=1)

        tk.Label(
            row, text=app.get("name", ""),
            bg=_ITEM_BG, fg=_FG,
            font=tkfont.Font(family="Segoe UI", size=9, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        subtitle = app.get("path", "")
        if app.get("exe"):
            subtitle += f"  •  {app['exe']}"
        tk.Label(
            row, text=subtitle,
            bg=_ITEM_BG, fg=_STAMP_FG,
            font=tkfont.Font(family="Segoe UI", size=8),
            anchor="w",
        ).grid(row=1, column=0, sticky="w")

        del_lbl = tk.Label(
            row, text="✕",
            bg=_ITEM_BG, fg=_DEL_FG,
            font=tkfont.Font(family="Segoe UI", size=9),
            cursor="hand2",
        )
        del_lbl.grid(row=0, column=1, rowspan=2, sticky="e", padx=(8, 0))
        del_lbl.bind(
            "<Button-1>",
            lambda _e, name=app["name"]: self._remove_app(name),
        )

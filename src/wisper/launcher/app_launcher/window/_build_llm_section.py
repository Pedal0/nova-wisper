from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from wisper.launcher.constants import _BG, _FG, _ITEM_BG, _EDITOR_BG, _STAMP_FG, _SAVE_FG


def _build_llm_section(self, parent: tk.Widget) -> None:
    section = tk.Frame(parent, bg=_BG)
    section.pack(fill="x", padx=12)

    tk.Label(
        section, text="LLM Configuration",
        bg=_BG, fg=_STAMP_FG,
        font=tkfont.Font(family="Segoe UI", size=9, weight="bold"),
    ).pack(anchor="w", pady=(0, 6))

    fields: list[tuple[str, str, bool]] = [
        ("Base URL", "base_url", False),
        ("API Key",  "api_key",  True),
        ("Model",    "model",    False),
    ]
    entries: dict[str, tk.Entry] = {}

    for label, key, secret in fields:
        row = tk.Frame(section, bg=_BG)
        row.pack(fill="x", pady=2)
        tk.Label(
            row, text=label,
            bg=_BG, fg=_FG,
            font=tkfont.Font(family="Segoe UI", size=9),
            width=9, anchor="w",
        ).pack(side="left")
        entry = tk.Entry(
            row,
            bg=_EDITOR_BG, fg=_FG, insertbackground=_FG,
            relief="flat",
            font=tkfont.Font(family="Segoe UI", size=9),
            show="*" if secret else "",
        )
        entry.insert(0, self._llm.get(key, ""))
        entry.pack(side="left", fill="x", expand=True)
        entries[key] = entry

    def _save_llm() -> None:
        previous = self._llm.copy()
        for key, entry in entries.items():
            self._llm[key] = entry.get().strip()
        if not self._save():
            self._data["llm"] = previous
            return
        if self._status_var:
            if self._status_label:
                self._status_label.config(fg=_SAVE_FG)
            self._status_var.set("LLM settings saved.")

    save_btn = tk.Label(
        section, text="Save",
        bg=_ITEM_BG, fg=_SAVE_FG,
        font=tkfont.Font(family="Segoe UI", size=9),
        cursor="hand2", padx=8, pady=3,
    )
    save_btn.pack(anchor="e", pady=(6, 0))
    save_btn.bind("<Button-1>", lambda _e: _save_llm())

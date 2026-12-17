from __future__ import annotations

import tkinter as tk
import tkinter.filedialog as fd
import tkinter.font as tkfont
from pathlib import Path

from wisper.launcher.constants import _BG, _FG, _ITEM_BG, _EDITOR_BG, _STAMP_FG, _DEL_FG, _SAVE_FG, _SEP, _EMPTY_FG


def _build_apps_section(self, parent: tk.Widget) -> None:
    section = tk.Frame(parent, bg=_BG)
    section.pack(fill="both", expand=True, padx=12)

    tk.Label(
        section, text="Registered Apps",
        bg=_BG, fg=_STAMP_FG,
        font=tkfont.Font(family="Segoe UI", size=9, weight="bold"),
    ).pack(anchor="w", pady=(0, 4))

    # ── Scrollable app list (fixed height 150px) ────────────────────────────
    list_outer = tk.Frame(section, bg=_BG, height=150)
    list_outer.pack(fill="x")
    list_outer.pack_propagate(False)

    vbar = tk.Scrollbar(list_outer, orient="vertical")
    vbar.pack(side="right", fill="y")

    self._app_canvas = tk.Canvas(
        list_outer, bg=_BG, highlightthickness=0, bd=0,
        yscrollcommand=vbar.set,
    )
    self._app_canvas.pack(side="left", fill="both", expand=True)
    vbar.config(command=self._app_canvas.yview)

    self._app_list_frame = tk.Frame(self._app_canvas, bg=_BG)
    inner_id = self._app_canvas.create_window(
        (0, 0), window=self._app_list_frame, anchor="nw"
    )

    self._app_canvas.bind(
        "<Configure>",
        lambda e: self._app_canvas.itemconfig(inner_id, width=e.width),
    )
    self._app_list_frame.bind(
        "<Configure>",
        lambda e: self._app_canvas.configure(
            scrollregion=self._app_canvas.bbox("all")
        ),
    )

    def _on_wheel(e: tk.Event) -> None:
        self._app_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    self._app_canvas.bind(
        "<Enter>", lambda _e: self._app_canvas.bind_all("<MouseWheel>", _on_wheel)
    )
    self._app_canvas.bind(
        "<Leave>", lambda _e: self._app_canvas.unbind_all("<MouseWheel>")
    )

    self._refresh_app_list()

    # ── Add-app form ────────────────────────────────────────────────────────
    tk.Frame(section, bg=_SEP, height=1).pack(fill="x", pady=(8, 6))

    form = tk.Frame(section, bg=_BG)
    form.pack(fill="x")
    form.columnconfigure(1, weight=1)

    tk.Label(
        form, text="Name",
        bg=_BG, fg=_FG,
        font=tkfont.Font(family="Segoe UI", size=9),
        anchor="w", width=5,
    ).grid(row=0, column=0, sticky="w", pady=2, padx=(0, 6))

    name_var = tk.StringVar()
    name_entry = tk.Entry(
        form, textvariable=name_var,
        bg=_EDITOR_BG, fg=_FG, insertbackground=_FG,
        relief="flat", font=tkfont.Font(family="Segoe UI", size=9),
    )
    name_entry.grid(row=0, column=1, columnspan=2, sticky="ew", pady=2)

    tk.Label(
        form, text="Path",
        bg=_BG, fg=_FG,
        font=tkfont.Font(family="Segoe UI", size=9),
        anchor="w", width=5,
    ).grid(row=1, column=0, sticky="w", pady=2, padx=(0, 6))

    path_var = tk.StringVar()
    path_entry = tk.Entry(
        form, textvariable=path_var,
        bg=_EDITOR_BG, fg=_FG, insertbackground=_FG,
        relief="flat", font=tkfont.Font(family="Segoe UI", size=9),
    )
    path_entry.grid(row=1, column=1, sticky="ew", pady=2, padx=(0, 4))

    # ── Process field (row 2) ──────────────────────────────────────────────
    tk.Label(
        form, text="Process",
        bg=_BG, fg=_FG,
        font=tkfont.Font(family="Segoe UI", size=9),
        anchor="w", width=5,
    ).grid(row=2, column=0, sticky="w", pady=2, padx=(0, 6))

    exe_var = tk.StringVar()
    exe_entry = tk.Entry(
        form, textvariable=exe_var,
        bg=_EDITOR_BG, fg=_STAMP_FG, insertbackground=_FG,
        relief="flat", font=tkfont.Font(family="Segoe UI", size=9),
    )
    exe_entry.grid(row=2, column=1, columnspan=2, sticky="ew", pady=2)

    # Hint label under the process field
    tk.Label(
        form,
        text="Process name for taskkill (e.g. chrome.exe). Leave blank to auto-detect.",
        bg=_BG, fg=_EMPTY_FG,
        font=tkfont.Font(family="Segoe UI", size=7),
        anchor="w", wraplength=300, justify="left",
    ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(0, 2))

    def _browse() -> None:
        path = fd.askopenfilename(
            parent=self._win,
            title="Select application",
            filetypes=[("Application", "*.exe *.lnk"), ("All files", "*.*")],
        )
        if path:
            path_var.set(path)
            # Auto-fill process name for .exe — leave blank for .lnk so
            # the user knows they need to fill it in.
            if path.lower().endswith(".exe") and not exe_var.get().strip():
                exe_var.set(Path(path).name)

    browse_btn = tk.Label(
        form, text="...",
        bg=_ITEM_BG, fg=_FG,
        font=tkfont.Font(family="Segoe UI", size=9),
        cursor="hand2", padx=6, pady=2,
    )
    browse_btn.grid(row=1, column=2, pady=2)
    browse_btn.bind("<Button-1>", lambda _e: _browse())

    def _add() -> None:
        name = name_var.get().strip()
        path = path_var.get().strip()
        if not name or not path:
            if self._status_var and self._status_label:
                self._status_label.config(fg=_DEL_FG)
                self._status_var.set("Name and path are required.")
            return
        entry: dict = {"name": name, "path": path}
        exe = exe_var.get().strip()
        if exe:
            entry["exe"] = exe
        self._apps.append(entry)
        if not self._save():
            self._apps.remove(entry)
            return
        name_var.set("")
        path_var.set("")
        exe_var.set("")
        self._refresh_app_list()
        if self._status_var and self._status_label:
            self._status_label.config(fg=_SAVE_FG)
            self._status_var.set(f"Added: {name}")

    # Tab / Enter navigation in the add form
    name_entry.bind("<Return>", lambda _e: path_entry.focus_set())
    path_entry.bind("<Return>", lambda _e: exe_entry.focus_set())
    exe_entry.bind("<Return>", lambda _e: _add())

    add_btn = tk.Label(
        section, text="Add App",
        bg=_ITEM_BG, fg=_SAVE_FG,
        font=tkfont.Font(family="Segoe UI", size=9),
        cursor="hand2", padx=8, pady=3,
    )
    add_btn.pack(anchor="e", pady=(6, 0))
    add_btn.bind("<Button-1>", lambda _e: _add())

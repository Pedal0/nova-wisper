from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from pathlib import Path


def __init__(
    self,
    schedule_ui: Callable[[Callable[[], None]], None],
    overlay,           # OverlayHUD — used for flash() feedback messages
    data_path: Path,
    publish: Callable[[dict], None] | None = None,
) -> None:
    self._schedule = schedule_ui
    self._publish = publish  # the Rune UI draws the window: send it the state instead of building tk
    self._overlay = overlay
    self._path = data_path
    self._data = self._load()
    self._win: tk.Toplevel | None = None
    self._status_var: tk.StringVar | None = None
    self._status_label: tk.Label | None = None
    self._app_list_frame: tk.Frame | None = None
    self._app_canvas: tk.Canvas | None = None

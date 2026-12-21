from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from pathlib import Path


def __init__(
    self,
    schedule_ui: Callable[[Callable[[], None]], None],
    data_path: Path,
    publish: Callable[[list[dict], bool], None] | None = None,
    notify: Callable[[str], None] | None = None,
) -> None:
    self._schedule = schedule_ui
    self._publish = publish  # the Rune UI draws the window: send it the list instead of building tk
    self._notify = notify  # with Rune, a save error shows in the pill instead of a tk message box
    self._path = data_path
    self._notes: list[dict] = self._load()
    self._win: tk.Toplevel | None = None
    self._scroll_frame: tk.Frame | None = None
    self._canvas_widget: tk.Canvas | None = None

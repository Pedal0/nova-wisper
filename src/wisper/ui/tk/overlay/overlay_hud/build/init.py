from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from PIL import ImageTk

from wisper.ui.tk.halo.halo_window.halo_window import HaloWindow
from wisper.ui.tk.overlay.constants import _TEXT_SEC


def __init__(self, width: int = 380, height: int = 90) -> None:
    self._width = max(380, width)  # Legacy 220 px settings cannot fit a staged transcript.
    self._height = max(90, height)
    self._root: tk.Tk | None = None
    self._canvas: tk.Canvas | None = None
    self._morph_frames: list[ImageTk.PhotoImage] = []
    self._ambient_frames: list[ImageTk.PhotoImage] = []
    self._morph_glows: list[bytes] = []
    self._ambient_glows: list[bytes] = []
    self._halo: HaloWindow | None = None
    self._pill_img_id: int = 0
    self._bars: list[int] = []
    self._text_id: int = 0
    self._content_ids: list[int] = []
    self._status_id = 0
    self._mode = "listening"
    self._generation = 0
    self._stage_after: str | None = None
    self._stage_at = 0.0
    self._insert_requested = self._insert_done = False
    self._wave_hi = (188, 217, 234)
    self._visible = False
    self._current_text = ""
    self._text_target = ""
    self._text_from = 0
    self._text_started = 0.0
    self._text_duration = _TEXT_SEC
    self._flash_after: str | None = None
    self._fade_raw = 0.0
    self._tick_after: str | None = None
    self._last_tick = self._next_tick = 0.0
    self._rendered: tuple | None = None
    self._ambient_at = 0.0
    self._timer_active = False
    self._reduced_motion = False
    self._base_x = 0
    self._base_y = 0
    self._wave_x = 0
    self._font: tkfont.Font | None = None
    self._text_max_w = 0  # max available text width (px)

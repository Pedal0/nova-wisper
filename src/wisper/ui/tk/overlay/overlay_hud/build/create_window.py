from __future__ import annotations

import ctypes
import logging
import tkinter as tk

from wisper.ui.tk.halo.halo_window.halo_window import HaloWindow
from wisper.ui.tk.overlay._make_ambient_frames import _make_ambient_frames
from wisper.ui.tk.overlay._make_morph_frames import _make_morph_frames
from wisper.ui.tk.overlay._screen_bottom_center import _screen_bottom_center
from wisper.ui.tk.overlay.constants import _CHROMA

logger = logging.getLogger(__name__)


def create_window(self) -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    self._root = tk.Tk()
    self._root.withdraw()
    self._root.overrideredirect(True)
    self._root.wm_attributes("-topmost", True)
    self._root.wm_attributes("-transparentcolor", _CHROMA)
    self._root.wm_attributes("-alpha", 0.0)
    self._root.configure(bg=_CHROMA)

    self._base_x, self._base_y = _screen_bottom_center(self._width, self._height)
    self._root.geometry(f"{self._width}x{self._height}+{self._base_x}+{self._base_y}")

    self._canvas = tk.Canvas(
        self._root,
        width=self._width,
        height=self._height,
        bg=_CHROMA,
        highlightthickness=0,
    )
    self._canvas.pack()
    self._root.bind("<Escape>", lambda _e: self.hide())
    self._root.bind("<Destroy>", self._on_destroy, add="+")
    try:
        self._halo = HaloWindow(self._root.winfo_id(), self._width, self._height)
    except OSError:
        logger.exception("Translucent halo unavailable; the Tk capsule remains visible")

    # Pre-generate frames (drop → panel)
    self._morph_frames, self._morph_glows = _make_morph_frames(self._width, self._height)
    self._ambient_frames, self._ambient_glows = _make_ambient_frames(self._width, self._height)
    if self._halo is None:
        self._morph_glows.clear()
        self._ambient_glows.clear()
    self._build_pill()

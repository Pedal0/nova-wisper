from __future__ import annotations

from wisper.ui.tk.overlay._reduced_motion import _reduced_motion
from wisper.ui.tk.overlay._screen_bottom_center import _screen_bottom_center
from wisper.ui.tk.overlay.constants import _PLACEHOLDERS


def _on_show(self) -> None:
    if not self._visible or self._root is None or self._canvas is None:
        return
    self._cancel_pending()
    self._current_text = self._text_target = ""
    self._insert_requested = self._insert_done = False
    self._set_mode("listening")
    self._canvas.itemconfig(self._text_id, text=_PLACEHOLDERS["listening"])
    self._reduced_motion = _reduced_motion()
    self._base_x, self._base_y = _screen_bottom_center(self._width, self._height)
    self._rendered = None  # Refresh geometry if the work area changed since last dictation.
    self._root.deiconify()
    self._root.update_idletasks()  # Let Tk create its outer HWND before positioning the glow.
    self._ensure_animation()

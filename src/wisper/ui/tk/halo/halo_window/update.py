from __future__ import annotations

import ctypes
from ctypes import wintypes as w

from wisper.ui.tk.halo._blend import _Blend


def update(self, pixels: bytes, opacity: float, x: int, y: int) -> None:
    ctypes.memmove(self._bits, pixels, len(pixels))
    point, size, source = w.POINT(x, y), w.SIZE(self._width, self._height), w.POINT(0, 0)
    blend = _Blend(0, 0, round(255 * opacity), 1)  # AC_SRC_OVER, AC_SRC_ALPHA
    if not self._user.UpdateLayeredWindow(self._hwnd, None, ctypes.byref(point),
                                          ctypes.byref(size), self._dc, ctypes.byref(source),
                                          0, ctypes.byref(blend), 2):
        raise ctypes.WinError(ctypes.get_last_error())
    if not self._user.IsWindowVisible(self._hwnd):
        self._user.ShowWindow(self._hwnd, 4)  # SW_SHOWNOACTIVATE
    # Tk is topmost; keep this unowned window directly below its actual outer HWND.
    tk_hwnd = self._user.GetAncestor(self._tk_client, 2)  # GA_ROOT
    if not self._user.SetWindowPos(self._hwnd, tk_hwnd, 0, 0, 0, 0, 0x01 | 0x02 | 0x10):
        raise ctypes.WinError(ctypes.get_last_error())

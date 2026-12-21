from __future__ import annotations

import ctypes
from ctypes import wintypes


def _screen_bottom_center(width: int, height: int) -> tuple[int, int]:
    try:
        work = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(work), 0):
            return (work.left + work.right - width) // 2, work.bottom - height - 40
        sw = ctypes.windll.user32.GetSystemMetrics(0)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        return (sw - width) // 2, sh - height - 80
    except Exception:
        return 800, 800

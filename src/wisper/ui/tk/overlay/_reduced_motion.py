from __future__ import annotations

import ctypes


def _reduced_motion() -> bool:
    enabled = ctypes.c_int(1)
    try:
        if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0):
            return not enabled.value  # SPI_GETCLIENTAREAANIMATION
    except (AttributeError, OSError):
        pass
    return False

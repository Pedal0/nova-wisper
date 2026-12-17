from __future__ import annotations

import ctypes


def _timer_precision(self, active: bool) -> None:
    if active == self._timer_active:
        return
    try:
        # Windows otherwise rounds 16 ms timers to ~31 ms. Release while idle.
        fn = ctypes.windll.winmm.timeBeginPeriod if active else ctypes.windll.winmm.timeEndPeriod
        if fn(1) == 0:
            self._timer_active = active
    except (AttributeError, OSError):
        pass

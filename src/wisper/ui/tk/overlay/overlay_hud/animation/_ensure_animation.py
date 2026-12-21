from __future__ import annotations

import time


def _ensure_animation(self) -> None:
    if self._root and (self._visible or self._fade_raw > 0):
        self._timer_precision(not self._reduced_motion)
        if self._tick_after is None:
            self._last_tick = self._next_tick = time.perf_counter()
            self._tick()

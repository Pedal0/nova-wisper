from __future__ import annotations

import time


def _on_hide(self) -> None:
    self._cancel_pending()
    if self._root and self._tick_after is None:
        self._last_tick = self._next_tick = time.perf_counter()
        self._tick()

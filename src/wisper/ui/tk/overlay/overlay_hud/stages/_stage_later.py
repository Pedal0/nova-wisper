from __future__ import annotations

from collections.abc import Callable


def _stage_later(self, generation: int, delay_ms: int, callback: Callable[[], None]) -> None:
    if self._root:
        if self._stage_after:
            self._root.after_cancel(self._stage_after)
        def run() -> None:
            self._stage_after = None
            if self._is_current(generation):
                callback()
        self._stage_after = self._root.after(delay_ms, run)

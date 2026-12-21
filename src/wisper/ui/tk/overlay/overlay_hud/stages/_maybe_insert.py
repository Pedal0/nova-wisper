from __future__ import annotations

import math
import time

from wisper.ui.tk.overlay.constants import _FINAL_WAIT_MS


def _maybe_insert(self, generation: int) -> None:
    if self._mode != "final" or not self._is_current(generation):
        return
    delay = _FINAL_WAIT_MS - (time.perf_counter() - self._stage_at) * 1000
    if delay > 0 and not self._reduced_motion:
        self._stage_later(generation, math.ceil(delay), lambda: self._maybe_insert(generation))
        return
    self._set_mode("inserting")
    self._stage_at = time.perf_counter()
    if self._insert_done:
        self._maybe_complete(generation)

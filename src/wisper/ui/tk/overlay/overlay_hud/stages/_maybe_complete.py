from __future__ import annotations

import math
import time

from wisper.ui.tk.overlay.constants import _DONE_WAIT_MS, _INSERT_WAIT_MS


def _maybe_complete(self, generation: int) -> None:
    if self._mode != "inserting" or not self._is_current(generation):
        return
    delay = _INSERT_WAIT_MS - (time.perf_counter() - self._stage_at) * 1000
    if delay > 0 and not self._reduced_motion:
        self._stage_later(generation, math.ceil(delay), lambda: self._maybe_complete(generation))
        return
    self._set_mode("inserted")
    self._stage_later(generation, _DONE_WAIT_MS, self.hide)

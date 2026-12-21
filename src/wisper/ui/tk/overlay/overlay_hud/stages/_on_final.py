from __future__ import annotations

import math
import time


def _on_final(self, generation: int, text: str) -> None:
    if not self._is_current(generation):
        return
    delay = 220 - (time.perf_counter() - self._stage_at) * 1000 if self._mode == "processing" else 0
    if delay > 0 and not self._reduced_motion:
        self._stage_later(generation, math.ceil(delay), lambda: self._present_final(generation, text))
    else:
        self._present_final(generation, text)

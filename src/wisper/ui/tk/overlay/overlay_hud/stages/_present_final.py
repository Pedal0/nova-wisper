from __future__ import annotations

import time


def _present_final(self, generation: int, text: str) -> None:
    if not self._is_current(generation):
        return
    self._set_mode("final")
    self._stage_at = time.perf_counter()
    self._start_type(text or "Aucun texte reconnu")
    if self._insert_requested:
        self._maybe_insert(generation)

from __future__ import annotations


def _finish_insertion(self, generation: int) -> None:
    if self._is_current(generation):
        self._insert_done = True
        self._maybe_complete(generation)

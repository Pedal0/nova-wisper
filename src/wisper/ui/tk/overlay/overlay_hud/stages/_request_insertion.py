from __future__ import annotations


def _request_insertion(self, generation: int) -> None:
    if self._is_current(generation):
        self._insert_requested = True
        self._maybe_insert(generation)

from __future__ import annotations


def _is_current(self, generation: int) -> bool:
    return generation == self._generation and self._visible and self._root is not None

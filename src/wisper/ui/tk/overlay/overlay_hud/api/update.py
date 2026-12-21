from __future__ import annotations


def update(self, text: str) -> None:
    if self._root and self._visible:
        generation = self._generation
        self._root.after(0, lambda: self._on_update(generation, text))

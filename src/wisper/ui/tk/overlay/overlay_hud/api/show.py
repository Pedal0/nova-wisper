from __future__ import annotations


def show(self) -> None:
    self._generation += 1
    self._visible = True
    if self._root:
        generation = self._generation
        self._root.after(0, lambda: self._on_show() if generation == self._generation else None)

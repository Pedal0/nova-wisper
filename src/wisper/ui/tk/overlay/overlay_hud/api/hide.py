from __future__ import annotations


def hide(self) -> None:
    self._generation += 1
    self._visible = False
    generation = self._generation
    self.schedule(lambda: self._on_hide() if generation == self._generation else None)

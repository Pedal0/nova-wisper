from __future__ import annotations


def processing(self) -> None:
    generation = self._generation
    self.schedule(lambda: self._on_processing(generation))

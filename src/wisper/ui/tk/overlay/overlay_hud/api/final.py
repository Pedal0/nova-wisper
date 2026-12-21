from __future__ import annotations


def final(self, text: str) -> None:
    generation = self._generation
    self.schedule(lambda: self._on_final(generation, text))

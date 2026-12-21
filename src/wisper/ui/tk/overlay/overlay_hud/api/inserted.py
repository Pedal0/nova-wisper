from __future__ import annotations


def inserted(self) -> None:
    generation = self._generation
    self.schedule(lambda: self._finish_insertion(generation))

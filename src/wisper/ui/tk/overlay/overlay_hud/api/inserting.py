from __future__ import annotations


def inserting(self) -> None:
    generation = self._generation
    self.schedule(lambda: self._request_insertion(generation))

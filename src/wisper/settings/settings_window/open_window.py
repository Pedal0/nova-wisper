from __future__ import annotations


def open_window(self, tab: str | None = None):
    """`tab`: a section title to show first (the Applications window opens "Assistant")."""
    self.schedule((lambda: self.publish(dict(self.public_state(), tab=tab))) if self.publish else self._open)

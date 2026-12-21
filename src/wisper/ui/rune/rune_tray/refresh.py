from __future__ import annotations


def refresh(self) -> None:
    """Meetings changed (recording started or stopped): redraw the menu."""
    self.push()

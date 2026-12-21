from __future__ import annotations

from collections.abc import Callable


def schedule(self, func: Callable[[], None]) -> None:
    """Thread-safe: run `func` on the Tk thread (Tkinter marshals `after` to its own thread)."""
    self.root.after(0, func)

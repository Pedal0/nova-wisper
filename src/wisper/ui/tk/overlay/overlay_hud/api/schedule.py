from __future__ import annotations

from collections.abc import Callable


def schedule(self, func: "Callable[[], None]") -> None:
    """Marshal *func* onto the tkinter main thread.  Thread-safe."""
    if self._root:
        self._root.after(0, func)

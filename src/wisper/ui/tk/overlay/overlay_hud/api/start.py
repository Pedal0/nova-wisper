from __future__ import annotations


def start(self) -> None:
    """Blocks on the tkinter mainloop."""
    if self._root:
        self._root.mainloop()

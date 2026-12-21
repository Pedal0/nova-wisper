from __future__ import annotations



def open_window(self) -> None:
    """Thread-safe: open or bring the notepad to the front."""
    self._schedule(self._open_or_refresh)

from __future__ import annotations


def open_window(self) -> None:
    """Thread-safe: open the settings popup."""
    self._schedule(lambda: self._open_window())

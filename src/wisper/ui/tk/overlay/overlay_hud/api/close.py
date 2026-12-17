from __future__ import annotations


def close(self) -> None:
    if self._root:
        self._root.after(0, self._root.destroy)

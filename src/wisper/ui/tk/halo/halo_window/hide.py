from __future__ import annotations


def hide(self) -> None:
    self._user.ShowWindow(self._hwnd, 0)

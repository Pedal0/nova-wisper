from __future__ import annotations


def close(self) -> None:
    if self._dc and self._old_bitmap:
        self._gdi.SelectObject(self._dc, self._old_bitmap)
        self._old_bitmap = None
    if self._bitmap:
        self._gdi.DeleteObject(self._bitmap)
        self._bitmap = None
    if self._dc:
        self._gdi.DeleteDC(self._dc)
        self._dc = None
    if self._hwnd:
        self._user.DestroyWindow(self._hwnd)
        self._hwnd = None

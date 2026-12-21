from __future__ import annotations

import ctypes
from ctypes import wintypes as w

from wisper.ui.tk.halo._bitmap_header import _BitmapHeader
from wisper.ui.tk.halo._blend import _Blend


def __init__(self, owner: int, width: int, height: int) -> None:
    self._width, self._height = width, height
    self._user = ctypes.WinDLL("user32", use_last_error=True)
    self._gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    u, g = self._user, self._gdi
    u.GetAncestor.argtypes = [w.HWND, w.UINT]
    u.GetAncestor.restype = w.HWND
    u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                                 ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                 w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
    u.CreateWindowExW.restype = w.HWND
    u.UpdateLayeredWindow.argtypes = [w.HWND, w.HDC, ctypes.POINTER(w.POINT),
                                     ctypes.POINTER(w.SIZE), w.HDC, ctypes.POINTER(w.POINT),
                                     w.COLORREF, ctypes.POINTER(_Blend), w.DWORD]
    u.UpdateLayeredWindow.restype = w.BOOL
    u.SetWindowPos.argtypes = [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int,
                               ctypes.c_int, ctypes.c_int, w.UINT]
    u.SetWindowPos.restype = w.BOOL
    u.IsWindowVisible.argtypes = [w.HWND]
    u.IsWindowVisible.restype = w.BOOL
    u.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
    u.DestroyWindow.argtypes = [w.HWND]
    g.CreateCompatibleDC.argtypes = [w.HDC]
    g.CreateCompatibleDC.restype = w.HDC
    g.CreateDIBSection.argtypes = [w.HDC, ctypes.POINTER(_BitmapHeader), w.UINT,
                                   ctypes.POINTER(w.LPVOID), w.HANDLE, w.DWORD]
    g.CreateDIBSection.restype = w.HBITMAP
    g.SelectObject.argtypes = [w.HDC, w.HBITMAP]
    g.SelectObject.restype = w.HBITMAP
    g.DeleteObject.argtypes = [w.HBITMAP]
    g.DeleteDC.argtypes = [w.HDC]

    self._tk_client = owner  # Tk creates its outer HWND only when the withdrawn window maps.
    self._hwnd = self._dc = self._bitmap = self._old_bitmap = None
    self._bits = w.LPVOID()
    try:
        # An owned window must stay above its owner, obscuring the Tk text.
        self._hwnd = u.CreateWindowExW(0x80000 | 0x20 | 0x80 | 0x08 | 0x08000000,
                                       "Static", None, 0x80000000, 0, 0, width, height,
                                       None, None, None, None)
        if not self._hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        self._dc = g.CreateCompatibleDC(None)
        if not self._dc:
            raise ctypes.WinError(ctypes.get_last_error())
        info = _BitmapHeader(ctypes.sizeof(_BitmapHeader), width, -height, 1, 32,
                             0, width * height * 4, 0, 0, 0, 0)
        self._bitmap = g.CreateDIBSection(None, ctypes.byref(info), 0,
                                           ctypes.byref(self._bits), None, 0)
        if not self._bitmap:
            raise ctypes.WinError(ctypes.get_last_error())
        self._old_bitmap = g.SelectObject(self._dc, self._bitmap)
        if not self._old_bitmap:
            raise ctypes.WinError(ctypes.get_last_error())
    except Exception:
        self.close()
        raise

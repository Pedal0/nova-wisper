"""Per-pixel translucent glow behind the chroma-keyed Tk dictation capsule."""
from __future__ import annotations

import ctypes
from ctypes import wintypes as w

from PIL import Image, ImageChops


class _BitmapHeader(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("width", w.LONG), ("height", w.LONG),
                ("planes", w.WORD), ("bits", w.WORD), ("compression", w.DWORD),
                ("image_size", w.DWORD), ("xppm", w.LONG), ("yppm", w.LONG),
                ("colors", w.DWORD), ("important", w.DWORD)]


class _Blend(ctypes.Structure):
    _fields_ = [("op", w.BYTE), ("flags", w.BYTE), ("alpha", w.BYTE), ("format", w.BYTE)]


def premultiplied_bgra(image: Image.Image) -> bytes:
    r, g, b, a = image.convert("RGBA").split()
    return Image.merge("RGBA", (ImageChops.multiply(b, a), ImageChops.multiply(g, a),
                                ImageChops.multiply(r, a), a)).tobytes()


class HaloWindow:
    """A non-activating, click-through Win32 layer kept below the Tk root."""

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

    def update(self, pixels: bytes, opacity: float, x: int, y: int) -> None:
        ctypes.memmove(self._bits, pixels, len(pixels))
        point, size, source = w.POINT(x, y), w.SIZE(self._width, self._height), w.POINT(0, 0)
        blend = _Blend(0, 0, round(255 * opacity), 1)  # AC_SRC_OVER, AC_SRC_ALPHA
        if not self._user.UpdateLayeredWindow(self._hwnd, None, ctypes.byref(point),
                                              ctypes.byref(size), self._dc, ctypes.byref(source),
                                              0, ctypes.byref(blend), 2):
            raise ctypes.WinError(ctypes.get_last_error())
        if not self._user.IsWindowVisible(self._hwnd):
            self._user.ShowWindow(self._hwnd, 4)  # SW_SHOWNOACTIVATE
        # Tk is topmost; keep this unowned window directly below its actual outer HWND.
        tk_hwnd = self._user.GetAncestor(self._tk_client, 2)  # GA_ROOT
        if not self._user.SetWindowPos(self._hwnd, tk_hwnd, 0, 0, 0, 0, 0x01 | 0x02 | 0x10):
            raise ctypes.WinError(ctypes.get_last_error())

    def hide(self) -> None:
        self._user.ShowWindow(self._hwnd, 0)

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

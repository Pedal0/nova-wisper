import ctypes
from ctypes import wintypes

from wisper.shared.html_clipboard.cf_html import cf_html


def copy_html(fragment: str, plain: str, hwnd: int) -> None:
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user.OpenClipboard.argtypes = [wintypes.HWND]
    user.OpenClipboard.restype = wintypes.BOOL
    user.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    user.RegisterClipboardFormatW.restype = wintypes.UINT
    user.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user.SetClipboardData.restype = wintypes.HANDLE
    kernel.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel.GlobalAlloc.restype = wintypes.HANDLE
    kernel.GlobalLock.argtypes = [wintypes.HANDLE]
    kernel.GlobalLock.restype = ctypes.c_void_p
    kernel.GlobalUnlock.argtypes = [wintypes.HANDLE]
    kernel.GlobalFree.argtypes = [wintypes.HANDLE]
    kernel.GlobalFree.restype = wintypes.HANDLE
    format_html = user.RegisterClipboardFormatW("HTML Format")
    if not format_html:
        raise ctypes.WinError(ctypes.get_last_error())
    if not user.OpenClipboard(hwnd):
        raise RuntimeError("Presse-papiers occupé. Réessayer.")
    try:
        if not user.EmptyClipboard():
            raise ctypes.WinError(ctypes.get_last_error())
        for format_id, data in ((13, plain.encode("utf-16-le") + b"\0\0"),
                                (format_html, cf_html(fragment) + b"\0")):
            handle = kernel.GlobalAlloc(0x0002, len(data))
            if not handle:
                raise MemoryError("Presse-papiers")
            pointer = kernel.GlobalLock(handle)
            if not pointer:
                kernel.GlobalFree(handle)
                raise ctypes.WinError(ctypes.get_last_error())
            ctypes.memmove(pointer, data, len(data))
            kernel.GlobalUnlock(handle)
            if not user.SetClipboardData(format_id, handle):
                kernel.GlobalFree(handle)
                raise ctypes.WinError(ctypes.get_last_error())
    finally:
        user.CloseClipboard()

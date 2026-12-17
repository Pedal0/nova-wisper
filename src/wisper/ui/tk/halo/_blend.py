import ctypes
from ctypes import wintypes as w


class _Blend(ctypes.Structure):
    _fields_ = [("op", w.BYTE), ("flags", w.BYTE), ("alpha", w.BYTE), ("format", w.BYTE)]

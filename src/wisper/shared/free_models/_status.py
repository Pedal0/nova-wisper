from __future__ import annotations


def _status(exc: BaseException):
    return getattr(exc, "status", None) or getattr(exc, "code", None)

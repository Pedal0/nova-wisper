from __future__ import annotations

from wisper.shared.free_models.state import _catalog, _lock, _working


def reset() -> None:
    with _lock:
        _catalog.clear()
        _working.clear()

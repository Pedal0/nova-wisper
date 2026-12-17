from __future__ import annotations


def _apps(self) -> list[dict]:
    return self._data.setdefault("apps", [])

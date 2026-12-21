from __future__ import annotations


def remove_app(self, name: str) -> None:
    self._data["apps"] = [a for a in self._apps if a.get("name") != name]
    if self._save():
        self._show(f"« {name} » retirée.", True)

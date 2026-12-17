from __future__ import annotations

from wisper.launcher.constants import _STAMP_FG


def _remove_app(self, name: str) -> None:
    previous = self._apps
    self._data["apps"] = [a for a in self._apps if a["name"] != name]
    if not self._save():
        self._data["apps"] = previous
        return
    self._refresh_app_list()
    if self._status_var and self._status_label:
        self._status_label.config(fg=_STAMP_FG)
        self._status_var.set(f"Removed: {name}")

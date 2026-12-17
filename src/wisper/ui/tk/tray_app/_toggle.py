from __future__ import annotations


def _toggle(self) -> None:
    self._listening = not self._listening
    self._on_toggle(self._listening)
    self._icon.update_menu()

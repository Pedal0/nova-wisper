from __future__ import annotations


def _on_update(self, generation: int, text: str) -> None:
    if not self._is_current(generation) or self._mode not in ("listening", "preview"):
        return
    self._set_mode("preview" if text else "listening")
    self._start_type(text)

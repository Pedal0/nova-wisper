from __future__ import annotations


def flash(self, message: str, duration_ms: int = 2000) -> None:
    """
    Briefly show a status message in the overlay, then auto-hide.

    Designed for transient feedback like "Launching Discord..." or
    "LLM error: connection refused".  Thread-safe: schedules onto the
    main thread via root.after().
    """
    self._generation += 1
    generation = self._generation
    self._visible = True
    def _do() -> None:
        if generation != self._generation:
            return
        self._on_show()
        self._set_mode("status")
        self._start_type(message)
        if self._root:
            self._flash_after = self._root.after(
                duration_ms, lambda: self.hide() if generation == self._generation else None)
    if self._root:
        self._root.after(0, _do)

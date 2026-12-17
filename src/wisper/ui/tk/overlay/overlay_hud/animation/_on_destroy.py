from __future__ import annotations


def _on_destroy(self, event) -> None:
    if event.widget is self._root:
        if self._halo:
            self._halo.close()
            self._halo = None
        for callback in (self._tick_after, self._flash_after, self._stage_after):
            if callback:
                self._root.after_cancel(callback)
        self._timer_precision(False)
        self._tick_after = self._flash_after = self._stage_after = None
        self._root = self._canvas = None

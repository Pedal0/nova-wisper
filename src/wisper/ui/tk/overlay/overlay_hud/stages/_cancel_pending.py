from __future__ import annotations


def _cancel_pending(self) -> None:
    if self._root:
        for callback in (self._flash_after, self._stage_after):
            if callback:
                self._root.after_cancel(callback)
    self._flash_after = self._stage_after = None

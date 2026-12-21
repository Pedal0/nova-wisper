from __future__ import annotations


def _show(self, status: str, ok: bool) -> None:
    if self._publish:
        self._publish(self.public_state(False, status, ok))

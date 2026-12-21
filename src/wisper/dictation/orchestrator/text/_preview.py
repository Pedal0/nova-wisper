from __future__ import annotations


def _preview(self, text: str) -> None:
    """Overlay shows buffered chunks + the live, self-correcting tail."""
    if self._committed:
        text = self._committed + " " + self._continued(text)
    self.overlay.update(text)

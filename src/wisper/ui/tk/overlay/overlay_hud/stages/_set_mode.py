from __future__ import annotations

from wisper.ui.tk.overlay.constants import _COLORS, _LABELS


def _set_mode(self, mode: str) -> None:
    if self._canvas is None:
        return
    self._mode = mode
    color = _COLORS[mode]
    self._wave_hi = tuple(bytes.fromhex(color[1:]))
    self._canvas.itemconfig(self._status_id, text=_LABELS[mode], fill=color)

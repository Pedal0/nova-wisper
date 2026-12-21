from __future__ import annotations

import math

from wisper.ui.tk.overlay._lerp_color import _lerp_color
from wisper.ui.tk.overlay.constants import _BAR_FREQS, _BAR_G, _BAR_PHASES, _BAR_W


def _update_bars(self, t: float) -> None:
    if self._canvas is None:
        return
    cy = self._height // 2 + 2
    for i, bid in enumerate(self._bars):
        h = 2 + 6 * (
            0.6 * (0.5 + 0.5 * math.sin(t * _BAR_FREQS[i] * 5.0 + _BAR_PHASES[i])) +
            0.4 * abs(math.sin(t * _BAR_FREQS[i] * 2.3 + _BAR_PHASES[i] * 0.7))
        )
        bx = self._wave_x + i * (_BAR_W + _BAR_G)
        self._canvas.coords(bid, bx, cy - h, bx + _BAR_W, cy + h)
        self._canvas.itemconfig(bid, fill=_lerp_color((83, 93, 115), self._wave_hi, h / 9.0))

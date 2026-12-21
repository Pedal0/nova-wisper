from __future__ import annotations

import math


def _update_text(self, now: float) -> None:
    if self._current_text == self._text_target:
        return
    progress = min(1.0, (now - self._text_started) / self._text_duration)
    count = self._text_from + math.ceil((len(self._text_target) - self._text_from) * progress)
    text = self._text_target[:count]
    if text != self._current_text:
        self._current_text = text
        self._canvas.itemconfig(self._text_id, text=self._visible_text(text))

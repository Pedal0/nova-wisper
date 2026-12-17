from __future__ import annotations

import time

from wisper.ui.tk.overlay.constants import _PLACEHOLDERS


def _on_processing(self, generation: int) -> None:
    if not self._is_current(generation):
        return
    self._set_mode("processing")
    self._stage_at = time.perf_counter()
    # Keep the provisional words in view while the local final decode runs.
    if self._text_target:
        self._current_text = self._text_target
        self._canvas.itemconfig(self._text_id, text=self._visible_text(self._current_text))
    else:
        self._canvas.itemconfig(self._text_id, text=_PLACEHOLDERS["processing"])

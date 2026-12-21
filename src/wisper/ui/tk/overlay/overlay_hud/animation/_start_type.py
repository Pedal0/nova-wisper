from __future__ import annotations

import time

from wisper.ui.tk.overlay.constants import _PLACEHOLDERS, _TEXT_SEC


def _start_type(self, text: str) -> None:
    if not self._visible or self._root is None or self._canvas is None:
        return
    full = text or ""
    cur = self._current_text or ""
    if full == self._text_target:
        return
    self._text_target = full
    if self._reduced_motion or cur.startswith(full):
        # ASR shortened the text (correction) — truncate without retyping
        self._current_text = full
        self._canvas.itemconfig(self._text_id, text=self._visible_text(full) if full else _PLACEHOLDERS["listening"])
        return

    # Common prefix: avoids restarting from scratch on minor corrections
    common = 0
    for a, b in zip(cur, full):
        if a == b:
            common += 1
        else:
            break

    self._text_from = common
    self._text_started = time.perf_counter()
    self._text_duration = min(_TEXT_SEC, (len(full) - common) * .012)
    self._ensure_animation()

from __future__ import annotations

import tkinter.font as tkfont

from wisper.ui.tk.overlay.constants import _BAR_G, _BAR_N, _BAR_W, _COLORS, _LABELS, _PLACEHOLDERS, _TEXT_COLOR


def _build_pill(self) -> None:
    assert self._canvas is not None
    c = self._canvas
    c.delete("all")

    # Initial image = frame 0 (drop)
    self._pill_img_id = c.create_image(0, 0, anchor="nw", image=self._morph_frames[0])
    cy = self._height // 2 + 2
    self._wave_x = 31
    self._bars = []
    for i in range(_BAR_N):
        bx = self._wave_x + i * (_BAR_W + _BAR_G)
        bid = c.create_rectangle(
            bx, cy - 3, bx + _BAR_W, cy + 3,
            fill=_COLORS["listening"], outline="", state="hidden",
        )
        self._bars.append(bid)
    text_x = 74
    self._font = tkfont.Font(family="Segoe UI", size=12)
    self._text_max_w = self._width - text_x - 28
    self._status_id = c.create_text(text_x, cy - 16, text=_LABELS["listening"], anchor="w",
                                    font=("Segoe UI", 9), fill=_COLORS["listening"], state="hidden")
    self._text_id = c.create_text(
        text_x, cy + 9, text=_PLACEHOLDERS["listening"], fill=_TEXT_COLOR,
        font=self._font, anchor="w", state="hidden",
    )
    self._content_ids = self._bars + [self._status_id, self._text_id]

from __future__ import annotations

import logging
import math
import time

from wisper.ui.tk.overlay.constants import _ENTER_SEC, _EXIT_SEC, _FRAME_SEC

logger = logging.getLogger(__name__)


def _tick(self) -> None:
    self._tick_after = None
    if self._root is None or self._canvas is None:
        return
    now = time.perf_counter()
    elapsed = now - self._last_tick
    self._last_tick = now
    target = 1.0 if self._visible else 0.0
    delta = target - self._fade_raw
    if self._reduced_motion:
        self._fade_raw = target
    elif delta:
        duration = _ENTER_SEC if self._visible else _EXIT_SEC
        self._fade_raw += math.copysign(min(abs(delta), elapsed / duration), delta)
    t = self._fade_raw
    if t > 0 or self._visible:
        # Morph frame: drop (0) → full panel (N-1)
        fi = round(t * (len(self._morph_frames) - 1))
        ambient = t == 1 and self._visible and not self._reduced_motion
        previous = self._rendered
        if ambient and (previous is None or previous[0] < len(self._morph_frames)):
            self._ambient_at = now  # Start at frame 0: no color jump after the morph.
        light_frame = int((now - self._ambient_at) * 4) % len(self._ambient_frames) if ambient else 0
        image_key = len(self._morph_frames) + light_frame if ambient else fi
        # The same curve in both directions prevents a jump when interrupted.
        alpha = 1.0 - (1.0 - t) ** 2
        y_rise = round(40 * (1.0 - t) ** 1.6)
        if t == 1 and self._visible and not self._reduced_motion:
            y_rise += round(2 * math.sin(now * 2.4))
        formed = t > 0.85
        if previous is None or image_key != previous[0]:
            image = self._ambient_frames[light_frame] if ambient else self._morph_frames[fi]
            self._canvas.itemconfig(self._pill_img_id, image=image)
        if previous is None or alpha != previous[1]:
            self._root.wm_attributes("-alpha", alpha)
        if previous is None or y_rise != previous[2]:
            self._root.geometry(f"{self._width}x{self._height}+{self._base_x}+{self._base_y + y_rise}")
        if self._halo and (previous is None or (image_key, alpha, y_rise) != previous[:3]):
            glow = self._ambient_glows[light_frame] if ambient else self._morph_glows[fi]
            try:
                self._halo.update(glow, alpha, self._base_x, self._base_y + y_rise)
            except OSError:
                logger.exception("Translucent halo stopped; dictation HUD remains available")
                self._halo.close()
                self._halo = None
                self._morph_glows.clear()
                self._ambient_glows.clear()
        if previous is None or formed != previous[3]:
            state = "normal" if formed else "hidden"
            for item in self._content_ids:
                self._canvas.itemconfig(item, state=state)
        self._rendered = image_key, alpha, y_rise, formed
        if formed:
            self._update_bars(0.0 if self._reduced_motion else now)
        if self._visible:
            self._update_text(now)
    else:
        if self._halo:
            self._halo.hide()
        self._root.wm_attributes("-alpha", 0.0)
        self._root.withdraw()
        self._current_text = self._text_target = ""
        self._rendered = None

    if (self._visible or t > 0) and not self._reduced_motion:
        self._next_tick += _FRAME_SEC
        finished = time.perf_counter()
        if self._next_tick <= finished:
            self._next_tick = finished + _FRAME_SEC
        delay = max(1, math.ceil((self._next_tick - finished) * 1000))
        self._tick_after = self._root.after(delay, self._tick)
    else:
        self._timer_precision(False)

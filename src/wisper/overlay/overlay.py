from __future__ import annotations

import ctypes
from collections.abc import Callable
import math
import time
import tkinter as tk
import tkinter.font as tkfont
from ctypes import wintypes

from PIL import Image, ImageDraw, ImageFilter, ImageTk

_CHROMA = "#010102"
_CHROMA_RGB = (1, 1, 2)
_TEXT_COLOR = "#f0f7ff"
_MUTED = "#a8bed2"
_COLORS = {"listening": "#82d8ec", "preview": "#98e2ee", "processing": "#c3b9ff",
           "final": "#d4c0ff", "inserting": "#90e4d1", "inserted": "#a0edc0", "status": "#a9c9fa"}
_LABELS = {"listening": "Écoute", "preview": "Aperçu provisoire", "processing": "Traitement",
           "final": "Texte final", "inserting": "Insertion", "inserted": "Terminé", "status": "Nova"}
_CAPTIONS = {"listening": "Maintenez Ctrl droit pour dicter", "preview": "Transcription locale · provisoire",
             "processing": "Finalisation locale en cours", "final": "Texte prêt pour l’application",
             "inserting": "Insertion dans l’application…", "inserted": "Texte inséré dans l’application",
             "status": "Information"}
_PLACEHOLDERS = {"listening": "Je vous écoute…", "processing": "Finalisation de la dictée…"}
_BAR_W, _BAR_G, _BAR_N = 3, 3, 5
_PAD = 7
_FINAL_WAIT_MS, _INSERT_WAIT_MS, _DONE_WAIT_MS = 400, 280, 1100
_FRAME_SEC = 1 / 60
_ENTER_SEC, _EXIT_SEC = 0.28, 0.18
_TEXT_SEC = 0.18
_ANIM_FRAMES = 28             # pre-generated frames: drop → pill
_BAR_FREQS  = [1.00, 1.35, 0.75, 1.60, 0.90]
_BAR_PHASES = [0.00, 0.52, 1.15, 1.87, 2.44]


def _screen_bottom_center(width: int, height: int) -> tuple[int, int]:
    try:
        work = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(work), 0):
            return (work.left + work.right - width) // 2, work.bottom - height - 40
        sw = ctypes.windll.user32.GetSystemMetrics(0)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        return (sw - width) // 2, sh - height - 80
    except Exception:
        return 800, 800


def _lerp_color(lo: tuple[int, int, int], hi: tuple[int, int, int], t: float) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        int(lo[0] + t * (hi[0] - lo[0])),
        int(lo[1] + t * (hi[1] - lo[1])),
        int(lo[2] + t * (hi[2] - lo[2])),
    )


def _reduced_motion() -> bool:
    enabled = ctypes.c_int(1)
    try:
        if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0):
            return not enabled.value  # SPI_GETCLIENTAREAANIMATION
    except (AttributeError, OSError):
        pass
    return False


def _pill_body(w: int, h: int, shape_w: int, shape_h: int) -> Image.Image:
    """Paint a dark, light-catching glass surface; no live desktop pixels are sampled."""
    x1 = (w - shape_w) // 2
    x2 = x1 + shape_w
    y1 = (h - shape_h) // 2
    y2 = y1 + shape_h
    radius = min(26, shape_w // 2, shape_h // 2)
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((x1, y1 + 3, x2, y2 + 3), radius, fill=(6, 12, 27, 135))
    base.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))

    grad = Image.new("RGBA", (shape_w, shape_h), (0, 0, 0, 255))
    gd = ImageDraw.Draw(grad)
    for yy in range(shape_h):
        t = yy / max(shape_h - 1, 1)
        gd.line(((0, yy), (shape_w, yy)), fill=(int(30 - 15*t), int(51 - 27*t), int(70 - 35*t), 255))
    mask = Image.new("L", (shape_w, shape_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shape_w - 1, shape_h - 1), radius, fill=255)
    grad.putalpha(mask)
    base.alpha_composite(grad, (x1, y1))

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((x1, y1, x2 - 1, y2 - 1), radius, outline=(168, 222, 246, 90), width=1)
    if shape_w > 120:
        od.line((x1 + radius, y1 + 2, x1 + shape_w // 2, y1 + 2), fill=(223, 248, 255, 65), width=1)
        od.line((x1 + radius, y2 - 3, x2 - radius, y2 - 3), fill=(86, 150, 177, 30), width=1)
    base.alpha_composite(ov)
    return base


def _composite(img: Image.Image, w: int, h: int) -> ImageTk.PhotoImage:
    """Composites RGBA onto chroma background → transparent pixels = #010102."""
    bg = Image.new("RGBA", (w, h), (*_CHROMA_RGB, 255))
    return ImageTk.PhotoImage(Image.alpha_composite(bg, img).convert("RGB"))


def _make_morph_frames(w: int, h: int) -> list[ImageTk.PhotoImage]:
    """
    Pre-generates a centered drop expanding into the glass panel.
    """
    ph = h - 2 * _PAD
    pw = w - 2 * _PAD
    drop = 54

    frames: list[ImageTk.PhotoImage] = []
    for i in range(_ANIM_FRAMES):
        t = i / max(_ANIM_FRAMES - 1, 1)
        # Smoothstep: eases in and out
        ts = t * t * (3 - 2 * t)

        shape_w = round(drop + ts * (pw - drop))
        shape_h = round(drop + ts * (ph - drop))
        img = _pill_body(w, h, shape_w, shape_h)
        frames.append(_composite(img, w, h))

    return frames


class OverlayHUD:
    """
    Glass-like floating dictation HUD anchored at the bottom-center of the primary work area.
    Appear animation: drop rises from below → morphs into panel (PIL frames).
    Transparency via wm_attributes('-transparentcolor') + GDI chroma key.
    """

    def __init__(self, width: int = 400, height: int = 120) -> None:
        self._width = max(400, width)  # Legacy 220 px settings cannot fit a staged transcript.
        self._height = max(120, height)
        self._root: tk.Tk | None = None
        self._canvas: tk.Canvas | None = None
        self._morph_frames: list[ImageTk.PhotoImage] = []
        self._pill_img_id: int = 0
        self._bars: list[int] = []
        self._text_id: int = 0
        self._content_ids: list[int] = []
        self._status_id = self._caption_id = self._step_id = self._ring_id = self._track_id = self._progress_id = 0
        self._mode = "listening"
        self._generation = 0
        self._stage_after: str | None = None
        self._stage_at = 0.0
        self._insert_requested = self._insert_done = False
        self._wave_hi = (130, 216, 236)
        self._visible = False
        self._current_text = ""
        self._text_target = ""
        self._text_from = 0
        self._text_started = 0.0
        self._text_duration = _TEXT_SEC
        self._flash_after: str | None = None
        self._fade_raw = 0.0
        self._tick_after: str | None = None
        self._last_tick = self._next_tick = 0.0
        self._rendered: tuple | None = None
        self._timer_active = False
        self._reduced_motion = False
        self._base_x = 0
        self._base_y = 0
        self._wave_x = 0
        self._font: tkfont.Font | None = None
        self._text_max_w = 0  # max available text width (px)

    def create_window(self) -> None:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

        self._root = tk.Tk()
        self._root.withdraw()
        self._root.overrideredirect(True)
        self._root.wm_attributes("-topmost", True)
        self._root.wm_attributes("-transparentcolor", _CHROMA)
        self._root.wm_attributes("-alpha", 0.0)
        self._root.configure(bg=_CHROMA)

        self._base_x, self._base_y = _screen_bottom_center(self._width, self._height)
        self._root.geometry(f"{self._width}x{self._height}+{self._base_x}+{self._base_y}")

        self._canvas = tk.Canvas(
            self._root,
            width=self._width,
            height=self._height,
            bg=_CHROMA,
            highlightthickness=0,
        )
        self._canvas.pack()
        self._root.bind("<Escape>", lambda _e: self.hide())
        self._root.bind("<Destroy>", self._on_destroy, add="+")

        # Pre-generate frames (drop → panel)
        self._morph_frames = _make_morph_frames(self._width, self._height)
        self._build_pill()

    def _build_pill(self) -> None:
        assert self._canvas is not None
        c = self._canvas
        c.delete("all")

        # Initial image = frame 0 (drop)
        self._pill_img_id = c.create_image(0, 0, anchor="nw", image=self._morph_frames[0])
        cy = self._height // 2 + 3
        self._wave_x = 25
        self._bars = []
        for i in range(_BAR_N):
            bx = self._wave_x + i * (_BAR_W + _BAR_G)
            bid = c.create_rectangle(
                bx, cy - 3, bx + _BAR_W, cy + 3,
                fill=_COLORS["listening"], outline="", state="hidden",
            )
            self._bars.append(bid)
        c.create_line(63, 29, 63, 92, fill="#41586a", width=1, tags="content", state="hidden")
        self._ring_id = c.create_arc(34, 23, 52, 41, start=0, extent=330,
                                     style="arc", outline=_COLORS["listening"], width=2, state="hidden")
        text_x = 77
        self._font = tkfont.Font(family="Segoe UI", size=12)
        self._text_max_w = self._width - text_x - 22
        self._status_id = c.create_text(text_x, 29, text=_LABELS["listening"], anchor="w",
                                        font=("Segoe UI Semibold", 10), fill=_COLORS["listening"], state="hidden")
        self._step_id = c.create_text(self._width - 28, 29, text="01 / 05", anchor="e",
                                      font=("Segoe UI", 9), fill=_MUTED, state="hidden")
        self._text_id = c.create_text(
            text_x, 60, text=_PLACEHOLDERS["listening"], fill=_TEXT_COLOR,
            font=self._font, anchor="w", state="hidden",
        )
        self._caption_id = c.create_text(text_x, 86, text=_CAPTIONS["listening"], anchor="w",
                                         font=("Segoe UI", 9), fill=_MUTED, state="hidden")
        self._track_id = c.create_line(text_x, 102, self._width - 28, 102,
                                       fill="#324655", width=2, capstyle="round", state="hidden")
        self._progress_id = c.create_line(text_x, 102, text_x + 36, 102,
                                          fill=_COLORS["listening"], width=2, capstyle="round", state="hidden")
        self._content_ids = self._bars + [self._ring_id, self._status_id, self._step_id,
                                          self._text_id, self._caption_id, self._track_id, self._progress_id]
        self._content_ids += c.find_withtag("content")

    # ── Public API ───────────────────────────────────────────────────────────

    def start(self) -> None:
        """Blocks on the tkinter mainloop."""
        if self._root:
            self._root.mainloop()

    def show(self) -> None:
        self._generation += 1
        self._visible = True
        if self._root:
            generation = self._generation
            self._root.after(0, lambda: self._on_show() if generation == self._generation else None)

    def hide(self) -> None:
        self._generation += 1
        self._visible = False
        generation = self._generation
        self.schedule(lambda: self._on_hide() if generation == self._generation else None)

    def update(self, text: str) -> None:
        if self._root and self._visible:
            generation = self._generation
            self._root.after(0, lambda: self._on_update(generation, text))

    def processing(self) -> None:
        generation = self._generation
        self.schedule(lambda: self._on_processing(generation))

    def final(self, text: str) -> None:
        generation = self._generation
        self.schedule(lambda: self._on_final(generation, text))

    def inserting(self) -> None:
        generation = self._generation
        self.schedule(lambda: self._request_insertion(generation))

    def inserted(self) -> None:
        generation = self._generation
        self.schedule(lambda: self._finish_insertion(generation))

    def flash(self, message: str, duration_ms: int = 2000) -> None:
        """
        Briefly show a status message in the overlay, then auto-hide.

        Designed for transient feedback like "Launching Discord..." or
        "LLM error: connection refused".  Thread-safe: schedules onto the
        main thread via root.after().
        """
        self._generation += 1
        generation = self._generation
        self._visible = True
        def _do() -> None:
            if generation != self._generation:
                return
            self._on_show()
            self._set_mode("status")
            self._start_type(message)
            if self._root:
                self._flash_after = self._root.after(
                    duration_ms, lambda: self.hide() if generation == self._generation else None)
        if self._root:
            self._root.after(0, _do)

    def schedule(self, func: "Callable[[], None]") -> None:
        """Marshal *func* onto the tkinter main thread.  Thread-safe."""
        if self._root:
            self._root.after(0, func)

    def close(self) -> None:
        if self._root:
            self._root.after(0, self._root.destroy)

    def _on_show(self) -> None:
        if not self._visible or self._root is None or self._canvas is None:
            return
        self._cancel_pending()
        self._current_text = self._text_target = ""
        self._insert_requested = self._insert_done = False
        self._set_mode("listening")
        self._canvas.itemconfig(self._text_id, text=_PLACEHOLDERS["listening"])
        self._reduced_motion = _reduced_motion()
        self._base_x, self._base_y = _screen_bottom_center(self._width, self._height)
        self._rendered = None  # Refresh geometry if the work area changed since last dictation.
        self._root.deiconify()
        self._ensure_animation()

    def _on_hide(self) -> None:
        self._cancel_pending()
        if self._root and self._tick_after is None:
            self._last_tick = self._next_tick = time.perf_counter()
            self._tick()

    def _cancel_pending(self) -> None:
        if self._root:
            for callback in (self._flash_after, self._stage_after):
                if callback:
                    self._root.after_cancel(callback)
        self._flash_after = self._stage_after = None

    def _is_current(self, generation: int) -> bool:
        return generation == self._generation and self._visible and self._root is not None

    def _set_mode(self, mode: str) -> None:
        if self._canvas is None:
            return
        self._mode = mode
        color = _COLORS[mode]
        self._wave_hi = tuple(bytes.fromhex(color[1:]))
        self._canvas.itemconfig(self._status_id, text=_LABELS[mode], fill=color)
        step = {"listening": "01", "preview": "01", "processing": "02", "final": "03",
                "inserting": "04", "inserted": "05"}.get(mode)
        self._canvas.itemconfig(self._step_id, text=f"{step} / 05" if step else "NOVA")
        self._canvas.itemconfig(self._caption_id, text=_CAPTIONS[mode])
        self._canvas.itemconfig(self._ring_id, outline=color)
        self._canvas.itemconfig(self._progress_id, fill=color)
        progress = {"listening": .12, "preview": .23, "processing": .42, "final": .64,
                    "inserting": .82, "inserted": 1, "status": .12}[mode]
        self._canvas.coords(self._progress_id, 77, 102, 77 + (self._width - 105) * progress, 102)

    def _on_update(self, generation: int, text: str) -> None:
        if not self._is_current(generation) or self._mode not in ("listening", "preview"):
            return
        self._set_mode("preview" if text else "listening")
        self._start_type(text)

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

    def _on_final(self, generation: int, text: str) -> None:
        if not self._is_current(generation):
            return
        delay = 220 - (time.perf_counter() - self._stage_at) * 1000 if self._mode == "processing" else 0
        if delay > 0 and not self._reduced_motion:
            self._stage_later(generation, math.ceil(delay), lambda: self._present_final(generation, text))
        else:
            self._present_final(generation, text)

    def _present_final(self, generation: int, text: str) -> None:
        if not self._is_current(generation):
            return
        self._set_mode("final")
        self._stage_at = time.perf_counter()
        self._start_type(text or "Aucun texte reconnu")
        if self._insert_requested:
            self._maybe_insert(generation)

    def _request_insertion(self, generation: int) -> None:
        if self._is_current(generation):
            self._insert_requested = True
            self._maybe_insert(generation)

    def _maybe_insert(self, generation: int) -> None:
        if self._mode != "final" or not self._is_current(generation):
            return
        delay = _FINAL_WAIT_MS - (time.perf_counter() - self._stage_at) * 1000
        if delay > 0 and not self._reduced_motion:
            self._stage_later(generation, math.ceil(delay), lambda: self._maybe_insert(generation))
            return
        self._set_mode("inserting")
        self._stage_at = time.perf_counter()
        if self._insert_done:
            self._maybe_complete(generation)

    def _finish_insertion(self, generation: int) -> None:
        if self._is_current(generation):
            self._insert_done = True
            self._maybe_complete(generation)

    def _maybe_complete(self, generation: int) -> None:
        if self._mode != "inserting" or not self._is_current(generation):
            return
        delay = _INSERT_WAIT_MS - (time.perf_counter() - self._stage_at) * 1000
        if delay > 0 and not self._reduced_motion:
            self._stage_later(generation, math.ceil(delay), lambda: self._maybe_complete(generation))
            return
        self._set_mode("inserted")
        self._stage_later(generation, _DONE_WAIT_MS, self.hide)

    def _stage_later(self, generation: int, delay_ms: int, callback: Callable[[], None]) -> None:
        if self._root:
            if self._stage_after:
                self._root.after_cancel(self._stage_after)
            def run() -> None:
                self._stage_after = None
                if self._is_current(generation):
                    callback()
            self._stage_after = self._root.after(delay_ms, run)

    def _timer_precision(self, active: bool) -> None:
        if active == self._timer_active:
            return
        try:
            # Windows otherwise rounds 16 ms timers to ~31 ms. Release while idle.
            fn = ctypes.windll.winmm.timeBeginPeriod if active else ctypes.windll.winmm.timeEndPeriod
            if fn(1) == 0:
                self._timer_active = active
        except (AttributeError, OSError):
            pass

    def _on_destroy(self, event) -> None:
        if event.widget is self._root:
            for callback in (self._tick_after, self._flash_after, self._stage_after):
                if callback:
                    self._root.after_cancel(callback)
            self._timer_precision(False)
            self._tick_after = self._flash_after = self._stage_after = None
            self._root = self._canvas = None

    def _ensure_animation(self) -> None:
        if self._root and (self._visible or self._fade_raw > 0):
            self._timer_precision(not self._reduced_motion)
            if self._tick_after is None:
                self._last_tick = self._next_tick = time.perf_counter()
                self._tick()

    # ── Main loop 60 fps ─────────────────────────────────────────────────────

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
            # The same curve in both directions prevents a jump when interrupted.
            alpha = 1.0 - (1.0 - t) ** 2
            y_rise = round(40 * (1.0 - t) ** 1.6)
            if t == 1 and self._visible and not self._reduced_motion:
                y_rise += round(2 * math.sin(now * 2.4))
            formed = t > 0.85
            previous = self._rendered
            if previous is None or fi != previous[0]:
                self._canvas.itemconfig(self._pill_img_id, image=self._morph_frames[fi])
            if previous is None or alpha != previous[1]:
                self._root.wm_attributes("-alpha", alpha)
            if previous is None or y_rise != previous[2]:
                self._root.geometry(f"{self._width}x{self._height}+{self._base_x}+{self._base_y + y_rise}")
            if previous is None or formed != previous[3]:
                state = "normal" if formed else "hidden"
                for item in self._content_ids:
                    self._canvas.itemconfig(item, state=state)
            self._rendered = fi, alpha, y_rise, formed
            if formed:
                self._update_bars(0.0 if self._reduced_motion else now)
            if self._visible:
                self._update_text(now)
        else:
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

    def _update_bars(self, t: float) -> None:
        if self._canvas is None:
            return
        cy = self._height // 2 + 3
        for i, bid in enumerate(self._bars):
            h = 2 + 6 * (
                0.6 * (0.5 + 0.5 * math.sin(t * _BAR_FREQS[i] * 5.0 + _BAR_PHASES[i])) +
                0.4 * abs(math.sin(t * _BAR_FREQS[i] * 2.3 + _BAR_PHASES[i] * 0.7))
            )
            bx = self._wave_x + i * (_BAR_W + _BAR_G)
            self._canvas.coords(bid, bx, cy - h, bx + _BAR_W, cy + h)
            self._canvas.itemconfig(bid, fill=_lerp_color((65, 116, 137), self._wave_hi, h / 9.0))
        if self._mode in ("processing", "inserting"):
            self._canvas.itemconfig(self._ring_id, start=(t * 260) % 360, extent=110)
        else:
            self._canvas.itemconfig(self._ring_id, start=0, extent=330)

    # ── Typewriter ───────────────────────────────────────────────────────────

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

    def _update_text(self, now: float) -> None:
        if self._current_text == self._text_target:
            return
        progress = min(1.0, (now - self._text_started) / self._text_duration)
        count = self._text_from + math.ceil((len(self._text_target) - self._text_from) * progress)
        text = self._text_target[:count]
        if text != self._current_text:
            self._current_text = text
            self._canvas.itemconfig(self._text_id, text=self._visible_text(text))

    def _visible_text(self, text: str) -> str:
        """Truncates from the start with '…' if text exceeds available width."""
        if not self._font or not text:
            return text
        if self._font.measure(text) <= self._text_max_w:
            return text
        lo, hi = 0, len(text)
        while lo < hi:
            middle = (lo + hi) // 2
            if self._font.measure("…" + text[middle:]) > self._text_max_w:
                lo = middle + 1
            else:
                hi = middle
        return "…" + text[lo:]

from __future__ import annotations

import ctypes
from collections.abc import Callable
import math
import time
import tkinter as tk
import tkinter.font as tkfont

from PIL import Image, ImageDraw, ImageTk

_CHROMA = "#010102"
_CHROMA_RGB = (1, 1, 2)
_TEXT_COLOR = "#d0e4ff"
_WAVE_LO = (0x4A, 0x6E, 0xF5)
_WAVE_HI = (0x90, 0xB8, 0xFF)
_BAR_W, _BAR_G, _BAR_N = 3, 3, 5
_PAD, _RADIUS = 5, 29
_FRAME_SEC = 1 / 60
_ENTER_SEC, _EXIT_SEC = 0.28, 0.18
_TEXT_SEC = 0.18
_ANIM_FRAMES = 28             # pre-generated frames: drop → pill
_BAR_FREQS  = [1.00, 1.35, 0.75, 1.60, 0.90]
_BAR_PHASES = [0.00, 0.52, 1.15, 1.87, 2.44]


def _screen_bottom_center(width: int, height: int) -> tuple[int, int]:
    try:
        sw = ctypes.windll.user32.GetSystemMetrics(0)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        return (sw - width) // 2, sh - height - 80
    except Exception:
        return 800, 960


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


def _pill_body(w: int, h: int, shape_w: int, shape_h: int, radius: int) -> Image.Image:
    """Generates the gradient body + rounded mask for a shape (w×h canvas)."""
    cx = w // 2
    x1 = cx - shape_w // 2
    x2 = cx + shape_w // 2
    y1 = (h - shape_h) // 2
    y2 = y1 + shape_h

    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # Vertical gradient #252538 → #171728
    grad = Image.new("RGBA", (shape_w, shape_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for yy in range(shape_h):
        tv = yy / max(shape_h - 1, 1)
        rv = int(0x25 * (1 - tv) + 0x17 * tv)
        bv = int(0x38 * (1 - tv) + 0x28 * tv)
        gd.line([(0, yy), (shape_w, yy)], fill=(rv, rv, bv, 255))

    mask = Image.new("L", (shape_w, shape_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, shape_w - 1, shape_h - 1], radius=radius, fill=255
    )
    grad.putalpha(mask)
    base.paste(grad, (x1, y1), grad)

    # White border + top highlight
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle(
        [x1, y1, x2 - 1, y2 - 1], radius=radius, outline=(255, 255, 255, 36), width=1
    )
    od.line([(x1 + radius, y1 + 1), (x2 - radius, y1 + 1)], fill=(255, 255, 255, 56))
    base.alpha_composite(ov)

    return base


def _composite(img: Image.Image, w: int, h: int) -> ImageTk.PhotoImage:
    """Composites RGBA onto chroma background → transparent pixels = #010102."""
    bg = Image.new("RGBA", (w, h), (*_CHROMA_RGB, 255))
    return ImageTk.PhotoImage(Image.alpha_composite(bg, img).convert("RGB"))


def _make_morph_frames(w: int, h: int) -> list[ImageTk.PhotoImage]:
    """
    Pre-generates _ANIM_FRAMES images:
      frame 0   = small drop (near-circle, centered)
      frame N-1 = full pill

    The shape starts as a slightly elongated vertical oval (water drop),
    then widens into a pill via smoothstep easing.
    """
    ph = h - 2 * _PAD          # final pill height
    pw = w - 2 * _PAD          # final pill width
    drop_w = int(ph * 0.82)    # initial width: slightly narrower = drop shape

    frames: list[ImageTk.PhotoImage] = []
    for i in range(_ANIM_FRAMES):
        t = i / max(_ANIM_FRAMES - 1, 1)
        # Smoothstep: eases in and out
        ts = t * t * (3 - 2 * t)

        shape_w = int(drop_w + ts * (pw - drop_w))
        shape_h = ph
        r = min(shape_w // 2, shape_h // 2, int(_RADIUS * ts + shape_w // 2 * (1 - ts)))
        r = max(1, r)

        img = _pill_body(w, h, shape_w, shape_h, r)
        frames.append(_composite(img, w, h))

    return frames


class OverlayHUD:
    """
    Glass pill anchored at bottom-center.
    Appear animation: drop rises from below → morphs into pill (PIL frames).
    Transparency via wm_attributes('-transparentcolor') + GDI chroma key.
    """

    def __init__(self, width: int = 310, height: int = 58) -> None:
        self._width = width
        self._height = height
        self._root: tk.Tk | None = None
        self._canvas: tk.Canvas | None = None
        self._morph_frames: list[ImageTk.PhotoImage] = []
        self._pill_img_id: int = 0
        self._bars: list[int] = []
        self._text_id: int = 0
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

        # Pre-generate frames (drop → pill)
        self._morph_frames = _make_morph_frames(self._width, self._height)
        self._build_pill()

    def _build_pill(self) -> None:
        assert self._canvas is not None
        c = self._canvas
        c.delete("all")

        # Initial image = frame 0 (drop)
        self._pill_img_id = c.create_image(0, 0, anchor="nw", image=self._morph_frames[0])

        # Waveform bars
        cy = self._height // 2
        self._wave_x = _PAD + 14
        self._bars = []
        for i in range(_BAR_N):
            bx = self._wave_x + i * (_BAR_W + _BAR_G)
            bid = c.create_rectangle(
                bx, cy - 3, bx + _BAR_W, cy + 3,
                fill=_lerp_color(_WAVE_LO, _WAVE_HI, 0.5),
                outline="",
                state="hidden",
            )
            self._bars.append(bid)

        # Text
        text_x = self._wave_x + _BAR_N * (_BAR_W + _BAR_G) + 10
        self._font = tkfont.Font(family="Segoe UI", size=10)
        self._text_max_w = self._width - text_x - _PAD - 8
        self._text_id = c.create_text(
            text_x, cy,
            text="",
            fill=_TEXT_COLOR,
            font=self._font,
            anchor="w",
            state="hidden",
        )

    # ── Public API ───────────────────────────────────────────────────────────

    def start(self) -> None:
        """Blocks on the tkinter mainloop."""
        if self._root:
            self._root.mainloop()

    def show(self) -> None:
        self._visible = True
        if self._root:
            self._root.after(0, self._on_show)

    def hide(self) -> None:
        self._visible = False
        self.schedule(self._ensure_animation)

    def update(self, text: str) -> None:
        if self._root and self._visible:
            self._root.after(0, self._start_type, text)

    def flash(self, message: str, duration_ms: int = 2000) -> None:
        """
        Briefly show a status message in the overlay, then auto-hide.

        Designed for transient feedback like "Launching Discord..." or
        "LLM error: connection refused".  Thread-safe: schedules onto the
        main thread via root.after().
        """
        def _do() -> None:
            self._visible = True
            self._on_show()
            self._start_type(message)
            if self._root:
                self._flash_after = self._root.after(duration_ms, self.hide)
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
        # A newer flash or a dictation owns the pill: drop an older flash's auto-hide.
        if self._flash_after:
            self._root.after_cancel(self._flash_after)
            self._flash_after = None
        self._canvas.itemconfig(self._text_id, text="")
        self._current_text = self._text_target = ""
        self._reduced_motion = _reduced_motion()
        self._root.deiconify()
        self._ensure_animation()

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
            for callback in (self._tick_after, self._flash_after):
                if callback:
                    self._root.after_cancel(callback)
            self._timer_precision(False)
            self._tick_after = self._flash_after = None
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
            # Morph frame: drop (0) → full pill (N-1)
            fi = round(t * (len(self._morph_frames) - 1))
            # The same curve in both directions prevents a jump when interrupted.
            alpha = 1.0 - (1.0 - t) ** 2
            y_rise = round(40 * (1.0 - t) ** 1.6)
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
                self._canvas.itemconfig(self._text_id, state=state)
                for bid in self._bars:
                    self._canvas.itemconfig(bid, state=state)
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
        cy = self._height // 2
        for i, bid in enumerate(self._bars):
            h = 2 + 6 * (
                0.6 * (0.5 + 0.5 * math.sin(t * _BAR_FREQS[i] * 5.0 + _BAR_PHASES[i])) +
                0.4 * abs(math.sin(t * _BAR_FREQS[i] * 2.3 + _BAR_PHASES[i] * 0.7))
            )
            bx = self._wave_x + i * (_BAR_W + _BAR_G)
            self._canvas.coords(bid, bx, cy - h, bx + _BAR_W, cy + h)
            self._canvas.itemconfig(bid, fill=_lerp_color(_WAVE_LO, _WAVE_HI, h / 8.0))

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
            if self._canvas:
                self._canvas.itemconfig(self._text_id, text=self._visible_text(full))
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

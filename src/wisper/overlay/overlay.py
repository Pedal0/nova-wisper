from __future__ import annotations

import ctypes
from collections.abc import Callable
import logging
import math
import time
import tkinter as tk
import tkinter.font as tkfont
from ctypes import wintypes

from PIL import Image, ImageDraw, ImageFilter, ImageTk

from wisper.overlay.halo import HaloWindow, premultiplied_bgra

logger = logging.getLogger(__name__)

_CHROMA = "#010102"
_CHROMA_RGB = (1, 1, 2)
_TEXT_COLOR = "#f3f4f8"
_COLORS = {"listening": "#bcd9ea", "preview": "#bcd9ea", "processing": "#d0c4e8",
           "final": "#d3d8e8", "inserting": "#c4dfd9", "inserted": "#c4dfd9", "status": "#bbc4d5"}
_LABELS = {"listening": "Écoute", "preview": "Aperçu provisoire", "processing": "Traitement",
           "final": "Texte final", "inserting": "Insertion", "inserted": "Terminé", "status": "Nova"}
_PLACEHOLDERS = {"listening": "Je vous écoute…", "processing": "Finalisation de la dictée…"}
_BAR_W, _BAR_G, _BAR_N = 3, 3, 5
_PAD = 12
_FINAL_WAIT_MS, _INSERT_WAIT_MS, _DONE_WAIT_MS = 400, 280, 1100
_FRAME_SEC = 1 / 60
_ENTER_SEC, _EXIT_SEC = 0.28, 0.18
_TEXT_SEC = 0.18
_ANIM_FRAMES = 28             # pre-generated frames: drop → pill
_AMBIENT_FRAMES = 32          # one slow circuit, pre-rendered; no PIL work per tick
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


def _pill_layers(w: int, h: int, shape_w: int, shape_h: int, phase: float = 0) -> tuple[Image.Image, Image.Image]:
    """Opaque Tk capsule and separately composited translucent Win32 halo."""
    x1 = (w - shape_w) // 2
    x2 = x1 + shape_w
    y1 = (h - shape_h) // 2
    y2 = y1 + shape_h
    radius = min(34, shape_w // 2, shape_h // 2)
    rim = Image.new("L", (w, h))
    ImageDraw.Draw(rim).rounded_rectangle((x1, y1, x2 - 1, y2 - 1), radius, outline=255, width=2)
    light = Image.new("RGBA", (w, h))
    ld = ImageDraw.Draw(light)
    stops = ((0.0, (56, 219, 255)), (.25, (195, 100, 255)), (.5, (255, 178, 84)),
             (.75, (255, 106, 182)), (1.0, (56, 219, 255)))
    for xx in range(w):
        along = (xx - x1) / max(1, shape_w - 1) / 2
        for top, bottom, pos in ((0, h // 2, along), (h // 2, h, 1 - along)):
            pos = (pos + phase) % 1
            for (start, lo), (end, hi) in zip(stops, stops[1:]):
                if pos <= end:
                    color = tuple(round(a + (b - a) * (pos - start) / (end - start)) for a, b in zip(lo, hi))
                    break
            ld.line((xx, top, xx, bottom - 1), fill=(*color, 255))
    halo = light.copy()
    halo.putalpha(rim.filter(ImageFilter.GaussianBlur(6)).point(lambda a: min(255, a * 2)))

    base = Image.new("RGBA", (w, h))
    grad = Image.new("RGBA", (shape_w, shape_h), (0, 0, 0, 255))
    gd = ImageDraw.Draw(grad)
    for yy in range(shape_h):
        t = yy / max(shape_h - 1, 1)
        gd.line(((0, yy), (shape_w, yy)), fill=(int(27 - 14*t), int(30 - 16*t), int(42 - 20*t), 255))
    mask = Image.new("L", (shape_w, shape_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shape_w - 1, shape_h - 1), radius, fill=255)
    grad.putalpha(mask)
    base.alpha_composite(grad, (x1, y1))
    light.putalpha(rim.point(lambda a: a * 0.92))
    base.alpha_composite(light)

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if shape_w > 120:
        od.line((x1 + radius, y1 + 2, x1 + shape_w // 2, y1 + 2), fill=(240, 244, 255, 43), width=1)
    base.alpha_composite(ov)
    # The Tk surface must have no semi-transparent pixels outside the capsule.
    body_mask = Image.new("L", (w, h))
    ImageDraw.Draw(body_mask).rounded_rectangle((x1, y1, x2 - 1, y2 - 1), radius, fill=255)
    base.putalpha(body_mask)
    return base, halo


def _composite(img: Image.Image, w: int, h: int) -> ImageTk.PhotoImage:
    """Composites RGBA onto chroma background → transparent pixels = #010102."""
    bg = Image.new("RGBA", (w, h), (*_CHROMA_RGB, 255))
    return ImageTk.PhotoImage(Image.alpha_composite(bg, img).convert("RGB"))


def _make_morph_frames(w: int, h: int) -> tuple[list[ImageTk.PhotoImage], list[bytes]]:
    """
    Pre-generates a centered drop expanding into the glass panel.
    """
    ph = h - 2 * _PAD
    pw = w - 2 * _PAD
    drop = 50

    frames: list[ImageTk.PhotoImage] = []
    halos: list[bytes] = []
    for i in range(_ANIM_FRAMES):
        t = i / max(_ANIM_FRAMES - 1, 1)
        # Smoothstep: eases in and out
        ts = t * t * (3 - 2 * t)

        shape_w = round(drop + ts * (pw - drop))
        shape_h = round(drop + ts * (ph - drop))
        body, halo = _pill_layers(w, h, shape_w, shape_h)
        frames.append(_composite(body, w, h))
        halos.append(premultiplied_bgra(halo))

    return frames, halos


def _make_ambient_frames(w: int, h: int) -> tuple[list[ImageTk.PhotoImage], list[bytes]]:
    frames, halos = [], []
    for i in range(_AMBIENT_FRAMES):
        body, halo = _pill_layers(w, h, w - 2 * _PAD, h - 2 * _PAD, i / _AMBIENT_FRAMES)
        frames.append(_composite(body, w, h))
        halos.append(premultiplied_bgra(halo))
    return frames, halos


class OverlayHUD:
    """
    Glass-like floating dictation HUD anchored at the bottom-center of the primary work area.
    Appear animation: drop rises from below → morphs into panel (PIL frames).
    Transparency via wm_attributes('-transparentcolor') + GDI chroma key.
    """

    def __init__(self, width: int = 380, height: int = 90) -> None:
        self._width = max(380, width)  # Legacy 220 px settings cannot fit a staged transcript.
        self._height = max(90, height)
        self._root: tk.Tk | None = None
        self._canvas: tk.Canvas | None = None
        self._morph_frames: list[ImageTk.PhotoImage] = []
        self._ambient_frames: list[ImageTk.PhotoImage] = []
        self._morph_glows: list[bytes] = []
        self._ambient_glows: list[bytes] = []
        self._halo: HaloWindow | None = None
        self._pill_img_id: int = 0
        self._bars: list[int] = []
        self._text_id: int = 0
        self._content_ids: list[int] = []
        self._status_id = 0
        self._mode = "listening"
        self._generation = 0
        self._stage_after: str | None = None
        self._stage_at = 0.0
        self._insert_requested = self._insert_done = False
        self._wave_hi = (188, 217, 234)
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
        self._ambient_at = 0.0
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
        try:
            self._halo = HaloWindow(self._root.winfo_id(), self._width, self._height)
        except OSError:
            logger.exception("Translucent halo unavailable; the Tk capsule remains visible")

        # Pre-generate frames (drop → panel)
        self._morph_frames, self._morph_glows = _make_morph_frames(self._width, self._height)
        self._ambient_frames, self._ambient_glows = _make_ambient_frames(self._width, self._height)
        if self._halo is None:
            self._morph_glows.clear()
            self._ambient_glows.clear()
        self._build_pill()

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
        self._root.update_idletasks()  # Let Tk create its outer HWND before positioning the glow.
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
            if self._halo:
                self._halo.close()
                self._halo = None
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

from __future__ import annotations

from PIL import ImageTk

from wisper.ui.tk.halo.premultiplied_bgra import premultiplied_bgra
from wisper.ui.tk.overlay._composite import _composite
from wisper.ui.tk.overlay._pill_layers import _pill_layers
from wisper.ui.tk.overlay.constants import _ANIM_FRAMES, _PAD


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

from __future__ import annotations

from PIL import ImageTk

from wisper.ui.tk.halo.premultiplied_bgra import premultiplied_bgra
from wisper.ui.tk.overlay._composite import _composite
from wisper.ui.tk.overlay._pill_layers import _pill_layers
from wisper.ui.tk.overlay.constants import _AMBIENT_FRAMES, _PAD


def _make_ambient_frames(w: int, h: int) -> tuple[list[ImageTk.PhotoImage], list[bytes]]:
    frames, halos = [], []
    for i in range(_AMBIENT_FRAMES):
        body, halo = _pill_layers(w, h, w - 2 * _PAD, h - 2 * _PAD, i / _AMBIENT_FRAMES)
        frames.append(_composite(body, w, h))
        halos.append(premultiplied_bgra(halo))
    return frames, halos

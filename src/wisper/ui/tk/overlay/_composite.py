from __future__ import annotations

from PIL import Image, ImageTk

from wisper.ui.tk.overlay.constants import _CHROMA_RGB


def _composite(img: Image.Image, w: int, h: int) -> ImageTk.PhotoImage:
    """Composites RGBA onto chroma background → transparent pixels = #010102."""
    bg = Image.new("RGBA", (w, h), (*_CHROMA_RGB, 255))
    return ImageTk.PhotoImage(Image.alpha_composite(bg, img).convert("RGB"))

from __future__ import annotations

from PIL import Image, ImageDraw


def _make_icon(recording: bool = False) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((6, 6, 58, 58), fill=(220, 65, 65, 255) if recording else (80, 140, 255, 255))
    d.ellipse((22, 18, 42, 38), fill=(255, 255, 255, 210))
    return img

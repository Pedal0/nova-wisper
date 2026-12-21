from __future__ import annotations

from PIL import Image, ImageChops


def premultiplied_bgra(image: Image.Image) -> bytes:
    r, g, b, a = image.convert("RGBA").split()
    return Image.merge("RGBA", (ImageChops.multiply(b, a), ImageChops.multiply(g, a),
                                ImageChops.multiply(r, a), a)).tobytes()

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter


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

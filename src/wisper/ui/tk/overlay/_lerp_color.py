from __future__ import annotations


def _lerp_color(lo: tuple[int, int, int], hi: tuple[int, int, int], t: float) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        int(lo[0] + t * (hi[0] - lo[0])),
        int(lo[1] + t * (hi[1] - lo[1])),
        int(lo[2] + t * (hi[2] - lo[2])),
    )

from __future__ import annotations


def turn_for(turns: list, start: float, end: float):
    """The turn covering most of [start, end], else one less than a second away (overlap < 0 is a distance)."""
    reach = lambda turn: min(end, turn["end"]) - max(start, turn["start"])
    best = max(turns, key=reach, default=None)
    return best if best is not None and reach(best) > -1 else None

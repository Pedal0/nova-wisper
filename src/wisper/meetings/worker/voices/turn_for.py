from __future__ import annotations


def turn_for(turns: list, start: float, end: float):
    """The longest turn of the voice heard most in [start, end], else one less than a second away.

    A sentence two people share goes whole to the one who speaks more of it.
    """
    reach = lambda turn: min(end, turn["end"]) - max(start, turn["start"])  # < 0 is a distance
    heard = {}
    for turn in turns:
        heard[turn["speaker"]] = heard.get(turn["speaker"], 0) + max(0, reach(turn))
    best = max(turns, key=lambda turn: (heard[turn["speaker"]], reach(turn)), default=None)
    return best if best is not None and reach(best) > -1 else None

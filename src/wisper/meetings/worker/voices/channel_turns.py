from __future__ import annotations

import numpy as np

from wisper.meetings.worker.voices.spans import spans


def channel_turns(probabilities: np.ndarray) -> list[dict]:
    """Speaker turns, in seconds, from the activity of each channel. Two voices at once give two turns.

    solo: the longest part of the turn where this voice surely speaks, and alone: the only one fit for a voice print.
    sure: False when the model doubts the whole turn.
    """
    active = probabilities > .5
    # Only speech found here is transcribed: a voice the model doubts still counts when it hears nobody else.
    likeliest = probabilities.argmax(axis=1)
    doubtful = ~active.any(axis=1) & (probabilities.max(axis=1) > .3)
    active[doubtful, likeliest[doubtful]] = True
    turns = []
    for channel in np.flatnonzero(active.any(axis=0)):
        others = np.delete(active, channel, axis=1).any(axis=1)
        for start, end in spans(active[:, channel], gap=30):
            if end - start < 20:
                continue
            solo = max(spans(~(others | doubtful)[start:end]), key=lambda s: s[1] - s[0], default=(0, 0))
            turns.append({"channel": int(channel), "start": start / 100, "end": end / 100,
                          "solo": ((start + solo[0]) / 100, (start + solo[1]) / 100),
                          "sure": bool((probabilities[start:end, channel] > .5).any()), "overlap": bool(others[start:end].mean() > .5)})
    return sorted(turns, key=lambda t: t["start"])

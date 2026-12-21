from types import SimpleNamespace


def collapse_overlaps(turns):
    """Keep mixed speech once, explicitly unassigned, rather than transcribing it twice."""
    regions = []
    for turn in sorted(turns, key=lambda t: t.start):
        if regions and turn.start < regions[-1].end:
            last = regions[-1]
            last.end = max(last.end, turn.end)
            last.overlap = last.overlap or last.speaker != turn.speaker
            if last.overlap:
                last.speaker = -1
        else:
            regions.append(SimpleNamespace(start=turn.start, end=turn.end, speaker=turn.speaker, overlap=False))
    return regions

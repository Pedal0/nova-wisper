from __future__ import annotations

from wisper.meetings.worker.constants import PAUSE, WINDOW


def next_window(turns: list, cursor: float, ready: float, final: bool):
    """(start, end, closed) of the next passage after `cursor`, or None when only silence is left.

    Only speech found by the diarization is decoded (a microphone track is mostly silence), but a passage
    runs on through pauses shorter than PAUSE, whoever speaks: no word between two turns is lost.
    closed: the passage ends in a long pause or the end of the audio, so its last sentence is complete.
    """
    later = [t for t in turns if t["end"] > cursor]
    if not later:
        return None
    start, run_end, closed = max(cursor, later[0]["start"] - .3), later[0]["end"], final
    for turn in later[1:]:
        if turn["start"] - run_end >= PAUSE:
            closed = True
            break
        run_end = max(run_end, turn["end"])
    closed = closed or ready - run_end >= PAUSE
    end = min(run_end + .3, ready) if closed else ready
    return (start, start + WINDOW, False) if end - start > WINDOW else (start, end, closed)

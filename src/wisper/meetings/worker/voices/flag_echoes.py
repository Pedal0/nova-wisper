from bisect import bisect_left, bisect_right

from wisper.meetings.worker.audio.audio_window import audio_window
from wisper.meetings.worker.voices.echo_pair import echo_pair


def flag_echoes(folder, data, tracks, changed):
    system = [s for s in data["segments"] if s["source"] == "system" and s["text"]]
    starts = [s["start"] for s in system]
    for segment in data["segments"]:
        if segment["source"] != "microphone" or not segment["text"] or segment.get("include_duplicate"):
            continue
        for other in system[bisect_left(starts, segment["start"] - .8):bisect_right(starts, segment["start"] + .8)]:
            if not ({segment["id"], other["id"]} & changed) or abs(segment["end"] - other["end"]) > .8:
                continue
            first = audio_window(folder, tracks["microphone"], segment["start"], segment["end"])
            second = audio_window(folder, tracks["system"], other["start"], other["end"])
            if echo_pair(segment, other, first, second):
                segment["duplicate_of"] = other["id"]
                break

from __future__ import annotations


def resume_old_meeting(data: dict) -> None:
    """A meeting begun before continuous transcription carries on after its last transcribed passage.

    Its untranscribed placeholders go, and their audio is diarized again into speaker turns.
    """
    if "asr_until" in data:
        return
    data["asr_until"], data["turns"] = {}, []
    for track in data["tracks"]:
        own = [s for s in data["segments"] if s.get("source") == track["source"]]
        waiting = [s["start"] for s in own if not s.get("done") and not s.get("text")]
        # From the first untranscribed passage: a passage corrected by hand after it may then appear twice, none is lost.
        cursor = min(waiting) if waiting else max((s["end"] for s in own if s.get("done")), default=0.0)
        data["asr_until"][track["source"]] = cursor
        if waiting:  # a finished meeting is left as it is: all its speech was already in passages
            late = {c["file"] for c in track["chunks"] if c["start"] + c["duration"] > cursor}
            data["diarized_chunks"] = [f for f in data.get("diarized_chunks", []) if f not in late]
    data["segments"] = [s for s in data["segments"] if s.get("done", True) or s.get("text")]

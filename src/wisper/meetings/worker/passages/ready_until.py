from __future__ import annotations


def ready_until(track: dict, diarized: set) -> float:
    """End of the track's audio whose speaker turns are known, from its start."""
    end = 0.0
    for chunk in sorted(track["chunks"], key=lambda c: c["start"]):
        if chunk["file"] not in diarized:
            break
        end = chunk["start"] + chunk["duration"]
    return end

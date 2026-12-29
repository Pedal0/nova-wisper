from __future__ import annotations

from wisper.meetings.store.redirect_channels import redirect_channels
from wisper.meetings.worker.constants import SAME_VOICE
from wisper.meetings.worker.voices.likeness import likeness
from wisper.meetings.worker.voices.unnamed import unnamed


def link_voices(data: dict, source: str, key: str) -> str:
    """Joins `key` to the speaker it sounds like, if any: heard on the other track, or before the channels started again.

    Never two voices with a channel on the same track: the diarizer heard them apart. Two extracts each at least, as one
    alone may be noise. Two names given by the user stay two people. Returns the key kept.
    """
    speakers, voice = data["speakers"], data["speakers"][key]
    if len(voice["embeddings"]) < 2:
        return key
    apart = {k for channel in data["channels"][source].values() for k in channel["speakers"]}
    alike = [(likeness(other, voice["centroid"]), k) for k, other in speakers.items()
             if k not in apart and len(other.get("embeddings") or []) >= 2
             and (unnamed(voice) or unnamed(other) or voice["name"] == other["name"])]
    score, kept = max(alike, default=(-1.0, key))
    if score < SAME_VOICE:
        return key
    if unnamed(speakers[kept]):
        speakers[kept].update(name=voice["name"] if not unnamed(voice) else speakers[kept]["name"], profile_id=voice.get("profile_id"))
    for item in data["segments"] + data.get("turns", []):
        if item["speaker"] == key:
            item["speaker"] = kept
    redirect_channels(data, key, kept)
    del speakers[key]
    return kept

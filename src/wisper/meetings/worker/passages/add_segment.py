from __future__ import annotations

import uuid

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.worker.voices.turn_for import turn_for


def add_segment(data: dict, track: dict, turns: list, start: float, end: float, text: str) -> set:
    """One transcribed passage, given the voice of the turn it falls in. Returns its id, or nothing when empty."""
    if not text:
        return set()
    turn = turn_for(turns, start, end)
    speaker = turn["speaker"] if turn else "unknown"
    if speaker == "unknown":
        data["speakers"].setdefault(speaker, {"name": "Voix à identifier", "embeddings": [], "model": EMBEDDING_MODEL})
    chunk = next((c for c in reversed(track["chunks"]) if c["start"] <= start), track["chunks"][0])
    segment = {"id": uuid.uuid4().hex, "file": chunk["file"], "source": track["source"], "start": start, "end": end,
               "speaker": speaker, "embedding": turn["embedding"] if turn else None,
               "overlap": bool(turn and turn["overlap"]), "text": text, "done": True}
    data["segments"].append(segment)
    return {segment["id"]}

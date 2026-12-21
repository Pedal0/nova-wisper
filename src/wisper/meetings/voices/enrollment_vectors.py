import numpy as np

from wisper.meetings.voices.normalized import normalized


def enrollment_vectors(data: dict, speaker_id: str) -> list:
    samples = [s for s in data["segments"] if s["speaker"] == speaker_id and s.get("embedding")
               and not s.get("overlap") and not s.get("duplicate_of") and s["end"] - s["start"] >= 1.5][-8:]
    if sum(s["end"] - s["start"] for s in samples) < 3:
        return []
    return [normalized(np.mean([normalized(s["embedding"]) for s in samples], axis=0)).tolist()]

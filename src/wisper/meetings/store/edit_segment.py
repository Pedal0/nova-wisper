from datetime import datetime

import numpy as np

from wisper.meetings.voices.normalized import normalized


def edit_segment(data: dict, segment_id: str, text: str, speaker_id: str) -> None:
    if speaker_id not in data["speakers"]:
        raise ValueError("Intervenant introuvable")
    segment = next(s for s in data["segments"] if s["id"] == segment_id)
    previous_speaker = segment["speaker"]
    segment.setdefault("history", []).append({"text": segment["text"], "speaker": segment["speaker"],
                                              "at": datetime.now().astimezone().isoformat()})
    if text.strip() != segment["text"]:
        segment["done"] = True
    segment["text"], segment["speaker"] = text.strip(), speaker_id
    if previous_speaker != speaker_id:
        from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
        for key in (previous_speaker, speaker_id):
            speaker = data["speakers"][key]
            refs = [normalized(s["embedding"]).tolist() for s in data["segments"]
                    if s["speaker"] == key and s.get("embedding") and not s.get("overlap")
                    and not s.get("duplicate_of") and s["end"] - s["start"] >= 1.5][-8:]
            speaker["embeddings"] = refs
            speaker["model"] = EMBEDDING_MODEL
            if refs:
                speaker["centroid"] = normalized(np.mean(refs, axis=0)).tolist()
            else:
                speaker.pop("centroid", None)
    data["summary_stale"] = True

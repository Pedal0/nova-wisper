from __future__ import annotations

import uuid

import numpy as np

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.match_voice import match_voice
from wisper.meetings.voices.normalized import normalized
from wisper.meetings.worker.constants import NEW_VOICE
from wisper.meetings.worker.constants import SAME_VOICE
from wisper.meetings.worker.constants import TIE_MARGIN


def speaker_for(vector, speakers: dict, profiles: dict) -> str:
    query = normalized(vector)
    candidates = []
    for key, speaker in speakers.items():
        if speaker.get("centroid") and speaker.get("model") == EMBEDDING_MODEL:
            reference = normalized(speaker["centroid"])
            if reference.shape == query.shape:
                candidates.append((float(query @ reference), key))
    candidates.sort(reverse=True)
    if candidates and candidates[0][0] >= NEW_VOICE:
        if candidates[0][0] < SAME_VOICE or len(candidates) > 1 and candidates[0][0] - candidates[1][0] < TIE_MARGIN:
            return "unknown"
        key = candidates[0][1]
        refs = speakers[key].setdefault("embeddings", [])
        refs.append(query.tolist())
        del refs[:-8]
        speakers[key]["centroid"] = normalized(np.mean(refs, axis=0)).tolist()
        return key
    key = "speaker_" + uuid.uuid4().hex[:8]
    profile_id, score = match_voice(query, profiles, EMBEDDING_MODEL)
    speakers[key] = {"name": profiles[profile_id]["name"] if profile_id else f"Intervenant {len(speakers) + 1}",
                     "profile_id": profile_id, "match_score": score, "centroid": query.tolist(),
                     "embeddings": [query.tolist()], "model": EMBEDDING_MODEL}
    return key

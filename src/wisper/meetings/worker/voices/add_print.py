import numpy as np

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.normalized import normalized


def add_print(speaker: dict, vector) -> None:
    """The speaker's voice print is the mean of its last 8 clean extracts."""
    refs = (speaker.get("embeddings") or []) + [normalized(vector).tolist()]
    speaker["embeddings"], speaker["model"] = refs[-8:], EMBEDDING_MODEL
    speaker["centroid"] = normalized(np.mean(speaker["embeddings"], axis=0)).tolist()

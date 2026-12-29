from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.normalized import normalized


def likeness(speaker: dict, vector) -> float:
    """Cosine between a voice print and a speaker's, -1 when the speaker has none from this model."""
    if not speaker.get("centroid") or speaker.get("model") != EMBEDDING_MODEL:
        return -1.0
    reference, query = normalized(speaker["centroid"]), normalized(vector)
    return float(reference @ query) if reference.shape == query.shape else -1.0

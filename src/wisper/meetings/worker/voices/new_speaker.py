import itertools
import uuid

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL


def new_speaker(speakers: dict) -> str:
    taken = {s["name"] for s in speakers.values()}
    key = "speaker_" + uuid.uuid4().hex[:8]
    # Counted on from the speakers there are: the number of someone since named must not go to someone else.
    first = len(speakers.keys() - {"unknown"}) + 1
    name = next(n for n in (f"Intervenant {i}" for i in itertools.count(first)) if n not in taken)
    speakers[key] = {"name": name, "profile_id": None, "match_score": 0.0, "embeddings": [], "model": EMBEDDING_MODEL}
    return key

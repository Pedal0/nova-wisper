from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.match_voice import match_voice
from wisper.meetings.worker.voices.unnamed import unnamed


def recognize(speaker: dict, profiles: dict) -> None:
    """Names a speaker after a remembered voice. Tried at each new extract: the print gets surer as they add up."""
    if not unnamed(speaker):
        return
    profile_id, speaker["match_score"] = match_voice(speaker["centroid"], profiles, EMBEDDING_MODEL)
    if profile_id:
        speaker["profile_id"], speaker["name"] = profile_id, profiles[profile_id]["name"]

from __future__ import annotations

import numpy as np

from wisper.meetings.worker.constants import OWN_VOICE, SAME_EXTRACT, SAME_VOICE
from wisper.meetings.worker.voices.add_print import add_print
from wisper.meetings.worker.voices.give_passages import give_passages
from wisper.meetings.worker.voices.likeness import likeness
from wisper.meetings.worker.voices.new_speaker import new_speaker


def voice_for(data: dict, channel: dict, source: str, start: float, end: float, vector) -> tuple[str, bool]:
    """The meeting speaker of a turn on one diarizer channel, and whether its voice print fits that speaker.

    channel: {"speakers": keys heard on it, the latest last, "odd": extracts that sound like none of them}.
    vector: the voice print of the turn, or None when it is too short or never alone.

    A channel is one voice, but past 8 people the diarizer has to share channels. Two extracts that sound like each
    other and not like the channel are someone else. One alone is a laugh or an echo: the channel is still trusted.
    """
    speakers = data["speakers"]
    if not channel["speakers"]:
        channel["speakers"].append(new_speaker(speakers))
    latest = channel["speakers"][-1]
    if vector is None:
        return latest, False
    heard = [k for k in channel["speakers"] if speakers[k].get("centroid")]
    if not heard:
        add_print(speakers[latest], vector)
        return latest, True
    best = max(heard, key=lambda k: likeness(speakers[k], vector))
    if likeness(speakers[best], vector) >= OWN_VOICE:
        add_print(speakers[best], vector)
        channel["speakers"].remove(best)
        channel["speakers"].append(best)
        return best, True
    alike = [o for o in channel["odd"] if float(np.dot(o["vector"], vector)) >= SAME_EXTRACT]
    if not alike:
        channel["odd"].append({"start": start, "end": end, "vector": vector, "speaker": latest})
        return latest, False
    channel["odd"] = [o for o in channel["odd"] if o not in alike]
    both = np.mean([o["vector"] for o in alike] + [vector], axis=0)
    known = max(speakers, key=lambda k: likeness(speakers[k], both))
    key = known if likeness(speakers[known], both) >= SAME_VOICE else new_speaker(speakers)
    for odd in alike:
        add_print(speakers[key], odd["vector"])
        give_passages(data, source, odd["speaker"], key, odd["start"], odd["end"])
    add_print(speakers[key], vector)
    if key in channel["speakers"]:
        channel["speakers"].remove(key)
    channel["speakers"].append(key)
    return key, True

"""A voice heard through a call scores only ~0.6-0.8 against itself: it must not spawn a new speaker each turn."""
import math

import numpy as np

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.worker.voices.speaker_for import speaker_for


def voice(cosine_to_x: float, side: int = 1):
    angle = math.acos(cosine_to_x)
    return [math.cos(angle), side * math.sin(angle)]


def known(*vectors):
    return {f"spk{i}": {"name": f"Intervenant {i + 1}", "centroid": list(v), "embeddings": [list(v)], "model": EMBEDDING_MODEL}
            for i, v in enumerate(vectors)}


def test_same_voice_through_a_call_joins_its_speaker():
    speakers = known([1, 0])
    assert speaker_for(voice(.7), speakers, {}) == "spk0"
    assert len(speakers) == 1


def test_clearly_different_voice_is_a_new_speaker():
    speakers = known([1, 0])
    key = speaker_for(voice(.2), speakers, {})
    assert key not in ("spk0", "unknown") and len(speakers) == 2


def test_uncertain_voice_waits_unattributed_instead_of_adding_a_speaker():
    speakers = known([1, 0])
    assert speaker_for(voice(.58), speakers, {}) == "unknown"
    assert len(speakers) == 1


def test_a_tie_between_two_speakers_adds_no_third_one():
    speakers = known(voice(.95), voice(.95, side=-1))
    assert speaker_for([1, 0], speakers, {}) == "unknown"
    assert len(speakers) == 2


def test_a_long_noisy_call_keeps_one_speaker_per_voice():
    rng = np.random.default_rng(7)
    anchors = np.eye(64)[:2]
    speakers = {}
    for turn in range(200):
        anchor = anchors[int(turn % 7 == 0)]
        noise = rng.normal(size=64)
        noise -= (noise @ anchor) * anchor
        cosine = rng.uniform(.8, .92)  # two turns of one voice then score about 0.64-0.85, as through a call
        speaker_for((cosine * anchor + math.sqrt(1 - cosine**2) * noise / np.linalg.norm(noise)).tolist(), speakers, {})
    assert len([key for key in speakers if key != "unknown"]) == 2

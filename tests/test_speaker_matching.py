"""From the diarizer's channels to the meeting's speakers: one voice, one speaker, whatever the channel or the track."""
import numpy as np
import pytest

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.store.redirect_channels import redirect_channels
from wisper.meetings.worker.voices.channel_turns import channel_turns
from wisper.meetings.worker.voices.link_voices import link_voices
from wisper.meetings.worker.voices.recognize import recognize
from wisper.meetings.worker.voices.voice_for import voice_for

RNG = np.random.default_rng(7)
ALICE, BOB, CAROL, NOISE, LAUGH = np.linalg.qr(RNG.normal(size=(64, 5)))[0].T


def heard(voice, likeness=.88):
    """An extract of a voice through a call: two of them score about .77 together."""
    noise = RNG.normal(size=64)
    noise -= (noise @ voice) * voice
    return (likeness * voice + np.sqrt(1 - likeness**2) * noise / np.linalg.norm(noise)).tolist()


class Meeting:
    def __init__(self):
        self.data = {"segments": [], "speakers": {}, "turns": [], "channels": {}}
        self.clock = 0

    def say(self, channel, vector, source="system", **segment):
        """A turn on a channel, transcribed at once. Returns its passage."""
        state = self.data["channels"].setdefault(source, {}).setdefault(str(channel), {"speakers": [], "odd": []})
        start, self.clock = self.clock, self.clock + 3
        key, fits = voice_for(self.data, state, source, start, start + 2, vector)
        if fits:
            key = link_voices(self.data, source, key)
        self.data["segments"].append({"source": source, "start": start, "end": start + 2, "speaker": key, **segment})
        return self.data["segments"][-1]


def test_a_channel_is_one_speaker_even_when_turns_are_too_short_for_a_print():
    meeting = Meeting()
    passages = [meeting.say(0, v) for v in (None, heard(ALICE), None, heard(ALICE), heard(ALICE))]
    assert len({p["speaker"] for p in passages}) == len(meeting.data["speakers"]) == 1
    meeting.say(1, None)
    assert [s["name"] for s in meeting.data["speakers"].values()] == ["Intervenant 1", "Intervenant 2"]


def test_a_second_person_on_a_channel_gets_their_own_speaker_and_first_passage_back():
    # Past 8 people the diarizer has no channel left: the ninth shares one.
    meeting = Meeting()
    alice = [meeting.say(0, heard(ALICE)) for _ in range(3)]
    bob = [meeting.say(0, heard(BOB)) for _ in range(2)]
    after = meeting.say(0, None)
    alice.append(meeting.say(0, heard(ALICE)))
    assert len({p["speaker"] for p in alice}) == len({p["speaker"] for p in bob}) == 1
    assert alice[0]["speaker"] != bob[0]["speaker"] == after["speaker"]  # a short turn follows the voice just heard


def test_a_laugh_or_an_echo_alone_makes_nobody_new():
    meeting = Meeting()
    passages = [meeting.say(0, v) for v in (heard(ALICE), heard(ALICE), heard(LAUGH), heard(NOISE), heard(ALICE))]
    assert len({p["speaker"] for p in passages}) == len(meeting.data["speakers"]) == 1
    assert len(next(iter(meeting.data["speakers"].values()))["embeddings"]) == 3  # nor does it blur the voice


def test_a_passage_corrected_by_hand_keeps_its_speaker():
    meeting = Meeting()
    meeting.say(0, heard(ALICE)), meeting.say(0, heard(ALICE))
    corrected = meeting.say(0, heard(BOB), history=[{"speaker": "x"}])
    kept, second = corrected["speaker"], meeting.say(0, heard(BOB))
    assert corrected["speaker"] == kept != second["speaker"]


def test_the_same_voice_on_both_tracks_is_one_speaker_who_keeps_the_name_given():
    meeting = Meeting()
    first = [meeting.say(0, heard(ALICE)) for _ in range(3)]
    meeting.data["speakers"][first[0]["speaker"]]["name"] = "Alice"
    echo = [meeting.say(0, heard(ALICE), source="microphone") for _ in range(2)]
    other = [meeting.say(1, heard(BOB), source="microphone") for _ in range(2)]
    assert {p["speaker"] for p in first} == {p["speaker"] for p in echo}
    assert sorted(s["name"] for s in meeting.data["speakers"].values()) == ["Alice", "Intervenant 2"]
    assert meeting.data["channels"]["microphone"]["0"]["speakers"] == [first[0]["speaker"]] != [other[0]["speaker"]]


def test_two_channels_of_a_track_and_two_given_names_are_never_joined():
    meeting = Meeting()
    twins = [meeting.say(channel, heard(ALICE)) for channel in (0, 1, 0, 1, 0, 1)]
    assert len({p["speaker"] for p in twins}) == 2
    meeting = Meeting()
    alice = [meeting.say(0, heard(ALICE)) for _ in range(2)][0]["speaker"]
    meeting.data["speakers"][alice]["name"] = "Alice"
    anne = meeting.say(0, heard(ALICE), source="microphone")["speaker"]
    meeting.data["speakers"][anne]["name"] = "Anne"
    assert meeting.say(0, heard(ALICE), source="microphone")["speaker"] == anne


def test_voices_are_found_again_when_channels_start_over():
    meeting = Meeting()
    for _ in range(3):
        meeting.say(0, heard(ALICE)), meeting.say(1, heard(BOB))
    before = set(meeting.data["speakers"])
    meeting.data["channels"] = {}  # the diarizer's memory was lost: numbers mean nothing any more
    for _ in range(3):
        meeting.say(0, heard(BOB)), meeting.say(1, heard(ALICE)), meeting.say(2, heard(CAROL))
    assert before < set(meeting.data["speakers"]) and len(meeting.data["speakers"]) == 3


def test_a_remembered_voice_is_named_once_its_print_is_sure():
    profiles = {"p": {"name": "Alice", "model": EMBEDDING_MODEL, "embeddings": [ALICE.tolist()]}}
    meeting = Meeting()
    speaker = meeting.data["speakers"][meeting.say(0, heard(ALICE, .75))["speaker"]]
    recognize(speaker, profiles)
    assert speaker["name"] == "Intervenant 1"  # one poor extract is not enough
    for _ in range(4):
        meeting.say(0, heard(ALICE, .75))
    recognize(speaker, profiles)
    assert (speaker["name"], speaker["profile_id"]) == ("Alice", "p")
    speaker["name"] = "Alice Martin"
    recognize(speaker, profiles)
    assert speaker["name"] == "Alice Martin"  # the user's name stays


def test_channels_follow_a_speaker_the_user_merged():
    data = {"channels": {"system": {"0": {"speakers": ["b", "a"], "odd": [{"speaker": "a"}]}}}}
    redirect_channels(data, "a", "b")
    assert data["channels"]["system"]["0"] == {"speakers": ["b"], "odd": [{"speaker": "b"}]}
    redirect_channels({}, "a", "b")  # a meeting made before channels were kept


def test_turns_keep_both_voices_and_the_part_spoken_alone():
    activity = np.zeros((1000, 8), np.float32)
    activity[100:600, 0] = .9  # a pause under .3 s does not end a turn
    activity[300:320, 0] = 0
    activity[500:800, 2] = .9
    activity[900:910, 1] = .9  # a click
    first, second = channel_turns(activity)
    assert (first["channel"], first["start"], first["end"], first["solo"]) == (0, 1, 6, (1, 5))
    assert (second["channel"], second["start"], second["end"], second["solo"]) == (2, 5, 8, (6, 8))
    assert not first["overlap"] and not second["overlap"]


def test_doubtful_speech_is_transcribed_when_nobody_else_is_heard():
    activity = np.zeros((1000, 8), np.float32)
    activity[100:300, 3] = .4
    activity[600:800, 0], activity[600:800, 3] = .9, .4
    activity[190:200, 3] = 0  # a breath in the murmur
    assert [(t["channel"], t["start"], t["end"], t["sure"]) for t in channel_turns(activity)] == [(3, 1, 3, False), (0, 6, 8, True)]
    activity[800:1000, 0] = .4
    trailing = channel_turns(activity)[1]
    assert (trailing["end"], trailing["solo"]) == (10, (6, 8))  # the voice print is taken from the sure part


def test_the_diarizer_memory_survives_a_restart(tmp_path):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers.models.nemotron3_diarization")
    from types import SimpleNamespace
    from transformers import Nemotron3DiarizationConfig
    from transformers.models.nemotron3_diarization.modeling_nemotron3_diarization import Nemotron3DiarizationSpeakerCache
    from wisper.meetings.worker.diarizer.recall import recall
    from wisper.meetings.worker.diarizer.remember import remember
    config = Nemotron3DiarizationConfig()
    cache = Nemotron3DiarizationSpeakerCache(config.streaming_config)
    cache.update(torch.rand(1, 400, 16), torch.rand(1, 3200, 8), torch.zeros(16), 400)
    path = tmp_path / "voices.pt"
    fresh = lambda: SimpleNamespace(_memory={}, _model=SimpleNamespace(config=config))
    assert not recall(fresh(), path)
    remember(SimpleNamespace(_memory={"system": cache}), path)
    back = fresh()
    assert recall(back, path) and [p.name for p in tmp_path.iterdir()] == ["voices.pt"]
    following = torch.rand(1, 100, 16)
    assert torch.equal(back._memory["system"].get_embeds(following), cache.get_embeds(following))
    path.write_bytes(b"not a memory")
    assert not recall(back, path) and back._memory == {}

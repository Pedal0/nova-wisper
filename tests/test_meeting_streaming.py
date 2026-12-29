"""Concurrent capture/ASR checkpoints and reusable, consented summary batches."""
import json
import re
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from wisper.config.config import Config
from wisper.meetings.capture.meeting_recorder.meeting_recorder import MeetingRecorder
from wisper.meetings.capture.track_writer.track_writer import TrackWriter
from wisper.meetings.store.create_meeting import create_meeting
from wisper.meetings.store.read_json import read_json
from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.store.recover_meeting import recover_meeting
from wisper.shared.files.write_json import write_json
from wisper.meetings.summary.minutes.follow_minutes import follow_minutes
from wisper.meetings.summary.minutes.generate_minutes import generate_minutes
from wisper.meetings.worker.passages.next_window import next_window
from wisper.meetings.worker.run_meeting import run_meeting
from wisper.meetings.worker.text.commit_point import commit_point
from wisper.meetings.worker.voices.diarize_chunk import diarize_chunk
from wisper.meetings.worker.voices.turn_for import turn_for


def test_live_batches_are_committed_once_and_tail_drains_after_stop(tmp_path, monkeypatch):
    folder = create_meeting(tmp_path)
    track = {"source": "microphone", "rate": 16000, "channels": 1, "chunks": []}
    capture = {"version": 1, "state": "recording", "duration": 0, "tracks": [track], "warnings": []}
    save_capture = lambda: write_json(folder / "capture.json", capture)
    writer = TrackWriter(folder, track, save_capture, seconds=1)
    save_capture()
    cancel = threading.Event()
    checkpoints = [threading.Event() for _ in range(3)]
    loads, decodes, unloads = [], [], []
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path / "user"))
    def checkpoint(path, data):
        write_json(path, data)
        count = len(data.get("diarized_chunks", []))
        if count:
            checkpoints[count - 1].set()
    monkeypatch.setattr("wisper.meetings.worker.run_meeting.write_json", checkpoint)
    def engine(config, root):
        assert config.language == "auto" and config.cohere_model == "2.0"
        loads.append(True)
        def decode(audio):
            decodes.append(audio.size)
            return f"Passage numéro {len(decodes)}"
        return SimpleNamespace(transcribe=decode, unload=lambda: unloads.append(True))
    monkeypatch.setattr("wisper.engines.create_transcriber.create_transcriber", engine)
    worker = threading.Thread(target=run_meeting, args=(folder, tmp_path, Config(), cancel, True))
    worker.start()
    try:
        capture["duration"] = 1.5
        writer.append(np.full(24000, 1000, dtype="<i2").tobytes(), 0)
        save_capture()
        assert checkpoints[0].wait(10)
        first = read_meeting(folder / "meeting.json")
        assert first["state"] == "recording" and worker.is_alive()
        assert first["diarized_chunks"] == [track["chunks"][0]["file"]]  # The half-written second WAV is not diarized.
        capture["duration"] = 2.5
        writer.append(np.full(16000, 1000, dtype="<i2").tobytes(), 1.5)
        save_capture()
        assert checkpoints[1].wait(10)
        # Without word times a passage still being spoken is kept whole, not cut at the file boundary.
        assert read_meeting(folder / "meeting.json")["segments"] == []
        writer.close()
        capture["state"] = "recorded"
        save_capture()
        worker.join(10)
        result = read_meeting(folder / "meeting.json")
        assert not worker.is_alive() and result["state"] == "ready"
        assert [(s["text"], s["start"], s["end"]) for s in result["segments"]] == [("Passage numéro 1", 0, 2.5)]
        assert len(loads) == len(unloads) == 1 and len(decodes) == 1
        assert result["processed_until"] == 2.5
        run_meeting(folder, tmp_path, Config(), threading.Event())
        assert len(loads) == 1 and len(decodes) == 1
    finally:
        cancel.set()
        worker.join(10)
        writer.close()


def test_diarization_reads_each_file_once_and_a_little_of_the_next(tmp_path, monkeypatch):
    requested, received = [], []
    def window(folder, track, start, end):
        requested.append((start, end))
        return np.ones(round((end - start) * 16000), dtype=np.float32)
    monkeypatch.setattr("wisper.meetings.worker.voices.diarize_chunk.audio_window", window)
    def activity(source, audio):
        received.append((source, audio.size))
        heard = np.zeros((audio.size // 160 - 40, 8), dtype=np.float32)
        heard[-100:, 0] = heard[200:300, 5] = 1
        return heard
    data = {"segments": [], "speakers": {}, "warnings": []}
    extractor = SimpleNamespace(create_stream=lambda: pytest.fail("1 s is too short for a print"))
    diarize = lambda chunk: diarize_chunk(tmp_path, data, chunk, {"source": "system"}, SimpleNamespace(activity=activity), extractor, {})
    diarize({"start": 560, "duration": 10, "file": "system-00056.wav"})
    diarize({"start": 570, "duration": 9, "file": "system-00057.wav"})
    assert requested == [(560, 570.4), (570, 579.4)] and received == [("system", 166400), ("system", 150400)]
    assert [(t["start"], t["end"]) for t in data["turns"]] == [(562, 563), (569, 570), (572, 573), (578, 579)]  # turns stay inside the file
    five, zero = data["turns"][0]["speaker"], data["turns"][1]["speaker"]
    assert [t["speaker"] for t in data["turns"]] == [five, zero, five, zero] and five != zero  # one channel, one speaker
    assert not data["warnings"] and data["diarized_chunks"] == ["system-00056.wav", "system-00057.wav"]


def test_a_murmur_is_transcribed_but_adds_nobody(tmp_path, monkeypatch):
    monkeypatch.setattr("wisper.meetings.worker.voices.diarize_chunk.audio_window",
                        lambda folder, track, start, end: np.ones(round((end - start) * 16000), dtype=np.float32))
    heard = np.zeros((1000, 8), dtype=np.float32)
    heard[300:500, 2] = .4
    data = {"segments": [], "speakers": {}, "warnings": []}
    diarize_chunk(tmp_path, data, {"start": 0, "duration": 10, "file": "a.wav"}, {"source": "system"},
                  SimpleNamespace(activity=lambda source, audio: heard), None, {})
    assert [(t["start"], t["end"], t["speaker"]) for t in data["turns"]] == [(3, 5, "unknown")] and not data["speakers"]


def test_capture_checkpoint_never_overwrites_transcription_and_recovery_keeps_both(tmp_path):
    folder = create_meeting(tmp_path)
    recorder = MeetingRecorder(folder)
    recorder.started = time.perf_counter()
    recorder._data = read_meeting(folder / "meeting.json")
    track = {"source": "system", "rate": 16000, "channels": 1, "chunks": []}
    recorder._data["tracks"] = [track]
    writer = TrackWriter(folder, track, recorder._save)
    writer.append(np.full(8000, 1000, dtype="<i2").tobytes(), 0)
    result = read_meeting(folder / "meeting.json")
    result.update(speakers={"a": {"name": "Alice"}}, segments=[
        {"id": "kept", "source": "system", "speaker": "a", "text": "Déjà transcrit", "start": 0, "end": .5, "done": True}])
    write_json(folder / "meeting.json", result)
    recorder._save()
    assert read_meeting(folder / "meeting.json")["segments"] == result["segments"]
    recovered = recover_meeting(folder)
    assert recovered["segments"] == result["segments"]
    assert recovered["tracks"][0]["chunks"][0]["frames"] == 8000
    assert recovered["tracks"][0]["chunks"][0]["closed"]
    assert read_meeting(folder / "meeting.json")["state"] == "interrupted"
    writer.close()


def summary_document():
    return {"version": 1, "title": "Projet", "created_at": "2026-12-09T10:00:00+01:00",
            "processed_until": 119, "speakers": {"a": {"name": "Alice"}, "b": {"name": "Bob"}},
            "segments": [{"id": "s1", "text": "Première décision", "speaker": "a", "start": 0, "end": 5, "done": True}]}


def summary_response(payload):
    value = json.loads(payload)
    if "transcript" in value:
        ids = re.findall(r"^\[([^\]]+)\]", value["transcript"], re.MULTILINE)
    else:
        ids = list(dict.fromkeys(source for part in value["partial_minutes"] for d in part["decisions"] for source in d["sources"]))
    return {"summary": "Point projet", "context": "Préparation", "decisions": [{"text": "Décision", "sources": ids}], "actions": []}


def test_minutes_reuse_closed_sections_and_merges_but_invalidate_edits_and_destination(monkeypatch):
    data, cache, requests, approvals = summary_document(), {"version": 1}, [], []
    cfg = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    def request(config, key, payload):
        requests.append(payload)
        return summary_response(payload)
    monkeypatch.setattr("wisper.meetings.summary.minutes.generate_minutes._request", request)
    def generate(partial=True, config=cfg):
        return generate_minutes(data, config, "", threading.Event(), cache=cache, partial=partial,
                                approve=lambda payload: approvals.append(payload) or True)
    assert generate() is None and not requests
    data["processed_until"] = 120
    assert generate()["decisions"][0]["sources"] == ["s1"]
    assert len(requests) == 1
    data["segments"].append({"id": "s2", "text": "Deuxième décision", "speaker": "b", "start": 125, "end": 130, "done": True})
    data["processed_until"] = 240
    generate()
    assert len(requests) == 3  # Only the new section and its merge; the known roster is stable.
    data["segments"].append({"id": "s3", "text": "Fin", "speaker": "a", "start": 245, "end": 250, "done": True})
    generate(partial=False)
    assert len(requests) == 5  # First pair's merge is reused for the final tail.
    assert requests == approvals
    generate(partial=False)
    assert len(requests) == 5
    data["segments"][0]["text"] = "Décision corrigée"
    generate(partial=False)
    assert len(requests) == 6  # Same validated summary means cached reductions remain applicable.
    data["speakers"]["a"]["name"] = "Alicia"
    generate(partial=False)
    assert len(requests) == 11  # Roster changes invalidate all requests that carried those names.
    generate(partial=False, config=Config(summary_base_url="http://localhost:9000/v1", summary_model="test"))
    assert len(requests) == 16


def test_action_owner_can_be_a_participant_speaking_in_another_section(monkeypatch):
    data = summary_document()
    data["segments"][0]["text"] = "Bob doit préparer le document."
    cfg = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    def request(config, key, payload):
        assert json.loads(payload)["participants"] == {"a": "Alice", "b": "Bob"}
        return {"summary": "Document", "context": "Projet", "decisions": [],
                "actions": [{"task": "Préparer le document", "sources": ["s1"], "owners": ["b"], "due": None}]}
    monkeypatch.setattr("wisper.meetings.summary.minutes.generate_minutes._request", request)
    assert generate_minutes(data, cfg, "", threading.Event())["actions"][0]["owners"] == ["b"]


def test_failed_summary_merge_keeps_successful_sections_and_requires_confirmation_to_retry(tmp_path, monkeypatch):
    data = summary_document()
    data["segments"].append({"id": "s2", "text": "Suite", "speaker": "b", "start": 125, "end": 130})
    cfg = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    cache, requests = {"version": 1}, []
    def request(config, key, payload):
        requests.append(payload)
        if "partial_minutes" in json.loads(payload):
            raise RuntimeError("API indisponible")
        return summary_response(payload)
    monkeypatch.setattr("wisper.meetings.summary.minutes.generate_minutes._request", request)
    with pytest.raises(RuntimeError):
        generate_minutes(data, cfg, "", threading.Event(), cache=cache,
                         checkpoint=lambda value: write_json(tmp_path / "cache.json", value))
    saved = read_json(tmp_path / "cache.json")
    assert len(saved["entries"]) == 2 and len(requests) == 3
    with pytest.raises(InterruptedError):
        generate_minutes(data, cfg, "", threading.Event(), cache=saved, approve=lambda payload: False)
    assert len(requests) == 3


def test_summary_follows_transcription_and_only_finishes_when_ready(tmp_path, monkeypatch):
    folder = create_meeting(tmp_path)
    data = read_meeting(folder / "meeting.json")
    data.update(summary_document(), state="processing", processed_until=120)
    data["segments"][0]["source"] = "microphone"
    write_json(folder / "meeting.json", data)
    cfg = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    saved, cancel = threading.Event(), threading.Event()
    requests, results = [], []
    monkeypatch.setattr("wisper.meetings.summary.minutes.generate_minutes._request", lambda cfg, key, payload: requests.append(payload) or summary_response(payload))
    def progress(value):
        if value.startswith("CR provisoire enregistré"):
            saved.set()
    thread = threading.Thread(target=lambda: results.append(follow_minutes(folder, cfg, "", cancel, progress, lambda payload: True)))
    thread.start()
    try:
        assert saved.wait(5)
        assert thread.is_alive() and not results
        assert "Brouillon provisoire" in read_json(folder / "minutes-cache.json")["draft_text"]
        data.update(state="ready", transcription_state="ready")
        write_json(folder / "meeting.json", data)
        thread.join(5)
        assert not thread.is_alive() and len(results) == len(requests) == 1
    finally:
        cancel.set()
        thread.join(5)


SPOKEN = [(" Bonjour", .1, .3), (" à", .45, .1), (" tous.", .6, .3), (" Je", .92, .06), (" dicte", .99, .3),
          (" un", 1.4, .1), (" texte.", 1.6, .3)]


class TimedEngine:
    """Hears the words fully inside its window; a window cut mid-speech ends with a guessed period."""
    def heard(self, audio):
        start = round(float(audio[0]) * 32768) / 1000  # the test audio holds its own time, in ms
        end = start + audio.size / 16000
        words = [(w, t - start, d) for w, t, d in SPOKEN if t >= start - 1e-3 and t + d <= end + 1e-3]
        if words and not words[-1][0].endswith("."):
            words[-1] = (words[-1][0] + ".",) + words[-1][1:]
        return words
    def transcribe_timed(self, audio): return self.heard(audio)
    def transcribe(self, audio): return "".join(w for w, *_ in self.heard(audio)).strip()
    def unload(self): pass


def two_second_meeting(tmp_path, monkeypatch, engine):
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path / "user"))
    monkeypatch.setattr("wisper.engines.create_transcriber.create_transcriber", lambda config, root: engine)
    folder = create_meeting(tmp_path)
    track = {"source": "system", "rate": 16000, "channels": 1, "chunks": []}
    capture = {"version": 1, "state": "recording", "duration": 0, "tracks": [track], "warnings": []}
    save_capture = lambda: write_json(folder / "capture.json", capture)
    writer = TrackWriter(folder, track, save_capture, seconds=1)
    writer.append(np.round(np.arange(32000) / 16).astype("<i2").tobytes(), 0)  # sample value = its time in ms
    writer.close()
    capture.update(state="recorded", duration=2.0)
    save_capture()
    run_meeting(folder, tmp_path, Config(), threading.Event())
    return read_meeting(folder / "meeting.json")


def test_passages_are_cut_at_sentence_ends_not_at_the_10s_file_boundary(tmp_path, monkeypatch):
    result = two_second_meeting(tmp_path, monkeypatch, TimedEngine())
    segments = sorted(result["segments"], key=lambda s: s["start"])
    assert [s["text"] for s in segments] == ["Bonjour à tous.", "Je dicte un texte."]  # not "Je." + "dicte un texte."
    assert segments[0]["end"] == pytest.approx(.9) and segments[1]["start"] == pytest.approx(.92)
    assert result["asr_until"] == {"system": 2.0} and result["processed_until"] == 2.0


def test_while_recording_the_open_sentence_waits_for_the_next_batch(tmp_path, monkeypatch):
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path / "user"))
    monkeypatch.setattr("wisper.engines.create_transcriber.create_transcriber", lambda config, root: TimedEngine())
    first = threading.Event()
    def checkpoint(path, data):
        write_json(path, data)
        if data["segments"]:
            first.set()
    monkeypatch.setattr("wisper.meetings.worker.run_meeting.write_json", checkpoint)
    folder = create_meeting(tmp_path)
    track = {"source": "system", "rate": 16000, "channels": 1, "chunks": []}
    capture = {"version": 1, "state": "recording", "duration": 1.5, "tracks": [track], "warnings": []}
    save_capture = lambda: write_json(folder / "capture.json", capture)
    writer = TrackWriter(folder, track, save_capture, seconds=1)
    timeline = np.round(np.arange(40000) / 16).astype("<i2")  # sample value = its time in ms
    writer.append(timeline[:24000].tobytes(), 0)
    save_capture()
    cancel = threading.Event()
    worker = threading.Thread(target=run_meeting, args=(folder, tmp_path, Config(), cancel, True))
    worker.start()
    try:
        assert first.wait(10)
        assert [s["text"] for s in read_meeting(folder / "meeting.json")["segments"]] == ["Bonjour à tous."]
        writer.append(timeline[24000:].tobytes(), 1.5)
        writer.close()
        capture.update(state="recorded", duration=2.5)
        save_capture()
        worker.join(10)
        result = read_meeting(folder / "meeting.json")
        assert result["state"] == "ready"
        assert [s["text"] for s in result["segments"]] == ["Bonjour à tous.", "Je dicte un texte."]
    finally:
        cancel.set()
        worker.join(10)
        writer.close()


def test_without_word_times_a_passage_is_kept_whole(tmp_path, monkeypatch):
    engine = TimedEngine()
    engine.transcribe_timed = lambda audio: None  # Cohere without torchaudio
    result = two_second_meeting(tmp_path, monkeypatch, engine)
    assert [s["text"] for s in result["segments"]] == ["Bonjour à tous. Je dicte un texte."]


def test_the_open_sentence_waits_for_the_audio_that_follows():
    words = [(" Bonjour", .1, .3), (" à", .45, .1), (" tous.", .6, .3), (" Je", .92, .06), (" dicte.", .99, .3)]
    assert commit_point(words, 1.3, closed=False) == (3, pytest.approx(.91))  # "Je dicte." is decoded again later
    assert commit_point(words, 1.3, closed=True) == (5, 1.3)
    assert commit_point(words[3:], 1.3, closed=False) == (0, None)
    steady = [(" mot", float(t) + (.5 if t >= 12 else 0), .4) for t in range(25)]
    assert commit_point(steady, 25.0, closed=False) == (12, pytest.approx(11.95))  # no sentence end: widest pause


def test_a_passage_runs_through_short_pauses_and_closes_on_a_long_one():
    turns = [{"start": 1, "end": 4}, {"start": 5, "end": 8}, {"start": 12, "end": 14}]
    assert next_window(turns, 0, 20, False) == pytest.approx((.7, 8.3, True))
    assert next_window(turns, 8.3, 20, False) == pytest.approx((11.7, 14.3, True))
    assert next_window(turns, 8.3, 15, False) == pytest.approx((11.7, 15, False))  # speech may go on past what is ready
    assert next_window(turns, 14.3, 20, False) is None
    assert next_window([{"start": 0, "end": 40}], 0, 40, True) == (0, 25, False)


def test_a_sentence_takes_the_voice_that_speaks_most_of_it():
    turns = [{"start": 0, "end": 3, "speaker": "a"}, {"start": 3, "end": 10, "speaker": "b"}]
    assert turn_for(turns, 2, 6)["speaker"] == "b"
    assert turn_for(turns, 10.5, 11)["speaker"] == "b"  # a word just after its turn
    assert turn_for(turns, 12, 13) is None
    halting = [{"start": 0, "end": 2, "speaker": "a"}, {"start": 2, "end": 5, "speaker": "b"}, {"start": 5, "end": 7, "speaker": "a"}]
    assert turn_for(halting, 0, 7)["speaker"] == "a"  # 4 s in two turns, against 3 s in one


def test_a_meeting_begun_before_resumes_after_its_last_transcribed_passage():
    from wisper.meetings.worker.passages.resume_old_meeting import resume_old_meeting
    track = {"source": "system", "chunks": [{"file": "a.wav", "start": 0, "duration": 10}, {"file": "b.wav", "start": 10, "duration": 10}]}
    data = {"tracks": [track], "diarized_chunks": ["a.wav", "b.wav"], "segments": [
        {"id": "1", "source": "system", "start": 0, "end": 8, "text": "Fait.", "done": True},
        {"id": "2", "source": "system", "start": 8, "end": 14, "text": "", "done": False},
        {"id": "3", "source": "system", "start": 14, "end": 18, "text": "Corrigé à la main.", "done": True}]}
    resume_old_meeting(data)
    assert data["asr_until"] == {"system": 8} and [s["id"] for s in data["segments"]] == ["1", "3"]
    assert data["diarized_chunks"] == []  # diarized again into speaker turns from 8 s
    done = {"tracks": [track], "segments": [dict(data["segments"][0])]}
    resume_old_meeting(done)
    assert done["asr_until"] == {"system": 8}

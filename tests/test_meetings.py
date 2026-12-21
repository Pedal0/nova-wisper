import json
import sys
import threading
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from wisper.config.config import Config
from wisper.config.load_config import load_config
from wisper.config.save_config import save_config
from wisper.shared.html_clipboard.cf_html import cf_html
from wisper.meetings.capture.meeting_recorder.meeting_recorder import MeetingRecorder
from wisper.meetings.capture.track_writer.track_writer import TrackWriter
from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.voice_profiles.voice_profiles import VoiceProfiles
from wisper.meetings.store.create_meeting import create_meeting
from wisper.meetings.store.delete_meeting import delete_meeting
from wisper.meetings.store.edit_segment import edit_segment
from wisper.meetings.voices.enrollment_vectors import enrollment_vectors
from wisper.meetings.store.local_audio import local_audio
from wisper.meetings.voices.match_voice import match_voice
from wisper.meetings.store.meetings import meetings
from wisper.meetings.store.read_json import read_json
from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.store.recover_meeting import recover_meeting
from wisper.shared.files.write_json import write_json
from wisper.meetings.summary.minutes.generate_minutes import generate_minutes
from wisper.meetings.summary.minutes.request_parts import request_parts
from wisper.meetings.summary.minutes.validate_minutes import validate_minutes
from wisper.meetings.summary.render.minutes_html import minutes_html
from wisper.meetings.summary.render.minutes_text import minutes_text
from wisper.meetings.worker.audio.audio_window import audio_window
from wisper.meetings.worker.audio.read_audio import read_audio
from wisper.meetings.worker.run_meeting import run_meeting
from wisper.meetings.worker.voices.collapse_overlaps import collapse_overlaps
from wisper.meetings.worker.voices.echo_pair import echo_pair
from wisper.meetings.worker.voices.speaker_for import speaker_for


def document():
    return {"version": 1, "title": "Projet", "created_at": "2026-12-08T10:00:00+01:00",
            "speakers": {"a": {"name": "Alice"}},
            "segments": [{"id": "s1", "text": "Alice prépare la note demain.", "speaker": "a", "start": 0, "end": 5}]}


def minutes():
    return {"summary": "Point projet", "context": "Préparation", "decisions": [],
            "actions": [{"task": "Préparer la note", "owners": ["a"], "due": "demain", "sources": ["s1"]}]}


def test_atomic_document_failure_preserves_previous_version(tmp_path):
    path = tmp_path / "meeting.json"
    write_json(path, document())
    with pytest.raises(ValueError):
        write_json(path, {"bad": float("nan")})
    assert read_json(path) == document()
    assert not list(tmp_path.glob("*.tmp"))
    with pytest.raises(ValueError):
        local_audio(tmp_path, "../private.wav")


def test_atomic_update_retries_windows_reader_lock(tmp_path, monkeypatch):
    replace = Path.replace
    calls = []
    def locked_once(source, target):
        calls.append(source)
        if len(calls) == 1:
            raise PermissionError("Temporary sharing violation")
        return replace(source, target)
    monkeypatch.setattr(Path, "replace", locked_once)
    write_json(tmp_path / "meeting.json", document())
    assert len(calls) == 2 and read_json(tmp_path / "meeting.json") == document()


@pytest.mark.parametrize("failures", [1, 20])
def test_checkpoint_read_retries_transient_lock_but_propagates_persistent_error(tmp_path, monkeypatch, failures):
    path = tmp_path / "meeting.json"
    write_json(path, document())
    read = Path.read_text
    calls = []
    def locked(source, **kwargs):
        calls.append(source)
        if len(calls) <= failures:
            raise PermissionError("checkpoint locked")
        return read(source, **kwargs)
    monkeypatch.setattr(Path, "read_text", locked)
    monkeypatch.setattr("wisper.meetings.store.read_json.time.sleep", lambda seconds: None)
    if failures == 20:
        with pytest.raises(PermissionError, match="checkpoint locked"):
            read_json(path)
    else:
        assert read_json(path) == document()
    assert len(calls) == min(failures + 1, 20)


def test_rotating_wav_headers_and_crash_recovery(tmp_path):
    folder = create_meeting(tmp_path)
    data = read_json(folder / "meeting.json")
    track = {"source": "microphone", "rate": 16000, "channels": 1, "chunks": []}
    data["tracks"] = [track]
    save = lambda: write_json(folder / "meeting.json", data)
    writer = TrackWriter(folder, track, save, seconds=1)
    pcm = np.arange(40000, dtype=np.int16).tobytes()
    writer.append(pcm, .25)
    assert len(track["chunks"]) == 3
    # Last JSON checkpoint still has zero frames; its live WAV header is authoritative.
    recovered = recover_meeting(folder)
    assert recovered["state"] == "interrupted"
    assert sum(c["frames"] for c in recovered["tracks"][0]["chunks"]) == 40000
    writer.close()
    raw = b""
    for chunk in track["chunks"]:
        with wave.open(str(folder / chunk["file"]), "rb") as wav:
            raw += wav.readframes(wav.getnframes())
    assert raw == pcm
    assert track["chunks"][1]["start"] == 1.25


def test_clock_gaps_and_context_are_preserved(tmp_path):
    track = {"source": "system", "rate": 16000, "channels": 1, "chunks": []}
    writer = TrackWriter(tmp_path, track, lambda: None, seconds=1)
    writer.append(np.full(16000, 16384, dtype=np.int16).tobytes(), 0)
    writer.append(np.full(16000, -16384, dtype=np.int16).tobytes(), 2)
    writer.close()
    samples = audio_window(tmp_path, track, .5, 2.5)
    assert np.all(samples[:8000] == .5)
    assert np.all(samples[8000:24000] == 0)
    assert np.all(samples[24000:] == -.5)


def test_native_blocks_are_stored_mono_16k_without_clicks(tmp_path):
    folder = create_meeting(tmp_path)
    data = read_json(folder / "meeting.json")
    track = {"source": "system", "chunks": []}
    data["tracks"] = [track]
    writer = TrackWriter(folder, track, lambda: write_json(folder / "meeting.json", data), seconds=1, rate=96000, channels=8)
    tone = np.rint(.8 * 32767 * np.sin(2 * np.pi * 440 * np.arange(240000) / 96000))
    native = np.zeros((tone.size, 8), dtype="<i2")
    native[:, :2] = tone[:, None]  # Stereo played through a 7.1 loopback.
    for i in range(0, tone.size, 2048):
        writer.append(native[i:i + 2048].tobytes(), i / 96000)
    # Crash: the live WAV headers hold everything but the ~1 ms the resampler still holds back.
    assert 40000 - 32 <= sum(c["frames"] for c in recover_meeting(folder)["tracks"][0]["chunks"]) < 40000
    writer.append(native[:9600].tobytes(), 4)  # A clock gap flushes that tail before it.
    writer.close()
    assert (track["rate"], track["channels"]) == (16000, 1)
    assert [c["frames"] for c in track["chunks"]] == [16000, 16000, 8000, 1600]
    assert [c["start"] for c in track["chunks"]] == pytest.approx([0, 1, 2, 4], abs=1e-9)
    audio = []
    for chunk in track["chunks"][:3]:
        with wave.open(str(folder / chunk["file"]), "rb") as wav:
            assert (wav.getframerate(), wav.getnchannels(), wav.getnframes()) == (16000, 1, chunk["frames"])
            audio.append(np.frombuffer(wav.readframes(chunk["frames"]), dtype="<i2") / 32768)
    audio = np.concatenate(audio)
    expected = .2 * np.sin(2 * np.pi * 440 * np.arange(audio.size) / 16000)  # The average of 8 channels.
    assert np.abs(audio - expected)[32:-32].max() < 1e-3  # Continuous across blocks and files.


def test_short_excerpt_reads_only_its_native_frames(tmp_path, monkeypatch):
    # Meetings recorded before mono 16 kHz capture kept the device's own format.
    with wave.open(str(tmp_path / "microphone-00000.wav"), "wb") as wav:
        wav.setparams((4, 2, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(np.full(10 * 48000 * 4, 16384, dtype="<i2").tobytes())
    track = {"source": "microphone", "rate": 48000, "channels": 4, "chunks": [
        {"file": "microphone-00000.wav", "start": 0, "frames": 480000, "duration": 10, "closed": True}]}
    counts = []
    original = wave.Wave_read.readframes
    def readframes(wav, count):
        counts.append(count)
        return original(wav, count)
    monkeypatch.setattr(wave.Wave_read, "readframes", readframes)
    samples, rate = read_audio(tmp_path / track["chunks"][0]["file"], 4, 4.5)
    assert rate == 48000 and np.all(samples == .5) and samples.size == 24000
    resampled = audio_window(tmp_path, track, 4, 4.5)
    assert resampled.size == 8000 and np.allclose(resampled[50:-50], .5, atol=.001)
    assert counts == [24000, 24000]


def test_voice_margin_model_and_manual_correction(tmp_path):
    store = VoiceProfiles(tmp_path / "voices.json")
    a = store.remember("Alice", [[1, 0]], EMBEDDING_MODEL)
    assert match_voice([1, 0], store.load(), EMBEDDING_MODEL)[0] == a
    assert match_voice([1, 0], store.load(), "different-model")[0] is None
    store.remember("Bob", [[.99, .01]], EMBEDDING_MODEL)
    assert match_voice([1, 0], store.load(), EMBEDDING_MODEL)[0] is None
    assert match_voice([0, 1], store.load(), EMBEDDING_MODEL)[0] is None
    speakers = {}
    assert speaker_for([1, 0], speakers, store.load()) == speaker_for([1, .01], speakers, store.load())
    data = document()
    data["speakers"]["b"] = {"name": "Bob"}
    data["segments"][0]["embedding"] = [1, 0]
    edit_segment(data, "s1", "Bob prépare la note.", "b")
    assert enrollment_vectors(data, "a") == []
    assert enrollment_vectors(data, "b") == [[1, 0]]
    assert data["segments"][0]["history"][0]["speaker"] == "a"
    data["segments"][0]["overlap"] = True
    assert enrollment_vectors(data, "b") == []


def test_overlap_and_echo_are_conservative():
    turns = [SimpleNamespace(start=0, end=4, speaker=0), SimpleNamespace(start=3, end=5, speaker=1)]
    merged = collapse_overlaps(turns)
    assert len(merged) == 1 and merged[0].overlap and merged[0].speaker == -1
    a, b = {"source": "microphone", "text": "Une phrase complète."}, {"source": "system", "text": "Une phrase complète."}
    rng = np.random.default_rng(1)
    audio = rng.normal(size=32000).astype(np.float32)
    assert echo_pair(a, b, audio, audio * .2)
    assert not echo_pair(a, b, audio, rng.normal(size=32000).astype(np.float32))


def test_worker_falls_back_resumes_and_keeps_edits(tmp_path, monkeypatch):
    folder = create_meeting(tmp_path)
    data = read_json(folder / "meeting.json")
    track = {"source": "microphone", "rate": 16000, "channels": 1, "chunks": []}
    writer = TrackWriter(folder, track, lambda: None)
    writer.append(np.full(48000, 1000, dtype=np.int16).tobytes(), 0)
    writer.close()
    data["tracks"] = [track]
    write_json(folder / "meeting.json", data)
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path / "user"))
    engine = SimpleNamespace(transcribe=lambda audio: "Texte reconnu", unload=lambda: None)
    monkeypatch.setattr("wisper.engines.create_transcriber.create_transcriber", lambda cfg, root: engine)
    run_meeting(folder, tmp_path, Config(), threading.Event())
    result = read_json(folder / "meeting.json")
    assert result["state"] == "ready" and result["warnings"]
    assert len(result["segments"]) == 1 and result["segments"][0]["text"] == "Texte reconnu"
    result["segments"][0]["text"] = "Correction conservée"
    write_json(folder / "meeting.json", result)
    monkeypatch.setattr("wisper.engines.create_transcriber.create_transcriber", lambda *args: pytest.fail("must not load ASR"))
    run_meeting(folder, tmp_path, Config(), threading.Event())
    result = read_json(folder / "meeting.json")
    assert len(result["segments"]) == 1 and result["segments"][0]["text"] == "Correction conservée"


def test_worker_cancellation_keeps_completed_passages(tmp_path, monkeypatch):
    folder = create_meeting(tmp_path)
    data = read_json(folder / "meeting.json")
    track = {"source": "system", "rate": 16000, "channels": 1, "chunks": []}
    writer = TrackWriter(folder, track, lambda: None, seconds=2)
    voice = np.full(32000, 1000, dtype=np.int16)
    writer.append(np.concatenate([voice, np.zeros(96000, dtype=np.int16), voice]).tobytes(), 0)  # two passages, 6 s apart
    writer.close()
    data["tracks"] = [track]
    write_json(folder / "meeting.json", data)
    cancel = threading.Event()
    calls = []
    def decode(audio):
        calls.append(audio.size)
        cancel.set()
        return "Passage terminé"
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path / "user"))
    monkeypatch.setattr("wisper.engines.create_transcriber.create_transcriber", lambda *args: SimpleNamespace(transcribe=decode, unload=lambda: None))
    run_meeting(folder, tmp_path, Config(), cancel)
    result = read_json(folder / "meeting.json")
    assert result["state"] == "cancelled"
    assert [s["text"] for s in result["segments"]] == ["Passage terminé"]
    cancel.clear()
    run_meeting(folder, tmp_path, Config(), cancel)
    assert len(calls) == 2
    assert [s["text"] for s in read_json(folder / "meeting.json")["segments"]] == ["Passage terminé"] * 2


def test_resuming_keeps_manual_text_and_echo_inclusion(tmp_path, monkeypatch):
    folder = create_meeting(tmp_path)
    data = read_json(folder / "meeting.json")
    data["state"] = "cancelled"
    data["speakers"] = {"a": {"name": "Alice"}}
    data["segments"] = [
        {"id": "mic", "source": "microphone", "speaker": "a", "start": 0, "end": 3,
         "text": "", "done": False, "include_duplicate": True},
        {"id": "sys", "source": "system", "speaker": "a", "start": 0, "end": 3,
         "text": "Correction humaine conservée", "done": True},
    ]
    edit_segment(data, "mic", "Correction humaine conservée", "a")
    write_json(folder / "meeting.json", data)
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path / "user"))
    monkeypatch.setattr("wisper.engines.create_transcriber.create_transcriber", lambda *args: pytest.fail("manual text must not be retranscribed"))
    monkeypatch.setattr("wisper.meetings.worker.run_meeting.audio_window", lambda *args: pytest.fail("manual inclusion must skip echo detection"))
    monkeypatch.setattr("wisper.meetings.worker.voices.diarize_chunk.audio_window", lambda *args: pytest.fail("manual inclusion must skip echo detection"))
    monkeypatch.setattr("wisper.meetings.worker.voices.flag_echoes.audio_window", lambda *args: pytest.fail("manual inclusion must skip echo detection"))
    run_meeting(folder, tmp_path, Config(), threading.Event())
    result = read_json(folder / "meeting.json")
    assert result["state"] == "ready"
    assert result["segments"][0]["text"] == "Correction humaine conservée"
    assert not result["segments"][0].get("duplicate_of")


def test_speaker_only_correction_updates_voice_but_leaves_asr_pending():
    data = document()
    data["speakers"]["a"].update(centroid=[1, 0], embeddings=[[1, 0]], model=EMBEDDING_MODEL)
    data["speakers"]["b"] = {"name": "Bob"}
    data["segments"][0].update(text="", done=False, embedding=[1, 0])
    edit_segment(data, "s1", "", "b")
    assert not data["segments"][0]["done"]
    assert "centroid" not in data["speakers"]["a"]
    assert speaker_for([1, 0], data["speakers"], {}) == "b"


def test_final_capture_save_can_be_retried(tmp_path, monkeypatch):
    folder = create_meeting(tmp_path)
    recorder = MeetingRecorder(folder)
    recorder._data = read_json(folder / "meeting.json")
    recorder.active = True
    attempts = []
    def save():
        attempts.append(True)
        if len(attempts) == 1:
            raise PermissionError("locked meeting.json")
        write_json(folder / "meeting.json", recorder._data)
    monkeypatch.setattr(recorder, "_save", save)
    with pytest.raises(PermissionError):
        recorder.stop()
    assert recorder.active
    duration = recorder._data["duration"]
    recorder.stop()
    assert not recorder.active and len(attempts) == 2
    data = read_json(folder / "meeting.json")
    assert data["state"] == "recorded" and data["duration"] == duration
    assert len(data["warnings"]) == 1


def test_locked_wav_keeps_meeting_visible_until_deletion_succeeds(tmp_path, monkeypatch):
    folder = create_meeting(tmp_path)
    wav = folder / "microphone-00000.wav"
    wav.write_bytes(b"audio")
    original = Path.unlink
    def locked(path, *args, **kwargs):
        if path == wav:
            raise PermissionError("WAV in use")
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, "unlink", locked)
    with pytest.raises(PermissionError):
        delete_meeting(folder)
    assert [path for path, _ in meetings(tmp_path)] == [folder]
    monkeypatch.setattr(Path, "unlink", original)
    delete_meeting(folder)
    assert not folder.exists()


def test_invalid_meeting_does_not_hide_other_history(tmp_path):
    valid = create_meeting(tmp_path)
    invalid = create_meeting(tmp_path)
    write_json(invalid / "meeting.json", {"version": 1})
    assert [path for path, _ in meetings(tmp_path)] == [valid]
    assert (invalid / "meeting.json").exists()


def test_missing_deadline_renders_as_unspecified():
    result = minutes()
    del result["actions"][0]["due"]
    validate_minutes(result, {"s1"}, {"a"})
    assert "Préparer la note | Alice | Non précisée" in minutes_text(document(), result)


def test_summary_credentials_rollback_and_endpoint_binding(tmp_path, monkeypatch):
    from wisper.shared.api_key.load_api_key import load_api_key
    from wisper.shared.api_key.save_api_key import save_api_key
    from wisper.shared.api_key.save_summary_settings import save_summary_settings
    from dataclasses import replace
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path))
    for reader in ("load_api_key", "save_api_key"):
        monkeypatch.setattr(f"wisper.shared.api_key.{reader}._crypt", lambda data, decrypt: data)
    path = tmp_path / "config.yaml"
    old = Config(summary_base_url="https://a.example/v1", summary_model="model")
    new = replace(old, summary_base_url="https://b.example/v1")
    save_summary_settings(path, old, "key-a")
    def locked(*args):
        raise PermissionError("config locked")
    with monkeypatch.context() as context:
        context.setattr("wisper.config.save_config.save_config", locked)
        with pytest.raises(PermissionError):
            save_summary_settings(path, new, "key-b")
    assert load_config(path) == old
    assert load_api_key(old.summary_base_url) == "key-a"
    # If rollback itself is interrupted, a mismatched secret must still fail closed.
    save_api_key("key-b", new.summary_base_url)
    with pytest.raises(ValueError, match="URL"):
        load_api_key(old.summary_base_url)
    save_summary_settings(path, new, "key-b")
    assert load_config(path) == new and load_api_key(new.summary_base_url) == "key-b"


def test_minutes_validation_consent_cancellation_and_partitioning(monkeypatch):
    payloads = []
    monkeypatch.setattr("wisper.meetings.summary.minutes.generate_minutes._request", lambda cfg, key, payload: payloads.append(payload) or minutes())
    cfg = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    cancel = threading.Event()
    with pytest.raises(InterruptedError):
        generate_minutes(document(), cfg, "", cancel, approve=lambda payload: False)
    assert not payloads
    assert generate_minutes(document(), cfg, "", cancel) == minutes()
    assert json.loads(payloads[0])["participants"] == {"a": "Alice"}
    invalid = minutes()
    invalid["actions"][0]["owners"] = ["invented"]
    with pytest.raises(ValueError):
        validate_minutes(invalid, {"s1"}, {"a"})
    invalid = minutes()
    invalid["actions"][0]["sources"] = ["invented"]
    with pytest.raises(ValueError):
        validate_minutes(invalid, {"s1"}, {"a"})
    parts = request_parts("[s1] " + "a" * 30000)
    assert len(parts) > 1 and max(map(len, parts)) <= 12000
    assert all(part.startswith("[s1]") for part in parts)


def test_cf_html_offsets_are_utf8_bytes_and_markup_is_escaped():
    fragment = minutes_html("Participants\nÉlodie <script> & Zoé\nActions à faire\nAction | Personnes concernées | Échéance\nPréparer | Élodie | Non précisée")
    assert "<script>" not in fragment and "&lt;script&gt;" in fragment
    assert "<table" in fragment
    payload = cf_html(fragment)
    offsets = dict(line.split(b":", 1) for line in payload.split(b"\r\n")[:5])
    start, end = int(offsets[b"StartFragment"]), int(offsets[b"EndFragment"])
    assert payload[start:end].decode("utf-8") == fragment
    assert int(offsets[b"EndHTML"]) == len(payload)


def test_settings_roundtrip_preserves_extensions_and_rejects_invalid_values(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("custom: keep\nmodel_dir: models/legacy\n", encoding="utf-8")
    config = load_config(path)
    assert config.backend == "parakeet"
    save_config(path, config)
    assert load_config(path) == config and "custom: keep" in path.read_text()
    for values in ({"summary_timeout": "bad"}, {"summary_base_url": "http://remote/v1"},
                   {"meeting_language": "tr"}, {"overlay_width": 0}):
        with pytest.raises(ValueError):
            Config(**values)


def test_capture_native_channels_silent_loopback_and_idempotent_stop(tmp_path, monkeypatch):
    mic = {"index": 0, "name": "Mic", "hostApi": 0, "maxInputChannels": 4,
           "maxOutputChannels": 0, "isLoopbackDevice": False, "defaultSampleRate": 48000}
    output = {**mic, "index": 1, "name": "Speakers", "maxInputChannels": 0, "maxOutputChannels": 2}
    loop = {**mic, "index": 2, "name": "Loopback", "maxInputChannels": 2, "isLoopbackDevice": True}
    opened = []
    class Audio:
        def get_host_api_info_by_type(self, kind):
            return {"index": 0, "defaultInputDevice": 0, "defaultOutputDevice": 1}
        def get_device_info_generator(self):
            return iter((mic, output, loop))
        def get_wasapi_loopback_analogue_by_dict(self, device):
            return loop
        def open(self, **args):
            opened.append(args)
            def start():
                if args["input_device_index"] == 0:
                    args["stream_callback"](b"\x01\x00" * 4 * 1000, 1000,
                                            {"current_time": 1, "input_buffer_adc_time": 1 - 1000 / 48000}, 0)
            return SimpleNamespace(start_stream=start, stop_stream=lambda: None, close=lambda: None, is_active=lambda: True)
        def terminate(self):
            pass
    monkeypatch.setitem(sys.modules, "pyaudiowpatch", SimpleNamespace(PyAudio=Audio, paWASAPI=1, paInt16=1,
                                                                    paComplete=1, paContinue=0, paAbort=2))
    folder = create_meeting(tmp_path)
    recorder = MeetingRecorder(folder)
    recorder.start()
    recorder.stop()
    before = (folder / "capture.json").read_bytes()
    recorder.stop()
    assert (folder / "capture.json").read_bytes() == before
    assert [args["channels"] for args in opened] == [4, 2]
    data = read_meeting(folder / "meeting.json")
    # 1000 frames at 48 kHz, stored mono 16 kHz.
    assert all((t["rate"], t["channels"]) == (16000, 1) for t in data["tracks"])
    assert data["state"] == "recorded" and data["tracks"][0]["chunks"][0]["frames"] == 333
    assert not data["tracks"][1]["chunks"] and data["warnings"]


def test_shutdown_waits_for_recording_start_and_finalizes_it():
    from wisper.meetings.manager.meeting_manager.meeting_manager import MeetingManager
    manager = MeetingManager.__new__(MeetingManager)
    manager._closing = threading.Event()
    manager.cancel = threading.Event()
    manager._jobs_lock = threading.Lock()
    manager._jobs = set()
    manager.probe = manager.recorder = manager.job_cancel = None
    manager.schedule = lambda callback: pytest.fail("UI callback after shutdown")
    manager.resources = lambda acquire: None
    started, release, stopped = threading.Event(), threading.Event(), threading.Event()
    def job():
        started.set()
        assert release.wait(5)
        manager.recorder = SimpleNamespace(stop=stopped.set)
    manager._background(job)
    assert started.wait(5)
    shutdown = threading.Thread(target=manager.close)
    shutdown.start()
    assert manager._closing.wait(5)
    release.set()
    shutdown.join(5)
    assert not shutdown.is_alive() and stopped.is_set()


def test_http_minutes_and_errors_without_forwarding_redirects(monkeypatch):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from wisper.meetings.summary.constants import FRENCH_LABELS
    from wisper.meetings.summary.request._request import _request
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    received = []
    localized = {**minutes(), "language": "fr", "labels": FRENCH_LABELS}
    class Handler(BaseHTTPRequestHandler):
        code = 200
        def do_POST(self):
            received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(self.code)
            if self.code == 302:
                self.send_header("Location", "/redirected")
            self.end_headers()
            self.wfile.write(json.dumps({"choices": [{"message": {"content": json.dumps(localized)}}]}).encode())
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    cfg = Config(summary_base_url=f"http://127.0.0.1:{server.server_port}/v1", summary_model="fixture")
    try:
        assert _request(cfg, "test-only", "reviewed text") == localized
        assert received[0]["messages"][1]["content"] == "reviewed text"
        for code in (401, 302):
            Handler.code = code
            with pytest.raises(RuntimeError, match=str(code)):
                _request(cfg, "test-only", "reviewed text")
        assert len(received) == 3
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows DPAPI")
def test_dpapi_key_roundtrip(tmp_path, monkeypatch):
    from wisper.shared.api_key.load_api_key import load_api_key
    from wisper.shared.api_key.save_api_key import save_api_key
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path))
    save_api_key("test-é-secret")
    assert b"test" not in (tmp_path / "summary-key.dpapi").read_bytes()
    assert load_api_key() == "test-é-secret"
    save_api_key("")
    assert load_api_key() == ""

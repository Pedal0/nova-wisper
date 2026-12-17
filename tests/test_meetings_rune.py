"""The Réunions window drawn by Rune: MeetingManager keeps its state machine, the widgets are stand-ins."""
import threading
import time

import pytest

from wisper.config.config import Config
from wisper.meetings.store.create_meeting import create_meeting
from wisper.meetings.store.read_json import read_json
from wisper.shared.files.write_json import write_json
from wisper.meetings.manager.meeting_manager.meeting_manager import MeetingManager


class Root:
    def after(self, ms, fn):
        pass

    def winfo_id(self):
        return 42


def manager(tmp_path, monkeypatch, published):
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path))
    return MeetingManager(lambda fn: fn(), Root(), tmp_path, Config, lambda active: None, publish=published.append)


def meeting(m, title="Point hebdo", summary=""):
    folder = create_meeting(m.directory(), title)
    data = read_json(folder / "meeting.json")
    data.update(state="ready", summary_text=summary, speakers={"S1": {"name": "Alex", "embeddings": []}},
                segments=[{"id": "s1", "start": 3, "end": 5, "source": "microphone", "speaker": "S1", "text": "Bonjour"}])
    write_json(folder / "meeting.json", data)
    return folder


def test_open_publishes_the_list(tmp_path, monkeypatch):
    published = []
    m = manager(tmp_path, monkeypatch, published)
    folder = meeting(m)
    m._open()
    state = published[-1]
    assert state["open"] is True and state["status"] == "Prêt à enregistrer"
    assert state["items"] == [{"id": folder.name, "title": "Point hebdo", "state": "Prête"}]
    assert state["recording"] is False and state["selected"] is None


def test_selecting_sends_transcript_and_summary(tmp_path, monkeypatch):
    published = []
    m = manager(tmp_path, monkeypatch, published)
    folder = meeting(m, summary="Compte rendu")
    m._open()
    m.handle({"e": "meeting.select", "id": folder.name})
    state = published[-1]
    assert state["selected"] == folder.name and state["open"] is False
    assert state["segments"] == [{"id": "s1", "when": "00:00:03 micro", "speaker": "Alex", "text": "Bonjour"}]
    assert state["summary"] == "Compte rendu"


def test_typed_summary_is_saved_without_echo(tmp_path, monkeypatch):
    published = []
    m = manager(tmp_path, monkeypatch, published)
    folder = meeting(m, summary="Compte rendu")
    m._open()
    m.handle({"e": "meeting.select", "id": folder.name})
    rev, count = published[-1]["summary_rev"], len(published)
    m.handle({"e": "meeting.summary", "id": folder.name, "text": "Compte rendu corrigé"})
    m.handle({"e": "meeting.summary", "id": "another-meeting", "text": "ignoré"})
    assert all(p.get("summary_rev", rev) == rev and "summary" not in p for p in published[count:])
    m.save_pending()  # what Quitter, record and generate call first
    assert read_json(folder / "meeting.json")["summary_text"] == "Compte rendu corrigé"


def test_unchanged_state_is_not_sent_again(tmp_path, monkeypatch):
    published = []
    m = manager(tmp_path, monkeypatch, published)
    meeting(m)
    m._open()
    count = len(published)
    m._publish()
    assert len(published) == count
    m.status.set("Finalisation des pistes…")
    m._publish()
    assert len(published) == count + 1 and published[-1]["open"] is False


def answer(m, published, reply):
    m.handle({"e": "meeting.dialog", "id": published[-1]["dialog"]["id"], "answer": reply})


def test_errors_show_as_a_dialog_until_dismissed(tmp_path, monkeypatch):
    published = []
    m = manager(tmp_path, monkeypatch, published)
    m._open()
    m._error("Disque plein")
    assert published[-1]["dialog"]["kind"] == "message" and published[-1]["dialog"]["text"] == "Disque plein"
    answer(m, published, {})
    assert published[-1]["dialog"] is None


def test_delete_needs_an_explicit_confirmation(tmp_path, monkeypatch):
    published = []
    m = manager(tmp_path, monkeypatch, published)
    folder = meeting(m)
    m._open()
    m.handle({"e": "meeting.select", "id": folder.name})
    m.handle({"e": "meeting.action", "id": "delete"})
    assert published[-1]["dialog"]["kind"] == "confirm"
    answer(m, published, {"action": "cancel"})
    assert folder.exists()
    m.handle({"e": "meeting.action", "id": "delete"})
    answer(m, published, {"ok": True})
    assert not folder.exists() and published[-1]["items"] == []


def test_recording_starts_only_with_consent(tmp_path, monkeypatch):
    published, started = [], []
    m = manager(tmp_path, monkeypatch, published)
    for reader in ("recording._preflight", "rune._preflight_rune"):
        monkeypatch.setattr("wisper.meetings.manager.meeting_manager." + reader + ".devices", lambda: ([{"name": "Micro A"}], [{"name": "Casque"}]))
    monkeypatch.setattr(m, "_background", lambda job, done=lambda value: None, failed=None, wait_on_close=True: done(job()))
    monkeypatch.setattr(m, "_start_recording", lambda *args, **kwargs: started.append((args, kwargs)))
    m._open()
    m.handle({"e": "meeting.action", "id": "record"})
    dialog = published[-1]["dialog"]
    assert dialog["kind"] == "preflight" and dialog["microphones"] == ["", "Micro A"] and dialog["outputs"] == ["", "Casque"]
    answer(m, published, {"action": "start", "title": "Point", "microphone": "Micro A", "output": "Casque", "informed": False})
    assert started == [] and "Informer les participants" in published[-1]["dialog"]["status"]
    answer(m, published, {"action": "start", "title": "Point", "microphone": "Micro A", "output": "Casque",
                          "informed": True, "live_minutes": False})
    assert started == [(("Point", "Micro A", "Casque"), {"live_minutes": False})]
    assert published[-1]["dialog"] is None


@pytest.mark.parametrize("reply, sent", [({"send": True}, True), ({"action": "cancel"}, False), (None, False)])
def test_an_api_request_leaves_only_on_an_explicit_send(tmp_path, monkeypatch, reply, sent):
    published, result = [], []
    m = manager(tmp_path, monkeypatch, published)
    m._open()
    config = Config(summary_base_url="http://localhost:11434/v1", summary_model="qwen3.5:4b")
    worker = threading.Thread(target=lambda: result.append(m._approve_minutes(config, "texte à envoyer")))
    worker.start()
    for _ in range(100):
        if published[-1]["dialog"]:
            break
        time.sleep(0.01)
    dialog = published[-1]["dialog"]
    assert dialog["kind"] == "approve" and dialog["body"] == "texte à envoyer" and "localhost:11434" in dialog["text"]
    if reply is None:
        m.handle({"e": "meeting.action", "id": "hide"})  # closing the window refuses
    else:
        answer(m, published, reply)
    worker.join(5)
    assert result == [sent]


def test_naming_a_speaker_saves_it(tmp_path, monkeypatch):
    published = []
    m = manager(tmp_path, monkeypatch, published)
    folder = meeting(m)
    m._open()
    m.handle({"e": "meeting.select", "id": folder.name})
    m.handle({"e": "meeting.segment", "id": "s1"})
    m.handle({"e": "meeting.action", "id": "name"})
    assert published[-1]["dialog"]["kind"] == "name" and published[-1]["dialog"]["name"] == "Alex"
    answer(m, published, {"name": " Alexandre "})
    assert read_json(folder / "meeting.json")["speakers"]["S1"]["name"] == "Alexandre"


def test_record_goes_through_the_consent_dialog(tmp_path, monkeypatch):
    published, calls = [], []
    m = manager(tmp_path, monkeypatch, published)
    monkeypatch.setattr(m, "_preflight", lambda: calls.append("preflight"))
    m._open()
    m.handle({"e": "meeting.action", "id": "record"})
    assert calls == ["preflight"]

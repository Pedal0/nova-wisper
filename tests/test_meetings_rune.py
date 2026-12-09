"""The Réunions window drawn by Rune: MeetingManager keeps its state machine, the widgets are stand-ins."""
from wisper.config import Config
from wisper.meeting_store import create_meeting, read_json, write_json
from wisper.meetings import MeetingManager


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


def test_record_goes_through_the_consent_dialog(tmp_path, monkeypatch):
    published, calls = [], []
    m = manager(tmp_path, monkeypatch, published)
    monkeypatch.setattr(m, "_preflight", lambda: calls.append("preflight"))
    m._open()
    m.handle({"e": "meeting.action", "id": "record"})
    assert calls == ["preflight"]

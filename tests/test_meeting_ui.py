"""Tk regressions run on a desktop, skip on headless CI."""
import threading
import queue
import tkinter as tk
from types import SimpleNamespace

import pytest

from wisper.config import Config
from wisper.meeting_store import create_meeting, read_json, write_json
from wisper.meetings import MeetingManager


@pytest.fixture
def root(tmp_path, monkeypatch):
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk display unavailable")
    root.withdraw()
    monkeypatch.setenv("NOVA_DATA_DIR", str(tmp_path))
    yield root
    root.destroy()


def test_switching_meetings_clears_summary_undo(root, tmp_path):
    manager = MeetingManager(lambda fn: root.after(0, fn), root, tmp_path, Config, lambda active: None)
    manager._open()
    folders = []
    for text in ("Réunion A confidentielle", "Réunion B publique"):
        folder = create_meeting(manager.directory())
        data = read_json(folder / "meeting.json")
        data.update(state="ready", summary_text=text)
        write_json(folder / "meeting.json", data)
        folders.append(folder)
        manager.selected, manager._mtime = folder, None
        manager._refresh_selected()
    try:
        with pytest.raises(tk.TclError):
            manager.summary.edit_undo()
        assert manager.summary.get("1.0", "end-1c") == "Réunion B publique"
        manager.summary.insert("end", " corrigée")
        manager.summary.edit_undo()
        assert manager.summary.get("1.0", "end-1c") == "Réunion B publique"
    finally:
        manager.close()


def test_meeting_list_skips_unchanged_rows_but_detects_updates_and_invalid_files(root, tmp_path, monkeypatch):
    manager = MeetingManager(lambda fn: root.after(0, fn), root, tmp_path, Config, lambda active: None)
    manager._open()
    folder = create_meeting(manager.directory())
    manager._refresh_list()
    original = manager.list.item
    writes = []
    def item(*args, **kwargs):
        if "values" in kwargs:
            writes.append(kwargs["values"])
        return original(*args, **kwargs)
    monkeypatch.setattr(manager.list, "item", item)
    try:
        manager._refresh_list()
        assert writes == []

        path = folder / "meeting.json"
        data = read_json(path)
        data.update(title="Réunion corrigée", state="ready")
        write_json(path, data)
        manager._refresh_list()
        assert writes == [("Réunion corrigée", "Prête")]

        path.write_text("document invalide", encoding="utf-8")
        manager._refresh_list()
        assert folder.name not in manager.list.get_children()
        write_json(path, data)
        manager._refresh_list()
        assert original(folder.name, "values") == ("Réunion corrigée", "Prête")
    finally:
        manager.close()


def test_level_probe_never_acquires_resources_on_tk_thread(root, tmp_path, monkeypatch):
    manager = MeetingManager(lambda fn: root.after(0, fn), root, tmp_path, Config, lambda active: None)
    jobs, calls = [], []
    monkeypatch.setattr(manager, "_background", lambda job, *args, **kwargs: jobs.append(job))
    monkeypatch.setattr(manager, "resources", calls.append)
    stopped = threading.Event()
    probe = SimpleNamespace(levels={"microphone": 0, "system": 0}, start=lambda: None, stop=stopped.set)
    monkeypatch.setattr("wisper.meetings.MeetingRecorder", lambda *args: probe)
    manager._preflight()
    def widgets(widget):
        for child in widget.winfo_children():
            yield child
            yield from widgets(child)
    button = next(w for w in widgets(manager.preflight) if w.winfo_class() == "TButton" and w.cget("text").startswith("Tester"))
    button.invoke()
    assert not calls, "acquisition can join a dictation thread waiting for Tk"
    assert len(jobs) == 2  # device enumeration and level probe
    root.tk.call(manager.preflight.protocol("WM_DELETE_WINDOW"))
    jobs[-1]()  # a closed preflight must abort before opening an audio stream
    assert calls == [True, False] and stopped.is_set() and manager.probe is None
    manager.close()


def test_stop_drains_existing_worker_and_keeps_dictation_suspended(root, tmp_path, monkeypatch):
    resources = []
    manager = MeetingManager(lambda fn: root.after(0, fn), root, tmp_path, Config, resources.append)
    manager._open()
    manager.active_folder = manager.selected = create_meeting(manager.directory())
    manager.busy = manager.transcribing = True
    recorder = SimpleNamespace(active=True, error="")
    recorder.stop = lambda: setattr(recorder, "active", False)
    manager.recorder = recorder
    monkeypatch.setattr(manager, "_background", lambda job, done, failed: done(job()))
    monkeypatch.setattr(manager, "_launch", lambda *args, **kwargs: pytest.fail("Stop must drain, not restart ASR"))
    manager._stop_recording()
    assert manager.recorder is None and manager.busy and manager.transcribing
    assert not resources
    manager.transcribing = False
    manager._finish_activity()
    assert not manager.busy and resources == [False]
    manager.close()


def test_summary_confirmation_leaves_recording_controls_accessible(root, tmp_path):
    callbacks = queue.Queue()
    manager = MeetingManager(callbacks.put, root, tmp_path, Config, lambda active: None)
    manager._open()
    manager.recorder = SimpleNamespace(active=True, stop=lambda: None)
    manager.job_cancel = threading.Event()
    accepted = []
    thread = threading.Thread(target=lambda: accepted.append(manager._approve_minutes(Config(), "Texte à relire")))
    thread.start()
    try:
        callbacks.get(timeout=5)()
        assert root.grab_current() is None
        dialog = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel) and w.title().startswith("Confirmer"))
        button = next(w for w in dialog.winfo_children() if w.winfo_class() == "TButton" and w.cget("text").startswith("Arrêter"))
        button.invoke()
        thread.join(5)
        assert accepted == [False] and manager.recording and not manager.job_cancel.is_set()
    finally:
        manager.cancel.set()
        thread.join(5)
        manager.close()


def test_minutes_can_start_during_recording_and_failure_keeps_capture_active(root, tmp_path, monkeypatch):
    config = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    manager = MeetingManager(lambda fn: root.after(0, fn), root, tmp_path, lambda: config, lambda active: None)
    manager._open()
    manager.active_folder = manager.selected = create_meeting(manager.directory())
    manager.busy = manager.transcribing = True
    manager.recorder = SimpleNamespace(active=True, stop=lambda: None)
    jobs = []
    monkeypatch.setattr("wisper.secrets.load_api_key", lambda url: "")
    monkeypatch.setattr(manager, "_background", lambda job, done, failed, **kwargs: jobs.append((job, done, failed)))
    manager._generate()
    assert len(jobs) == 1 and manager.summary_folder == manager.active_folder
    jobs[0][2](InterruptedError("CR suspendu"))
    assert manager.summary_folder is None and manager.recording and manager.transcribing and manager.busy
    manager.close()


def test_import_transcript_runs_in_background_and_opens_minutes_without_asr(root, tmp_path, monkeypatch):
    manager = MeetingManager(lambda fn: fn(), root, tmp_path, Config, lambda active: None)
    manager._open()
    source = tmp_path / "teams.txt"
    source.write_text("Alice: Préparer le document.", encoding="utf-8")
    jobs, errors = [], []
    monkeypatch.setattr("wisper.meetings.filedialog.askopenfilename", lambda **kwargs: str(source))
    monkeypatch.setattr(manager, "_background", lambda job, done, failed: jobs.append((job, done, failed)))
    monkeypatch.setattr(manager, "_launch", lambda *args, **kwargs: pytest.fail("Text must skip ASR"))
    monkeypatch.setattr(manager, "_error", errors.append)
    manager.import_button.invoke()
    assert manager.busy and manager.importing and manager.import_button.instate(["disabled"])
    assert len(jobs) == 1 and not manager.selected
    job, done, _ = jobs[0]
    done(job())
    assert not manager.busy and not manager.importing and manager.import_button.instate(["!disabled"])
    assert manager.book.index(manager.book.select()) == 1
    assert "Alice" in manager.segments.item(manager.segments.get_children()[0], "values")
    manager._resume()
    manager.segments.selection_set(manager.segments.get_children()[0])
    manager._listen()
    assert errors and "sans audio" in str(errors[-1])
    manager.close()


def test_import_cancel_releases_ui_and_media_import_launches_existing_worker(root, tmp_path, monkeypatch):
    manager = MeetingManager(lambda fn: fn(), root, tmp_path, Config, lambda active: None)
    manager._open()
    source = tmp_path / "teams.txt"
    source.write_text("Texte", encoding="utf-8")
    jobs, launches = [], []
    monkeypatch.setattr("wisper.meetings.filedialog.askopenfilename", lambda **kwargs: str(source))
    monkeypatch.setattr(manager, "_background", lambda job, done, failed: jobs.append((job, done, failed)))
    monkeypatch.setattr(manager, "_launch", launches.append)
    manager._import()
    manager._cancel()
    job, _, failed = jobs.pop()
    with pytest.raises(InterruptedError) as error:
        job()
    failed(error.value)
    assert not manager.busy and not manager.importing and not launches
    manager._import()
    folder = create_meeting(manager.directory())
    data = read_json(folder / "meeting.json")
    data["state"] = "recorded"
    write_json(folder / "meeting.json", data)
    jobs[-1][1](folder)
    assert launches == [folder]
    manager.close()


def test_translation_saves_separately_and_failure_keeps_previous_version(root, tmp_path, monkeypatch):
    cfg = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    manager = MeetingManager(lambda fn: fn(), root, tmp_path, lambda: cfg, lambda active: None)
    manager._open()
    folder = manager.selected = create_meeting(manager.directory())
    data = read_json(folder / "meeting.json")
    data.update(state="ready", summary_text="Original corrigé par le user")
    write_json(folder / "meeting.json", data)
    jobs, shown = [], []
    monkeypatch.setattr("wisper.secrets.load_api_key", lambda url: "")
    monkeypatch.setattr(manager, "_background", lambda job, done, failed, **kwargs: jobs.append((job, done, failed)))
    monkeypatch.setattr(manager, "_show_translation", lambda result, **kwargs: shown.append(result))
    manager._start_translation(folder, "English")
    assert manager.busy and manager.summary_folder == folder
    translated = {"text": "Translated document", "source_text": data["summary_text"], "target": "English", "language": "en"}
    jobs[-1][1](translated)
    stored = read_json(folder / "meeting.json")
    assert stored["summary_text"] == data["summary_text"] and stored["translation"] == translated
    assert shown == [translated] and not manager.busy
    manager._start_translation(folder, "Français")
    jobs[-1][2](InterruptedError("Annulation"))
    assert read_json(folder / "meeting.json")["translation"] == translated
    assert not manager.busy and manager.summary_folder is None
    manager.close()


def test_settings_has_no_language_choice_for_automatic_speech_or_minutes(root, tmp_path, monkeypatch):
    from wisper.settings import SettingsWindow
    monkeypatch.setattr("wisper.settings.load_api_key", lambda url: "")
    manager = SettingsWindow(lambda fn: fn(), tmp_path / "config.yaml", Config, lambda cfg: None, tmp_path, lambda: None, lambda: None)
    manager._open()
    assert "language" not in manager.variables and "meeting_language" not in manager.variables
    book = next(w for w in manager.win.winfo_children() if w.winfo_class() == "TNotebook")
    assert "Voix" not in [book.tab(tab, "text") for tab in book.tabs()]
    manager.win.destroy()


def test_translation_uses_edits_reopens_and_exports_localized_html(root, tmp_path, monkeypatch):
    import json
    from wisper.meeting_summary import FRENCH_LABELS
    cfg = Config(summary_base_url="http://localhost:8000/v1", summary_model="test")
    manager = MeetingManager(lambda fn: fn(), root, tmp_path, lambda: cfg, lambda active: None)
    folder = create_meeting(manager.directory())
    data = read_json(folder / "meeting.json")
    data.update(state="ready", summary_text="Contexte\nTexte initial")
    write_json(folder / "meeting.json", data)
    manager._open()
    manager.selected = folder
    manager._refresh_selected()
    manager.summary.insert("end", " corrigé")
    manager._summary_modified()
    jobs, approvals, copied = [], [], []
    labels = {**FRENCH_LABELS, "context": "Context", "actions": "Action items"}
    monkeypatch.setattr("wisper.secrets.load_api_key", lambda url: "")
    monkeypatch.setattr(manager, "_background", lambda job, done, failed, **kwargs: jobs.append((job, done)))
    monkeypatch.setattr(manager, "_approve_minutes", lambda config, payload, **kwargs: approvals.append((payload, kwargs)) or True)
    monkeypatch.setattr("wisper.meeting_summary._request_json", lambda *args: {
        "text": "Context\nEdited text\nAction items\nTask | Owners | Due date\nPrepare report | Alice | Friday",
        "language": "en", "labels": labels})
    manager._start_translation(folder, "English")
    job, done = jobs.pop()
    result = job()
    done(result)
    assert json.loads(approvals[0][0])["text"] == "Contexte\nTexte initial corrigé"
    assert approvals[0][1] == {"translation": True}
    assert read_json(folder / "meeting.json")["summary_text"] == result["source_text"]
    viewer = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel) and w.title().startswith("Traduction —"))
    viewer.destroy()
    manager.summary.insert("end", " encore")
    manager._summary_modified()
    manager._translate()
    chooser = root.grab_current()
    form = chooser.winfo_children()[0]
    reopen = next(w for w in form.winfo_children() if w.winfo_class() == "TButton" and w.cget("text").startswith("Ouvrir"))
    reopen.invoke()
    assert root.grab_current() is None
    assert not jobs and len(approvals) == 1
    viewer = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel) and w.title().startswith("Traduction —"))
    text = next(w for w in viewer.winfo_children() if isinstance(w, tk.Text))
    assert str(text.cget("state")) == "disabled" and text.get("1.0", "end-1c") == result["text"]
    assert any("antérieure" in w.cget("text") for w in viewer.winfo_children() if w.winfo_class() == "TLabel")
    monkeypatch.setattr("wisper.html_clipboard.copy_html", lambda html, text, hwnd: copied.append((html, text)))
    output = tmp_path / "translation.html"
    monkeypatch.setattr("wisper.meetings.filedialog.asksaveasfilename", lambda **kwargs: str(output))
    buttons = next(w for w in viewer.winfo_children() if w.winfo_class() == "TFrame")
    for button in buttons.winfo_children():
        button.invoke()
    assert "Context</h2>" in copied[0][0] and "<table" in copied[0][0]
    assert copied[0][1] == result["text"] and copied[0][0] in output.read_text(encoding="utf-8")
    viewer.destroy()
    manager.close()

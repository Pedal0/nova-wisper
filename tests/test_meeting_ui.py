"""Tk regressions run on a desktop, skip on headless CI."""
import threading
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

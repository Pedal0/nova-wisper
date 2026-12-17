"""Desktop audit regressions without opening windows or native hooks."""
import ctypes
import importlib.util
import json
import logging
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest


def test_frozen_sherpa_preloads_its_bundled_runtime(tmp_path, monkeypatch):
    from wisper.engines.parakeet.load_sherpa import load_sherpa
    internal = tmp_path / "_internal"
    dll = internal / "sherpa_onnx/lib/onnxruntime.dll"
    dll.parent.mkdir(parents=True)
    dll.write_bytes(b"stub")
    origin = dll.parent.parent / "__init__.py"
    sherpa = SimpleNamespace()
    calls = []
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "_MEIPASS", str(internal), raising=False)
    monkeypatch.setattr(importlib.util, "find_spec", lambda _: SimpleNamespace(origin=str(origin)))
    monkeypatch.setattr(ctypes, "CDLL", calls.append)
    monkeypatch.setitem(sys.modules, "sherpa_onnx", sherpa)
    assert load_sherpa() is sherpa
    assert calls == [str(dll)]


@pytest.mark.parametrize("name, event_name", [("right control", "right ctrl"), ("right_ctrl", "right ctrl"),
                                              ("ctrl droite", "right ctrl"), ("A", "a")])
def test_hotkey_alias_handles_press_and_release(name, event_name, monkeypatch):
    keyboard = pytest.importorskip("keyboard")
    from wisper.dictation.hotkey.hotkey_listener import HotkeyListener
    events = []
    listener = HotkeyListener(name, lambda: events.append("press"), lambda: events.append("release"))
    monkeypatch.setattr(listener, "_dispatch", lambda fn: fn())
    for kind in (keyboard.KEY_DOWN, keyboard.KEY_DOWN, keyboard.KEY_UP):
        assert listener._handle_blocking(SimpleNamespace(name=event_name, event_type=kind)) is False
    assert listener._handle_blocking(SimpleNamespace(name="left ctrl", event_type=keyboard.KEY_DOWN)) is True
    assert events == ["press", "release"]


def test_read_only_installation_logs_in_local_data(tmp_path, monkeypatch):
    from wisper.shared import setup_logging as logging_setup
    target = tmp_path / "local"
    monkeypatch.setenv("NOVA_DATA_DIR", str(target))
    handler_type = logging_setup.RotatingFileHandler
    def open_log(path, **kwargs):
        if Path(path).parent != target:
            raise PermissionError("read-only installation")
        return handler_type(path, **kwargs)
    captured = {}
    monkeypatch.setattr(logging_setup, "RotatingFileHandler", open_log)
    monkeypatch.setattr(logging, "basicConfig", lambda **kwargs: captured.update(kwargs))
    logging_setup.setup_logging(path=tmp_path / "installed/nova.log")
    try:
        assert (target / "nova.log").exists()
    finally:
        for handler in captured["handlers"]:
            handler.close()


def test_failed_note_save_keeps_old_file_and_unsaved_text(tmp_path, monkeypatch, caplog):
    import tkinter.messagebox
    from wisper.notes.note_manager.note_manager import NoteManager
    path = tmp_path / "notes.json"
    path.write_text("[]", encoding="utf-8")
    errors = []
    manager = NoteManager(lambda fn: fn(), path)
    monkeypatch.setattr(manager, "_open_or_refresh", lambda: None)
    monkeypatch.setattr(tkinter.messagebox, "showerror", lambda *args, **kwargs: errors.append(args))
    def disk_full(*args):
        raise OSError("disk full")
    monkeypatch.setattr(Path, "replace", disk_full)
    with caplog.at_level(logging.INFO):
        manager.on_note("Texte à conserver")
    assert json.loads(path.read_text()) == []
    assert manager._notes[0]["text"] == "Texte à conserver"
    assert errors and "Note saved" not in caplog.text
    assert not list(tmp_path.glob("*.tmp"))


def test_failed_launcher_removal_keeps_registration(tmp_path, monkeypatch):
    import tkinter.messagebox
    from wisper.launcher.app_launcher.app_launcher import AppLauncher
    path = tmp_path / "launcher.json"
    data = {"apps": [{"name": "Editor", "path": "editor.exe"}], "llm": {}}
    path.write_text(json.dumps(data), encoding="utf-8")
    errors = []
    manager = AppLauncher(lambda fn: fn(), None, path)
    monkeypatch.setattr(tkinter.messagebox, "showerror", lambda *args, **kwargs: errors.append(args))
    def disk_full(*args):
        raise OSError("disk full")
    monkeypatch.setattr(Path, "replace", disk_full)
    manager._remove_app("Editor")
    assert manager._data == data == json.loads(path.read_text())
    assert errors and not list(tmp_path.glob("*.tmp"))

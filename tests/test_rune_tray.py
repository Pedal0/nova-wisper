import threading

import pytest

pytest.importorskip("winreg")  # startup entry lives in the Windows registry
from wisper.ui.rune.rune_tray import handle, push
from wisper.ui.rune.rune_tray.rune_tray import RuneTray


def patch_startup(monkeypatch, name, value):
    """Patches `name` in every module that reads it."""
    readers = [module for module in (push, handle) if hasattr(module, name)]
    assert readers
    for module in readers:
        monkeypatch.setattr(module, name, value)


class RecordingUI:
    def __init__(self):
        self.sent = []

    def send(self, t, **fields):
        self.sent.append((t, fields))

    def last(self, t):
        return next(fields for kind, fields in reversed(self.sent) if kind == t)


def make_tray(ui, **overrides):
    calls = {"toggle": [], "quit": 0, "model": [], "pause": [], "notes": 0, "apps": 0}
    kwargs = dict(
        on_toggle=calls["toggle"].append,
        on_quit=lambda: calls.__setitem__("quit", calls["quit"] + 1),
        on_notes=lambda: calls.__setitem__("notes", calls["notes"] + 1),
        on_launcher=lambda: calls.__setitem__("apps", calls["apps"] + 1),
        startup_cmd='"C:/Nova/Nova.exe"',
        on_pause_toggle=calls["pause"].append,
        models=[("parakeet", "Parakeet (rapide, léger)"), ("nano", "Cohere Transcribe nano"), ("2.0", "Cohere Transcribe 2.0")],
        current_model=lambda: "nano",
        model_available=lambda key: key != "2.0",
        on_model=calls["model"].append,
    )
    kwargs.update(overrides)
    return RuneTray(ui=ui, **kwargs), calls


def wait_idle(tray):
    assert tray.idle.wait(5)


def test_push_sends_tray_state(monkeypatch):
    patch_startup(monkeypatch, "startup_enabled", lambda: True)
    ui = RecordingUI()
    tray, _ = make_tray(ui)
    tray.run_detached()
    assert ui.last("tray") == {
        "listening": True, "paused": False, "busy": None, "model": "nano",
        "models": [
            {"key": "parakeet", "label": "Parakeet (rapide, léger)", "available": True},
            {"key": "nano", "label": "Cohere Transcribe nano", "available": True},
            {"key": "2.0", "label": "Cohere Transcribe 2.0", "available": False},
        ],
        "startup": True,
        "recording": False,
        "meeting_busy": False,
    }


def test_model_click_calls_on_model(monkeypatch):
    patch_startup(monkeypatch, "startup_enabled", lambda: False)
    ui = RecordingUI()
    tray, calls = make_tray(ui)
    tray.handle("model:parakeet")
    wait_idle(tray)
    assert calls["model"] == ["parakeet"]
    assert ui.last("tray")["busy"] is None


def test_pause_ignored_while_busy(monkeypatch):
    patch_startup(monkeypatch, "startup_enabled", lambda: False)
    release = threading.Event()
    started = []
    ui = RecordingUI()
    tray, _ = make_tray(ui, on_pause_toggle=lambda paused: (started.append(paused), release.wait(5)))
    tray.handle("pause")
    tray.handle("pause")
    tray.handle("model:parakeet")
    assert ui.last("tray")["busy"] == "pausing"
    release.set()
    wait_idle(tray)
    assert started == [True]
    assert ui.last("tray")["paused"] is True


def test_startup_click_toggles_registry(monkeypatch):
    state = {"on": False}
    patch_startup(monkeypatch, "startup_enabled", lambda: state["on"])
    patch_startup(monkeypatch, "set_startup", lambda cmd: state.__setitem__("on", cmd is not None))
    ui = RecordingUI()
    tray, _ = make_tray(ui)
    tray.handle("startup")
    assert state["on"] is True and ui.last("tray")["startup"] is True
    tray.handle("startup")
    assert state["on"] is False


def test_meeting_items_reach_the_state_and_their_callbacks(monkeypatch):
    patch_startup(monkeypatch, "startup_enabled", lambda: False)
    calls = []
    ui = RecordingUI()
    tray, _ = make_tray(ui, on_settings=lambda: calls.append("settings"), on_meetings=lambda: calls.append("meetings"),
                        on_record=lambda: calls.append("record"), is_recording=lambda: True, is_meeting_busy=lambda: True)
    tray.refresh()
    state = ui.last("tray")
    assert (state["recording"], state["meeting_busy"]) == (True, True)
    for item in ("settings", "record", "meetings"):
        tray.handle(item)
    assert calls == ["settings", "record", "meetings"]


def test_quit_calls_on_quit(monkeypatch):
    patch_startup(monkeypatch, "startup_enabled", lambda: False)
    ui = RecordingUI()
    tray, calls = make_tray(ui)
    tray.handle("listening")
    tray.handle("quit")
    assert calls["toggle"] == [False] and calls["quit"] == 1

"""Integration of the tray model switch with meeting/pause resource ownership."""
import threading
from types import SimpleNamespace

import pytest

pytest.importorskip("winreg")
from wisper import app
from wisper.startup import main as startup_main
from wisper.startup.nova_app.build import _build_ui, _build_features
from wisper.ui.tk.tray_app import tray_app
from wisper.meetings.manager.meeting_manager import meeting_manager as meetings
from wisper.settings.settings_window import settings_window
from wisper.shared import acquire_instance as instance
from wisper.config.config import Config
from wisper.config.load_config import load_config
from wisper.config.save_config import save_config


@pytest.mark.parametrize("mode", ["listening", "paused", "disabled", "meeting"])
def test_model_switch_preserves_suspension_and_updates_settings(tmp_path, monkeypatch, mode):
    config = Config(summary_base_url="https://example.com/v1", summary_model="minutes")
    save_config(tmp_path / "config.yaml", config)
    monkeypatch.setattr(startup_main, "_root", lambda: tmp_path)
    monkeypatch.setattr(startup_main.sys, "argv", ["nova"])
    monkeypatch.setattr(startup_main, "setup_logging", lambda **kwargs: None)
    monkeypatch.setattr(instance, "acquire_instance", lambda: SimpleNamespace(close=lambda: None))
    callbacks = {}
    closed = threading.Event()
    started = threading.Event()

    class Engine:
        def __init__(self, config, root):
            self.config, self.backend = config, config.backend
            self.loaded, self.loads = False, 0
            self.enabled, self.preloads = True, 0
            callbacks["engine"] = self
        def resume(self):
            self.enabled = True
        def preload(self):
            if self.enabled:
                self.preloads += 1
            started.set()
        def load(self):
            self.resume()
            self.loaded = True
            self.loads += 1
        def unload(self):
            self.loaded = False
            self.enabled = False

    class Overlay:
        _root = None
        def __init__(self, **kwargs):
            pass
        def schedule(self, fn):
            fn()
        def create_window(self):
            pass
        def flash(self, *args, **kwargs):
            pass
        def close(self):
            closed.set()
        def start(self):
            try:
                assert started.wait(5)
                engine = callbacks["engine"]
                assert engine.preloads == 1
                if mode == "paused":
                    callbacks["on_pause_toggle"](True)
                elif mode == "disabled":
                    callbacks["on_toggle"](False)
                elif mode == "meeting":
                    callbacks["resources"](True)
                callbacks["on_model"]("nano")
                assert callbacks["engine"].loads == (1 if mode == "listening" else 0)
                assert callbacks["current_model"]() == "nano"
                current = callbacks["get_config"]()
                assert current.backend == "cohere" and current.cohere_model == "nano"
                assert load_config(tmp_path / "config.yaml") == current
                assert current.summary_base_url == config.summary_base_url
                callbacks["resources"](True)
                callbacks["resources"](False)
                assert engine.preloads == (2 if mode in ("listening", "meeting") else 1)
                if mode == "paused":
                    callbacks["on_pause_toggle"](False)
                elif mode == "disabled":
                    callbacks["on_toggle"](True)
                assert engine.preloads == 2
            finally:
                preloads = callbacks["engine"].preloads
                callbacks["on_quit"]()
                assert closed.wait(5), "shutdown must not deadlock"
                assert callbacks["engine"].preloads == preloads

    def make_meetings(schedule, tk_root, root, get_config, resources, **kwargs):
        callbacks.update(get_config=get_config, resources=resources)
        return SimpleNamespace(open_window=lambda: None, toggle_recording=lambda: None,
                               recording=False, busy=False, save_pending=lambda: None,
                               close=lambda: resources(False))

    def make_tray(**kwargs):
        callbacks.update(kwargs)
        return SimpleNamespace(refresh=lambda: None, stop=lambda: None, run_detached=lambda: None)

    monkeypatch.setattr(startup_main, "ModelProcess", Engine)
    monkeypatch.setattr(_build_ui, "OverlayHUD", Overlay)
    monkeypatch.setattr(_build_ui, "AudioCapture", lambda **kwargs: None)
    monkeypatch.setattr(_build_ui, "TextInjector", lambda: None)
    monkeypatch.setattr(_build_features, "Orchestrator", lambda **kwargs: SimpleNamespace(
        cancel=lambda: None, on_press=lambda: None, on_release=lambda: None))
    def make_hotkey(*args, **kwargs):
        callbacks.update(kwargs)
        return SimpleNamespace(start=lambda: None, stop=lambda: None)
    monkeypatch.setattr(_build_features, "HotkeyListener", make_hotkey)
    monkeypatch.setattr(meetings, "MeetingManager", make_meetings)
    def make_settings(*args, **kwargs):
        callbacks["apply_config"] = args[3]
        return SimpleNamespace(open_window=lambda: None, close=lambda: None)
    monkeypatch.setattr(settings_window, "SettingsWindow", make_settings)
    monkeypatch.setattr(tray_app, "TrayApp", make_tray)
    assert app.main() == 0


def test_a_rune_build_quits_with_a_message_when_its_ui_does_not_start(tmp_path, monkeypatch):
    import ctypes
    save_config(tmp_path / "config.yaml", Config())
    monkeypatch.setattr(startup_main, "_root", lambda: tmp_path)
    monkeypatch.setattr(startup_main.sys, "argv", ["nova"])
    monkeypatch.setattr(startup_main, "setup_logging", lambda **kwargs: None)
    closed, stopped, boxes = [], [], []
    monkeypatch.setattr(instance, "acquire_instance", lambda: SimpleNamespace(close=lambda: closed.append(True)))
    monkeypatch.setattr(startup_main, "ModelProcess", lambda config, root: SimpleNamespace())
    monkeypatch.setattr(_build_ui, "AudioCapture", lambda **kwargs: None)
    monkeypatch.setattr(_build_ui, "TextInjector", lambda: None)
    monkeypatch.setattr(_build_ui, "find_ui_exe", lambda root: tmp_path / "nova-ui.exe")
    monkeypatch.setattr(_build_ui, "RuneUI", lambda *a, **k: SimpleNamespace(start=lambda: False, stop=lambda: stopped.append(True)))
    monkeypatch.setattr(_build_ui, "OverlayHUD", lambda **kwargs: pytest.fail("a Rune build has no tkinter fallback"))
    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(user32=SimpleNamespace(MessageBoxW=lambda *a: boxes.append(a[1]))),
                        raising=False)
    assert app.main() == 1
    assert stopped and closed and "--tk" in boxes[0]


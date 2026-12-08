"""Integration of the tray model switch with meeting/pause resource ownership."""
import threading
from types import SimpleNamespace

import pytest

pytest.importorskip("winreg")
from wisper import app, instance, meetings, settings, tray
from wisper.config import Config, load_config, save_config


@pytest.mark.parametrize("mode", ["listening", "paused", "disabled", "meeting"])
def test_model_switch_preserves_suspension_and_updates_settings(tmp_path, monkeypatch, mode):
    config = Config(summary_base_url="https://example.com/v1", summary_model="minutes")
    save_config(tmp_path / "config.yaml", config)
    monkeypatch.setattr(app, "_root", lambda: tmp_path)
    monkeypatch.setattr(app.sys, "argv", ["nova"])
    monkeypatch.setattr(app, "setup_logging", lambda **kwargs: None)
    monkeypatch.setattr(instance, "acquire_instance", lambda: SimpleNamespace(close=lambda: None))
    callbacks = {}
    closed = threading.Event()

    class Engine:
        def __init__(self, config, root):
            self.config, self.backend = config, config.backend
            self.loaded, self.loads = False, 0
            callbacks["engine"] = self
        def resume(self):
            pass
        def load(self):
            self.loaded = True
            self.loads += 1
        def unload(self):
            self.loaded = False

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
            finally:
                callbacks["on_quit"]()
                assert closed.wait(5), "shutdown must not deadlock"

    def make_meetings(schedule, tk_root, root, get_config, resources, **kwargs):
        callbacks.update(get_config=get_config, resources=resources)
        return SimpleNamespace(open_window=lambda: None, toggle_recording=lambda: None,
                               recording=False, busy=False, save_pending=lambda: None,
                               close=lambda: resources(False))

    def make_tray(**kwargs):
        callbacks.update(kwargs)
        return SimpleNamespace(refresh=lambda: None, stop=lambda: None, run_detached=lambda: None)

    monkeypatch.setattr(app, "ModelProcess", Engine)
    monkeypatch.setattr(app, "OverlayHUD", Overlay)
    monkeypatch.setattr(app, "AudioCapture", lambda **kwargs: None)
    monkeypatch.setattr(app, "TextInjector", lambda: None)
    monkeypatch.setattr(app, "Orchestrator", lambda **kwargs: SimpleNamespace(
        cancel=lambda: None, on_press=lambda: None, on_release=lambda: None))
    monkeypatch.setattr(app, "HotkeyListener", lambda *args, **kwargs: SimpleNamespace(
        start=lambda: None, stop=lambda: None))
    monkeypatch.setattr(meetings, "MeetingManager", make_meetings)
    monkeypatch.setattr(settings, "SettingsWindow", lambda *args: SimpleNamespace(open_window=lambda: None))
    monkeypatch.setattr(tray, "TrayApp", make_tray)
    assert app.main() == 0

from dataclasses import replace

import pytest

pytest.importorskip("winreg")  # saving checks the hotkey with keyboard and the key with DPAPI
from wisper.config.config import Config
from wisper.config.load_config import load_config
from wisper.settings.settings_window.settings_window import SettingsWindow


def patch_load_api_key(monkeypatch, fn):
    for module in ("public_state", "_apply", "_open"):
        monkeypatch.setattr(f"wisper.settings.settings_window.{module}.load_api_key", fn)


def patch_save_summary_settings(monkeypatch, fn):
    monkeypatch.setattr("wisper.settings.settings_window._apply.save_summary_settings", fn)


def window(tmp_path, published, applied, cfg=None, startup_cmd=None):
    state = {"cfg": cfg or Config()}

    def apply(new):
        state["cfg"] = new
        applied.append(new)

    return SettingsWindow(lambda fn: fn(), tmp_path / "config.toml", lambda: state["cfg"], apply, tmp_path,
                          on_notes=lambda: None, on_launcher=lambda: None, startup_cmd=startup_cmd,
                          publish=published.append)


def test_open_publishes_every_tab(tmp_path, monkeypatch):
    patch_load_api_key(monkeypatch, lambda base_url=None: "")
    published = []
    window(tmp_path, published, []).open_window()
    state = published[-1]
    assert [s["title"] for s in state["sections"]] == ["Général", "Dictée", "Réunions", "Modèles", "Compte rendu"]
    fields = {f["key"]: f for s in state["sections"] for f in s["fields"]}
    assert fields["live_preview"]["value"] is True and fields["live_preview"]["kind"] == "bool"
    assert fields["backend"]["kind"] == "choice" and fields["backend"]["choices"] == ["cohere", "parakeet"]
    assert fields["num_threads"] == {"key": "num_threads", "label": "Threads CPU", "kind": "text", "value": "4", "choices": []}
    assert state["has_key"] is False and state["startup"] is None and state["open"] is True
    assert "Cohere nano" in next(s for s in state["sections"] if s["title"] == "Modèles")["note"]


def test_save_converts_types_and_applies(tmp_path, monkeypatch):
    keys = []
    patch_load_api_key(monkeypatch, lambda base_url=None: "old-key")
    patch_save_summary_settings(monkeypatch,
                                lambda path, cfg, key: (keys.append(key), __import__("wisper.config.save_config", fromlist=["save_config"]).save_config(path, cfg)))
    published, applied = [], []
    win = window(tmp_path, published, applied)
    win.save({"num_threads": "8", "live_preview": False, "backend": "cohere"})
    assert applied[-1].num_threads == 8 and applied[-1].live_preview is False and applied[-1].backend == "cohere"
    assert load_config(tmp_path / "config.toml").num_threads == 8
    assert keys == ["old-key"]  # no new key typed: the stored one is kept
    assert published[-1]["status"]["ok"] is True and published[-1]["has_key"] is True


def test_save_rejects_a_bad_number_without_applying(tmp_path, monkeypatch):
    patch_load_api_key(monkeypatch, lambda base_url=None: "")
    published, applied = [], []
    window(tmp_path, published, applied).save({"num_threads": "huit"})
    assert applied == []
    assert published[-1]["status"] == {"text": "Threads CPU : valeur invalide « huit ».", "ok": False}


def test_new_key_or_removal_reaches_storage(tmp_path, monkeypatch):
    keys = []
    patch_load_api_key(monkeypatch, lambda base_url=None: "old-key")
    patch_save_summary_settings(monkeypatch, lambda path, cfg, key: keys.append(key))
    win = window(tmp_path, [], [], cfg=replace(Config(), summary_base_url="https://api.example.com/v1"))
    win.save({}, api_key="new-key")
    win.save({}, api_key="")
    assert keys == ["new-key", ""]


class FakeLauncher:
    """The App Launcher's assistant settings, as the Paramètres window sees them."""
    def __init__(self, ok=True):
        self.llm, self.ok, self.saved = {"base_url": "https://openrouter.ai/api/v1", "model": "old/model", "has_key": True}, ok, []
    def public_state(self, open_):
        return {"llm": dict(self.llm)}
    def save_llm(self, base_url, model, api_key):
        self.saved.append((base_url, model, api_key))
        if self.ok:
            self.llm.update(base_url=base_url, model=model, has_key=bool(api_key) or self.llm["has_key"])
        return self.ok


def assistant_window(tmp_path, published, launcher):
    win = window(tmp_path, published, [])
    win.launcher = launcher
    return win


def test_assistant_settings_get_their_own_tab_and_open_there(tmp_path, monkeypatch):
    patch_load_api_key(monkeypatch, lambda base_url=None: "")
    published = []
    assistant_window(tmp_path, published, FakeLauncher()).open_window("Assistant")
    state = published[-1]
    assistant = state["sections"][-1]
    assert assistant["title"] == "Assistant" and state["tab"] == "Assistant"
    assert [(f["key"], f["value"]) for f in assistant["fields"]] == [
        ("assistant_base_url", "https://openrouter.ai/api/v1"), ("assistant_model", "old/model")]
    assert state["assistant_has_key"] is True  # never the key itself


def test_assistant_values_are_saved_by_the_launcher_not_in_config(tmp_path, monkeypatch):
    patch_load_api_key(monkeypatch, lambda base_url=None: "")
    patch_save_summary_settings(monkeypatch, lambda path, cfg, key: None)
    published, launcher = [], FakeLauncher()
    win = assistant_window(tmp_path, published, launcher)
    win.save({"num_threads": "4", "assistant_base_url": " https://openrouter.ai/api/v1 ", "assistant_model": "new/model"},
             assistant_key="sk-or-new")
    assert launcher.saved == [(" https://openrouter.ai/api/v1 ", "new/model", "sk-or-new")]  # the launcher trims
    assert published[-1]["status"]["ok"] is True and published[-1]["assistant_has_key"] is True
    launcher.ok = False
    win.save({"assistant_base_url": "https://u.example/v1", "assistant_model": "m"})
    assert launcher.saved[-1] == ("https://u.example/v1", "m", None) and published[-1]["status"]["ok"] is False


def test_assistant_key_never_goes_to_a_remote_server_in_clear(tmp_path, monkeypatch):
    patch_load_api_key(monkeypatch, lambda base_url=None: "")
    patch_save_summary_settings(monkeypatch, lambda path, cfg, key: None)
    published, applied, launcher = [], [], FakeLauncher()
    win = window(tmp_path, published, applied)
    win.launcher = launcher
    win.save({"num_threads": "8", "assistant_base_url": "http://example.com/v1", "assistant_model": "m"}, assistant_key="k")
    assert published[-1]["status"] == {"text": "Assistant : Utiliser HTTPS pour une API distante", "ok": False}
    assert launcher.saved == [] and applied == []  # nothing persisted
    win.save({"assistant_base_url": "http://localhost:11434/v1", "assistant_model": "qwen3:8b"})
    assert launcher.saved == [("http://localhost:11434/v1", "qwen3:8b", None)]  # a local server may use http


def test_the_assistant_refuses_to_send_its_key_to_a_remote_http_server():
    from wisper.launcher._call_llm import _call_llm
    with pytest.raises(ValueError, match="HTTPS"):
        _call_llm("nova ouvre Spotify", ["Spotify"], {"base_url": "http://example.com/v1", "api_key": "k", "model": "m"})


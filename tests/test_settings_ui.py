from dataclasses import replace

import pytest

pytest.importorskip("winreg")  # saving checks the hotkey with keyboard and the key with DPAPI
import wisper.settings as settings_module
from wisper.config import Config, load_config
from wisper.settings import SettingsWindow


def window(tmp_path, published, applied, cfg=None, startup_cmd=None):
    state = {"cfg": cfg or Config()}

    def apply(new):
        state["cfg"] = new
        applied.append(new)

    return SettingsWindow(lambda fn: fn(), tmp_path / "config.toml", lambda: state["cfg"], apply, tmp_path,
                          on_notes=lambda: None, on_launcher=lambda: None, startup_cmd=startup_cmd,
                          publish=published.append)


def test_open_publishes_every_tab(tmp_path, monkeypatch):
    monkeypatch.setattr(settings_module, "load_api_key", lambda base_url=None: "")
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
    monkeypatch.setattr(settings_module, "load_api_key", lambda base_url=None: "old-key")
    monkeypatch.setattr(settings_module, "save_summary_settings",
                        lambda path, cfg, key: (keys.append(key), __import__("wisper.config").config.save_config(path, cfg)))
    published, applied = [], []
    win = window(tmp_path, published, applied)
    win.save({"num_threads": "8", "live_preview": False, "backend": "cohere"})
    assert applied[-1].num_threads == 8 and applied[-1].live_preview is False and applied[-1].backend == "cohere"
    assert load_config(tmp_path / "config.toml").num_threads == 8
    assert keys == ["old-key"]  # no new key typed: the stored one is kept
    assert published[-1]["status"]["ok"] is True and published[-1]["has_key"] is True


def test_save_rejects_a_bad_number_without_applying(tmp_path, monkeypatch):
    monkeypatch.setattr(settings_module, "load_api_key", lambda base_url=None: "")
    published, applied = [], []
    window(tmp_path, published, applied).save({"num_threads": "huit"})
    assert applied == []
    assert published[-1]["status"] == {"text": "Threads CPU : valeur invalide « huit ».", "ok": False}


def test_new_key_or_removal_reaches_storage(tmp_path, monkeypatch):
    keys = []
    monkeypatch.setattr(settings_module, "load_api_key", lambda base_url=None: "old-key")
    monkeypatch.setattr(settings_module, "save_summary_settings", lambda path, cfg, key: keys.append(key))
    win = window(tmp_path, [], [], cfg=replace(Config(), summary_base_url="https://api.example.com/v1"))
    win.save({}, api_key="new-key")
    win.save({}, api_key="")
    assert keys == ["new-key", ""]

import json

from wisper.launcher.app_launcher.app_launcher import AppLauncher


class Pill:
    def __init__(self):
        self.flashes = []

    def flash(self, message, duration_ms=2000):
        self.flashes.append(message)


def launcher(tmp_path, published, data=None):
    if data is not None:
        (tmp_path / "launcher.json").write_text(json.dumps(data), encoding="utf-8")
    return AppLauncher(lambda fn: fn(), Pill(), tmp_path / "launcher.json", publish=published.append)


def test_add_app_publishes(tmp_path):
    published = []
    apps = launcher(tmp_path, published)
    assert apps.add_app("Discord", "C:/Apps/Discord/Update.exe", "Discord.exe") is True
    state = published[-1]
    assert state["items"] == [{"name": "Discord", "path": "C:/Apps/Discord/Update.exe", "exe": "Discord.exe"}]
    assert state["status"] == {"text": "« Discord » ajoutée.", "ok": True}
    assert json.loads((tmp_path / "launcher.json").read_text(encoding="utf-8"))["apps"][0]["name"] == "Discord"


def test_add_app_rejects_duplicate_name(tmp_path):
    published = []
    apps = launcher(tmp_path, published, {"llm": {}, "apps": [{"name": "Discord", "path": "a.exe"}]})
    assert apps.add_app("discord", "b.exe", "b.exe") is False
    assert published[-1]["status"] == {"text": "« discord » existe déjà.", "ok": False}
    assert len(published[-1]["items"]) == 1


def test_remove_app_publishes(tmp_path):
    published = []
    apps = launcher(tmp_path, published, {"llm": {}, "apps": [{"name": "Spotify", "path": "s.exe"}]})
    apps.remove_app("Spotify")
    assert published[-1]["items"] == [] and published[-1]["status"]["ok"] is True


def test_save_llm_keeps_key_when_none(tmp_path):
    published = []
    apps = launcher(tmp_path, published, {"llm": {"base_url": "u", "api_key": "secret", "model": "m"}, "apps": []})
    apps.save_llm("http://localhost:11434/v1", "qwen3:8b", None)
    saved = json.loads((tmp_path / "launcher.json").read_text(encoding="utf-8"))["llm"]
    assert saved == {"base_url": "http://localhost:11434/v1", "api_key": "secret", "model": "qwen3:8b"}
    apps.save_llm("http://localhost:11434/v1", "qwen3:8b", "new-key")
    assert json.loads((tmp_path / "launcher.json").read_text(encoding="utf-8"))["llm"]["api_key"] == "new-key"


def test_publish_never_contains_api_key(tmp_path):
    published = []
    apps = launcher(tmp_path, published, {"llm": {"base_url": "u", "api_key": "secret", "model": "m"}, "apps": []})
    apps.open_window()
    assert published[-1]["llm"] == {"base_url": "u", "model": "m", "has_key": True}
    assert "secret" not in json.dumps(published)


def test_handle_without_key_opens_window_with_status(tmp_path):
    published = []
    apps = launcher(tmp_path, published, {"llm": {"base_url": "u", "api_key": "", "model": "m"}, "apps": []})
    apps.handle("nova ouvre Discord")
    assert published[-1]["open"] is True
    assert published[-1]["status"] == {"text": "Clé API non configurée.", "ok": False}

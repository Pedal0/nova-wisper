"""Packaging must keep user data and produce portable model paths."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import yaml
import pytest


def build_module():
    spec = importlib.util.spec_from_file_location("nova_build", Path(__file__).parents[1] / "scripts/build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_puts_the_rune_ui_next_to_nova(tmp_path, monkeypatch):
    build = build_module()
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "DIST", tmp_path / "dist")
    exe = tmp_path / "ui/target/release/nova-ui.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"ui")
    (tmp_path / "dist/Nova").mkdir(parents=True)
    calls = []
    monkeypatch.setattr(build.shutil, "which", lambda name: "cargo")
    monkeypatch.setattr(build.subprocess, "run", lambda args, cwd: calls.append((args, cwd)) or SimpleNamespace(returncode=0))
    assert build._build_ui(False) is True
    assert calls == [(["cargo", "build", "--release", "--locked"], tmp_path / "ui")]
    assert (tmp_path / "dist/Nova/nova-ui.exe").read_bytes() == b"ui"
    monkeypatch.setattr(build.shutil, "which", lambda name: None)
    assert build._build_ui(False) is False  # no Rust toolchain: the build stops instead of shipping without its UI


def test_build_copies_models_without_hf_cache_and_backs_up_config(tmp_path, monkeypatch):
    build = build_module()
    for name, value in {"ROOT": tmp_path, "MODELS": tmp_path / "models",
                        "DIST": tmp_path / "dist", "CONFIG": tmp_path / "config.yaml"}.items():
        monkeypatch.setattr(build, name, value)
    model = tmp_path / "models/cohere-transcribe-2.0-nano"
    (model / ".cache").mkdir(parents=True)
    (model / "model.safetensors").write_bytes(b"weights")
    (model / ".cache/download").write_bytes(b"cache")
    build.CONFIG.write_text('backend: cohere\ncohere_model: nano\n', encoding="utf-8")
    dist = build.DIST / "Nova"
    dist.mkdir(parents=True)
    (dist / "notes.json").write_text('["keep"]', encoding="utf-8")
    (dist / "config.yaml").write_text('hotkey: f9\n', encoding="utf-8")
    build._copy_models(False)
    build._copy_config(False)
    assert (dist / "notes.json").read_text() == '["keep"]'
    assert (dist / "config.yaml.bak").read_text() == 'hotkey: f9\n'
    assert not (dist / "models" / model.name / ".cache").exists()
    assert (dist / "models" / model.name / "model.safetensors").read_bytes() == b"weights"
    config = yaml.safe_load((dist / "config.yaml").read_text())
    assert config["cohere_model_dir"] == ""  # changing nano -> 2.0 must still work
    assert config["hotkey"] == "f9"  # a rebuild keeps the user's settings
    (build.DIST / "launcher.json").write_text('{"old": 1}', encoding="utf-8")
    build._migrate_single_file_data(False)
    assert (dist / "launcher.json").read_text() == '{"old": 1}'  # single-file build data
    assert (dist / "notes.json").read_text() == '["keep"]'  # never overwritten


@pytest.mark.parametrize("config, expected", [
    ("backend: cohere\n", [["download_model.py", "--model", "nano"], ["download_meeting_models.py"]]),
    ("backend: cohere\ncohere_model: '2.0'\n", [["download_model.py", "--model", "2.0"], ["download_meeting_models.py"]]),
    ("backend: parakeet\n", [["download_model.py", "--model", "parakeet"], ["download_meeting_models.py"]]),
    ("backend: cohere\ncohere_model_dir: elsewhere\n", [["download_meeting_models.py"]]),  # the user's own folder
])
def test_build_downloads_only_the_models_it_lacks(tmp_path, monkeypatch, config, expected):
    build = build_module()
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "CONFIG", tmp_path / "config.yaml")
    build.CONFIG.write_text(config, encoding="utf-8")
    calls = []
    monkeypatch.setattr(build.subprocess, "run", lambda args, cwd: calls.append([Path(args[1]).name, *args[2:]]))
    build._download_missing()
    assert calls == expected
    calls.clear()
    monkeypatch.setattr(build, "validate_model", lambda *args: None)
    monkeypatch.setattr(build, "validate_speaker_models", lambda root: root)
    build._download_missing()
    assert calls == []


def test_build_rejects_incomplete_selected_model(tmp_path, monkeypatch):
    build = build_module()
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "CONFIG", tmp_path / "config.yaml")
    build.CONFIG.write_text('backend: cohere\nfallback_to_parakeet: true\n', encoding="utf-8")
    assert build._check_models() is False


def test_rebuild_replaces_runtime_and_preserves_user_files(tmp_path, monkeypatch):
    build = build_module()
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "DIST", tmp_path / "dist")
    monkeypatch.setattr(build.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0))
    staging = tmp_path / "build/package/Nova"
    (staging / "_internal").mkdir(parents=True)
    (staging / "_internal/new.dll").write_bytes(b"new runtime")
    (staging / "Nova.exe").write_bytes(b"new executable")
    installed = tmp_path / "dist/Nova"
    (installed / "_internal").mkdir(parents=True)
    (installed / "_internal/obsolete.dll").write_bytes(b"old runtime")
    for name in ("notes.json", "launcher.json", "config.yaml"):
        (installed / name).write_text("user data", encoding="utf-8")
    assert build._compile(False)
    assert not (installed / "_internal/obsolete.dll").exists()
    assert (installed / "_internal/new.dll").read_bytes() == b"new runtime"
    for name in ("notes.json", "launcher.json", "config.yaml"):
        assert (installed / name).read_text() == "user data"


@pytest.mark.parametrize("backend, expected", [("", "parakeet"), ("backend: cohere\n", "cohere")])
def test_rebuild_preserves_legacy_or_explicit_backend(tmp_path, monkeypatch, backend, expected):
    build = build_module()
    monkeypatch.setattr(build, "CONFIG", tmp_path / "config.yaml")
    monkeypatch.setattr(build, "DIST", tmp_path / "dist")
    build.CONFIG.write_text("backend: cohere\n", encoding="utf-8")
    dest = build.DIST / "Nova/config.yaml"
    dest.parent.mkdir(parents=True)
    dest.write_text("model_dir: models/parakeet\nhotkey: f9\n" + backend, encoding="utf-8")
    build._copy_config(False)
    saved = yaml.safe_load(dest.read_text(encoding="utf-8"))
    assert saved["backend"] == expected and saved["hotkey"] == "f9"


def test_link_models_points_dist_at_project_models_without_copying(tmp_path, monkeypatch):
    build = build_module()
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "MODELS", tmp_path / "models")
    monkeypatch.setattr(build, "DIST", tmp_path / "dist")
    monkeypatch.setattr(build, "CONFIG", tmp_path / "config.yaml")
    build.CONFIG.write_text("backend: parakeet\n", encoding="utf-8")
    (tmp_path / "models/parakeet").mkdir(parents=True)
    (tmp_path / "models/parakeet/tokens.txt").write_text("weights", encoding="utf-8")
    (tmp_path / "dist/Nova").mkdir(parents=True)
    linked = tmp_path / "dist/Nova/models"
    assert build._link_models(False) and build._link_models(False)  # rebuilding replaces the link
    assert build._is_junction(linked)
    assert (linked / "parakeet/tokens.txt").read_text() == "weights"
    build._copy_models(False)  # a normal build afterwards copies for real
    assert not build._is_junction(linked) and (linked / "parakeet/tokens.txt").read_text() == "weights"
    assert (tmp_path / "models/parakeet/tokens.txt").read_text() == "weights"  # source untouched
    assert build._link_models(False) is False  # never deletes copied models


def test_tkinter_build_goes_to_its_own_folder_without_the_rune_ui(tmp_path, monkeypatch):
    build = build_module()
    monkeypatch.setattr(build, "DIST", tmp_path / "dist")
    monkeypatch.setattr(build, "TK", True)
    monkeypatch.setattr(build.sys, "argv", ["build.py", "--tk"])
    stale = tmp_path / "dist/NovaTk/nova-ui.exe"
    stale.parent.mkdir(parents=True)
    stale.write_bytes(b"old")
    monkeypatch.setattr(build, "_voices_ready", lambda: True)
    for name in ("_download_missing", "_check_models", "_compile"):
        monkeypatch.setattr(build, name, lambda *args: True)
    for name in ("_copy_models", "_migrate_single_file_data", "_copy_config"):
        monkeypatch.setattr(build, name, lambda *args: None)
    monkeypatch.setattr(build, "_build_ui", lambda debug: pytest.fail("a tkinter build compiles no Rune UI"))
    assert build.main() == 0
    assert build._folder(False) == tmp_path / "dist/NovaTk" and build._folder(True) == tmp_path / "dist/NovaDebugTk"
    assert not stale.exists()  # without nova-ui.exe, Nova starts its tkinter interface


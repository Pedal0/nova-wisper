import importlib.util
import io
from pathlib import Path
import sys
import tarfile
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from wisper.engines.assets.cohere_dir import cohere_dir
from wisper.engines.assets.constants import COHERE_FILES, COHERE_MODELS, PARAKEET_FILES


@pytest.fixture
def downloader(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("nova_download", Path(__file__).parents[1] / "scripts/download_model.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(module, "ARCHIVE", tmp_path / "models/parakeet.tar.bz2")
    monkeypatch.setattr(module, "EXTRACTED", tmp_path / "models/parakeet")
    return module


@pytest.mark.parametrize("variant", ["nano", "2.0"])
def test_download_uses_pinned_checkpoint_and_keeps_existing_files(downloader, tmp_path, monkeypatch, variant):
    destination = tmp_path / cohere_dir(variant)
    destination.mkdir(parents=True)
    (destination / "README.local").write_text("keep", encoding="utf-8")

    def snapshot(**kwargs):
        assert kwargs["repo_id"] == COHERE_MODELS[variant][0]
        assert kwargs["revision"] == COHERE_MODELS[variant][1]
        assert kwargs["local_dir"] == destination
        assert set(COHERE_FILES) <= set(kwargs["allow_patterns"])
        assert "*" not in kwargs["allow_patterns"]
        for name in COHERE_FILES:
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"downloaded")

    checkpoint = MagicMock()
    checkpoint.__enter__.return_value.keys.return_value = ["tensor"]
    monkeypatch.setitem(sys.modules, "huggingface_hub", SimpleNamespace(snapshot_download=snapshot))
    monkeypatch.setitem(sys.modules, "safetensors", SimpleNamespace(safe_open=lambda *a, **k: checkpoint))
    monkeypatch.setattr(sys, "argv", ["download_model.py", "--model", variant])
    assert downloader.main() == 0
    assert (destination / "README.local").read_text() == "keep"


def test_proxy_error_is_reported_without_losing_partial_download(downloader, monkeypatch, capsys):
    def snapshot(**kwargs):
        path = kwargs["local_dir"] / ".cache/partial.incomplete"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"resumable")
        raise RuntimeError("proxy authorization required")

    monkeypatch.setitem(sys.modules, "huggingface_hub", SimpleNamespace(snapshot_download=snapshot))
    monkeypatch.setattr(sys, "argv", ["download_model.py"])
    assert downloader.main() == 1
    assert "proxy authorization required" in capsys.readouterr().err
    assert list(downloader.MODELS_DIR.rglob("*.incomplete"))[0].read_bytes() == b"resumable"


def test_incomplete_parakeet_can_be_repaired(downloader, monkeypatch):
    downloader.EXTRACTED.mkdir(parents=True)
    (downloader.EXTRACTED / "tokens.txt").write_bytes(b"")

    def download(url, archive):
        with tarfile.open(archive, "w:bz2") as tar:
            for name in PARAKEET_FILES:
                entry = tarfile.TarInfo(f"parakeet/{name}")
                entry.size = len(b"downloaded")
                tar.addfile(entry, io.BytesIO(b"downloaded"))

    monkeypatch.setattr(downloader.urllib.request, "urlretrieve", download)
    monkeypatch.setattr(sys, "argv", ["download_model.py", "--model", "parakeet"])
    assert downloader.main() == 0
    assert (downloader.EXTRACTED / "tokens.txt").read_bytes() == b"downloaded"

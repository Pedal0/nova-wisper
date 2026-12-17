"""GPU by default: Parakeet asks sherpa-onnx for CUDA only when its build ships it."""
from pathlib import Path
import types

import pytest

from wisper.engines.parakeet.transcriber import load
from wisper.engines.parakeet.sherpa_has_cuda import sherpa_has_cuda
from wisper.engines.parakeet.transcriber.transcriber import Transcriber


def _fake_spec(origin):
    return types.SimpleNamespace(origin=str(origin))


def test_sherpa_has_cuda_detects_the_cuda_provider_dll(tmp_path, monkeypatch):
    package = tmp_path / "sherpa_onnx"
    (package / "lib").mkdir(parents=True)
    monkeypatch.setattr("importlib.util.find_spec", lambda name: _fake_spec(package / "__init__.py") if name == "sherpa_onnx" else None)
    assert sherpa_has_cuda() is False
    (package / "lib" / "onnxruntime_providers_cuda.dll").write_bytes(b"x")
    assert sherpa_has_cuda() is True


@pytest.mark.parametrize("device,has_cuda,expected", [
    ("cuda", True, ["cuda"]),
    ("cuda", False, ["cpu"]),
    ("cpu", True, ["cpu"]),
])
def test_parakeet_provider_follows_device_and_build(monkeypatch, device, has_cuda, expected):
    calls = []
    monkeypatch.setattr(load, "sherpa_has_cuda", lambda: has_cuda)
    monkeypatch.setattr(Transcriber, "_build", staticmethod(lambda model_dir, provider: calls.append(provider) or object()))
    Transcriber("unused", device=device)
    assert calls == expected


def test_parakeet_falls_back_to_cpu_when_cuda_fails(monkeypatch):
    calls = []
    def build(model_dir, provider):
        calls.append(provider)
        if provider == "cuda":
            raise RuntimeError("no CUDA device")
        return object()
    monkeypatch.setattr(load, "sherpa_has_cuda", lambda: True)
    monkeypatch.setattr(Transcriber, "_build", staticmethod(build))
    assert Transcriber("unused", device="cuda").loaded
    assert calls == ["cuda", "cpu"]

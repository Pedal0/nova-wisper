from pathlib import Path


def sherpa_has_cuda() -> bool:
    """True when the installed sherpa-onnx ships ONNX Runtime's CUDA provider.

    The PyPI wheel is CPU-only: asking it for "cuda" only prints a warning and
    runs on CPU, so the provider is requested only when the GPU build is present.
    """
    import importlib.util
    for name in ("sherpa_onnx", "sherpa_onnx_core"):
        spec = importlib.util.find_spec(name)
        if spec and spec.origin and (Path(spec.origin).parent / "lib" / "onnxruntime_providers_cuda.dll").exists():
            return True
    return False

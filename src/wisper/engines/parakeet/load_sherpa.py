from pathlib import Path


def load_sherpa():
    # Preload only when inference needs it, ahead of Windows' older system DLL.
    import ctypes
    import importlib.util
    import sys
    if sys.platform == "win32":
        spec = importlib.util.find_spec("sherpa_onnx")
        dll = Path(spec.origin).parent / "lib" / "onnxruntime.dll" if spec and spec.origin else None
        if dll and dll.exists():
            ctypes.CDLL(str(dll))
    import sherpa_onnx
    return sherpa_onnx

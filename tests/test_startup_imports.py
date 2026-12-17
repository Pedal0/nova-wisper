import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("winreg")

ROOT = Path(__file__).resolve().parents[1]


def test_importing_the_app_loads_no_heavy_library():
    code = (
        "import sys, wisper.app; "
        "print(sorted(m for m in ('torch', 'transformers', 'torchaudio', 'sherpa_onnx', 'pyaudiowpatch', 'av') "
        "if m in sys.modules))"
    )
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120)
    assert result.stdout.strip() == "[]", result.stderr

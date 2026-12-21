import gc
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


@pytest.fixture(autouse=True)
def _collect_garbage_on_main_thread():
    yield
    # Tk objects freed by GC on another thread (TkHost's) make Tcl panic: free them here.
    gc.collect()

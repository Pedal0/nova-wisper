import sys
from pathlib import Path


def _root() -> Path:
    """Project root: exe directory (frozen) or working directory (dev)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path.cwd()

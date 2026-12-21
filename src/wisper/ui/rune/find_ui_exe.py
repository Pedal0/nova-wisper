from __future__ import annotations

import os
import sys
from pathlib import Path


def find_ui_exe(root: Path) -> Path | None:
    """nova-ui.exe next to the frozen Nova.exe, or the dev build; None means use tkinter."""
    if os.environ.get("NOVA_UI") == "tk":
        return None
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).parent / "nova-ui.exe"
    else:
        exe = root / "ui" / "target" / "release" / "nova-ui.exe"
    return exe if exe.is_file() else None

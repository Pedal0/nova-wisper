from __future__ import annotations

import subprocess
import threading
from collections.abc import Callable
from pathlib import Path


def __init__(
    self,
    exe: Path | list[str],
    log_path: Path,
    on_event: Callable[[dict], None],
    on_exit: Callable[[int | None], None],
) -> None:
    self._on_event = on_event
    self._on_exit = on_exit
    self._ready = threading.Event()
    self._write_lock = threading.Lock()
    self._log = open(log_path, "a", encoding="utf-8")  # the UI's stderr: Rune diagnostics, panics
    cmd = exe if isinstance(exe, list) else [str(exe)]
    self._proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self._log,
        encoding="utf-8", bufsize=1,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    threading.Thread(target=self._read, name="nova-ui-reader", daemon=True).start()

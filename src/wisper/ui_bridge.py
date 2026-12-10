"""Talks to nova-ui.exe (Rune): UTF-8 JSON lines, Python -> UI on stdin, UI -> Python on stdout."""
from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

logger = logging.getLogger(__name__)


def find_ui_exe(root: Path) -> Path | None:
    """nova-ui.exe next to the frozen Nova.exe, or the dev build; None means use tkinter."""
    if os.environ.get("NOVA_UI") == "tk":
        return None
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).parent / "nova-ui.exe"
    else:
        exe = root / "ui" / "target" / "release" / "nova-ui.exe"
    return exe if exe.is_file() else None


class RuneUI:
    """The UI process. Started at construction so messages sent before `start()` wait in the pipe."""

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

    def start(self, timeout: float = 15.0) -> bool:
        """True once the UI said it is ready; False if it did not within `timeout` (or died)."""
        return self._ready.wait(timeout)

    def send(self, t: str, **fields) -> None:
        """Thread-safe. A closed pipe (the UI is gone) is ignored: `on_exit` already reports it."""
        line = json.dumps({"t": t, **fields}, ensure_ascii=False)
        with self._write_lock:
            try:
                self._proc.stdin.write(line + "\n")
                self._proc.stdin.flush()
            except (OSError, ValueError):
                pass
        logger.debug("ui <- %s", t)

    def stop(self) -> None:
        self.send("quit")
        with self._write_lock:
            try:
                self._proc.stdin.close()
            except OSError:
                pass
        try:
            self._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            logger.warning("nova-ui did not quit in 5 s; killing it")
            self._proc.kill()
            self._proc.wait()

    def wait(self) -> int | None:
        return self._proc.wait()

    def _read(self) -> None:
        for line in self._proc.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue  # Rune or a dependency printed something that is not ours
            if not isinstance(event, dict):
                continue
            if event.get("e") == "ready":
                self._ready.set()
            try:
                self._on_event(event)
            except Exception:
                logger.exception("UI event handler failed")
        code = self._proc.wait()
        self._log.close()
        logger.info("nova-ui exited (%s)", code)
        self._on_exit(code)


class RunePill:
    """The dictation pill in the Rune UI, with the OverlayHUD methods the rest of Nova calls."""

    def __init__(self, ui: RuneUI, width: int = 380) -> None:
        self._ui = ui
        # overlay_width, at least 380 px as the tkinter pill: the phase label and the text need two lines' room.
        ui.send("pill.config", width=max(380, width))

    # The dictation's stages after the key is released (PR #9's staged pill): the UI paces them so each reads.
    def processing(self) -> None:
        self._ui.send("pill.phase", phase="processing")

    def final(self, text: str) -> None:
        self._ui.send("pill.phase", phase="final", text=text)

    def inserting(self) -> None:
        self._ui.send("pill.phase", phase="inserting")

    def inserted(self) -> None:
        self._ui.send("pill.phase", phase="inserted")

    def show(self) -> None:
        self._ui.send("pill.show")

    def hide(self) -> None:
        self._ui.send("pill.hide")

    def update(self, text: str) -> None:
        self._ui.send("pill.text", text=text)

    def flash(self, message: str, duration_ms: int = 2000) -> None:
        self._ui.send("pill.flash", text=message, ms=duration_ms)

    def schedule(self, func: Callable[[], None]) -> None:
        func()  # no UI thread to marshal onto on the Python side

    def create_window(self) -> None:
        pass

    def start(self) -> None:
        pass

    def close(self) -> None:
        self._ui.stop()

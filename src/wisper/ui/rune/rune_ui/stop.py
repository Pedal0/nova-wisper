from __future__ import annotations

import logging
import subprocess

logger = logging.getLogger(__name__)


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

from __future__ import annotations

import json
import logging

logger = logging.getLogger(__name__)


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

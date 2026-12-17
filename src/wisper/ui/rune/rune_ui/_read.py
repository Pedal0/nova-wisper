from __future__ import annotations

import json
import logging

logger = logging.getLogger(__name__)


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

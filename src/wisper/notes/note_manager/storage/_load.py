from __future__ import annotations

import json
import logging

logger = logging.getLogger(__name__)


def _load(self) -> list[dict]:
    try:
        if self._path.exists():
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except Exception:
        logger.exception("Could not load notes from %s", self._path)
    return []

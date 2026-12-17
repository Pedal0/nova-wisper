from __future__ import annotations

import json
import logging

from wisper.launcher.constants import _DEFAULT_LLM

logger = logging.getLogger(__name__)


def _load(self) -> dict:
    try:
        if self._path.exists():
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        logger.exception("Could not load launcher data from %s", self._path)
    return {"llm": dict(_DEFAULT_LLM), "apps": []}

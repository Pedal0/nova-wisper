from __future__ import annotations

from wisper.launcher.constants import _DEFAULT_LLM


def _llm(self) -> dict:
    return self._data.setdefault("llm", dict(_DEFAULT_LLM))

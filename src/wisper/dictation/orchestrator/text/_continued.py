from __future__ import annotations


def _continued(self, text: str) -> str:
    return text[:1].lower() + text[1:] if self._lowercase_next else text

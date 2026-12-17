from __future__ import annotations


def _joined(tokens) -> str:
    return "".join(token for token, *_ in tokens).strip()

from __future__ import annotations


def _api_root(base_url: str) -> str:
    base = base_url.rstrip("/")
    return base[: -len("/chat/completions")] if base.endswith("/chat/completions") else base

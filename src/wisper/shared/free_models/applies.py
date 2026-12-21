from __future__ import annotations

import urllib.parse


def applies(base_url: str, model: str) -> bool:
    return urllib.parse.urlsplit(base_url).hostname == "openrouter.ai" and model.endswith(":free")

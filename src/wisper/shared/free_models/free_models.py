from __future__ import annotations

import json
import time
import urllib.request

from wisper.shared.free_models._api_root import _api_root
from wisper.shared.free_models._is_free import _is_free
from wisper.shared.free_models.constants import CATALOG_TTL, MIN_COMPLETION_TOKENS
from wisper.shared.free_models.state import _catalog, _lock
from wisper.shared.http.open_api import open_api


def free_models(base_url: str, timeout: float = 15.0) -> list[str]:
    """Free text models able to answer at length, largest context first (cached 10 minutes)."""
    root = _api_root(base_url)
    with _lock:
        cached = _catalog.get(root)
        if cached and time.monotonic() - cached[0] < CATALOG_TTL:
            return list(cached[1])
    # No Authorization header: the public catalog needs no key.
    request = urllib.request.Request(root + "/models", headers={"Accept": "application/json"})
    with open_api(request, timeout) as response:
        data = json.loads(response.read(8 * 1024**2))["data"]
    models = [m for m in data
              if isinstance(m, dict) and isinstance(m.get("id"), str) and m["id"].endswith(":free")
              and not m["id"].startswith("~")  # moving aliases of a model already listed
              and _is_free(m)
              and "text" in ((m.get("architecture") or {}).get("output_modalities") or ["text"])
              and "temperature" in (m.get("supported_parameters") or [])
              and ((m.get("top_provider") or {}).get("max_completion_tokens") or 0) >= MIN_COMPLETION_TOKENS]
    models.sort(key=lambda m: (m.get("context_length") or 0, m.get("created") or 0), reverse=True)
    ids = [m["id"] for m in models]
    with _lock:
        _catalog[root] = (time.monotonic(), ids)
    return list(ids)

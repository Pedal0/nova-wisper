"""OpenRouter free-model fallback.

Free OpenRouter models come and go: a model loses its last provider (HTTP 404) or
its shared pool is busy (429, 502, 503). When the configured model is itself a
free one, another free model from OpenRouter's public catalog takes over, and the
one that worked is tried first next time. A paid model is never swapped for a
free one: free providers may keep what they receive.
"""
from __future__ import annotations

import json
import logging
import threading
import time
import urllib.parse
import urllib.request

from wisper.config import open_api

logger = logging.getLogger(__name__)

FALLBACK_STATUSES = {404, 429, 502, 503}
MAX_FALLBACKS = 5
CATALOG_TTL = 600.0
MIN_COMPLETION_TOKENS = 16384

_lock = threading.Lock()
_catalog: dict[str, tuple[float, list[str]]] = {}
_working: dict[tuple[str, str], str] = {}


def reset() -> None:
    with _lock:
        _catalog.clear()
        _working.clear()


def _api_root(base_url: str) -> str:
    base = base_url.rstrip("/")
    return base[: -len("/chat/completions")] if base.endswith("/chat/completions") else base


def applies(base_url: str, model: str) -> bool:
    return urllib.parse.urlsplit(base_url).hostname == "openrouter.ai" and model.endswith(":free")


def _status(exc: BaseException):
    return getattr(exc, "status", None) or getattr(exc, "code", None)


def _is_free(model: dict) -> bool:
    try:
        pricing = model.get("pricing") or {}
        return float(pricing.get("prompt", 1)) == 0 and float(pricing.get("completion", 1)) == 0
    except (TypeError, ValueError):
        return False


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


def call_with_fallback(base_url: str, model: str, call, timeout: float = 15.0):
    """Run call(model); on an unavailable free OpenRouter model, retry with other free ones.

    Returns (result, model_used). Raises the original error when no fallback applies.
    """
    root = _api_root(base_url)
    with _lock:
        first = _working.get((root, model), model)
    try:
        return call(first), first
    except Exception as exc:
        if not applies(root, model) or _status(exc) not in FALLBACK_STATUSES:
            raise
        last = exc
        logger.warning("Model %s unavailable (HTTP %s); looking for another free OpenRouter model.", first, _status(exc))
    try:
        candidates = free_models(root, timeout)
    except Exception as exc:
        logger.warning("OpenRouter free model list unavailable: %s", exc)
        raise last from None
    tried = {first}
    for candidate in [model, *candidates]:
        if candidate in tried:
            continue
        if len(tried) > MAX_FALLBACKS:
            break
        tried.add(candidate)
        try:
            result = call(candidate)
        except Exception as exc:
            if _status(exc) not in FALLBACK_STATUSES:
                raise
            last = exc
            logger.warning("Fallback model %s unavailable too (HTTP %s).", candidate, _status(exc))
            continue
        with _lock:
            if candidate == model:
                _working.pop((root, model), None)
            else:
                _working[(root, model)] = candidate
        if candidate != model:
            logger.warning("Using free OpenRouter model %s instead of %s.", candidate, model)
        return result, candidate
    raise last

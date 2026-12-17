from __future__ import annotations

import logging

from wisper.shared.free_models._api_root import _api_root
from wisper.shared.free_models._status import _status
from wisper.shared.free_models.applies import applies
from wisper.shared.free_models.constants import FALLBACK_STATUSES, MAX_FALLBACKS
from wisper.shared.free_models.free_models import free_models
from wisper.shared.free_models.state import _lock, _working

logger = logging.getLogger(__name__)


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

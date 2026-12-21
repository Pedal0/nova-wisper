from __future__ import annotations


def _is_free(model: dict) -> bool:
    try:
        pricing = model.get("pricing") or {}
        return float(pricing.get("prompt", 1)) == 0 and float(pricing.get("completion", 1)) == 0
    except (TypeError, ValueError):
        return False

from __future__ import annotations

from wisper.meetings.summary.minutes._tidy import _tidy


def _tidy_minutes(value: dict) -> dict:
    for field in ("summary", "context"):
        value[field] = _tidy(value[field])
    if isinstance(value.get("key_points"), list):
        value["key_points"] = [_tidy(point) for point in value["key_points"]]
    for item in value.get("decisions", []):
        if isinstance(item, dict):
            item["text"] = _tidy(item.get("text"))
    for item in value.get("actions", []):
        if isinstance(item, dict):
            item["task"], item["due"] = _tidy(item.get("task")), _tidy(item.get("due"))
    return value

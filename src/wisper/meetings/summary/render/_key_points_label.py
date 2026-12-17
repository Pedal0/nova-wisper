from __future__ import annotations

from wisper.meetings.summary.constants import FRENCH_LABELS


def _key_points_label(minutes: dict) -> str:
    label = minutes.get("labels", {}).get("key_points")
    return label or (FRENCH_LABELS["key_points"] if minutes.get("language", "fr") == "fr" else "Key points")

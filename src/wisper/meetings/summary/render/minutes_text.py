from __future__ import annotations

from datetime import datetime

from wisper.meetings.summary.constants import FRENCH_LABELS
from wisper.meetings.summary.render._key_points_label import _key_points_label


def minutes_text(data: dict, minutes: dict) -> str:
    labels = minutes.get("labels", FRENCH_LABELS)  # Legacy saved minutes keep their original French labels.
    date = data.get("meeting_date", data["created_at"])
    date_format = "%d/%m/%Y à %H:%M" if minutes.get("language", "fr") == "fr" else "%Y-%m-%d %H:%M"
    date = datetime.fromisoformat(date).strftime(date_format) if date else labels["unknown_date"]
    participants = list(dict.fromkeys(data["speakers"][s["speaker"]]["name"] for s in data["segments"]
                                     if s["text"] and not s.get("duplicate_of")))
    lines = [labels["date_summary"], date + " · " + data["title"], minutes["summary"], "",
             labels["participants"], ", ".join(participants) or labels["unspecified"], "", labels["context"], minutes["context"], ""]
    if minutes.get("key_points"):
        lines.extend([_key_points_label(minutes), *("• " + point for point in minutes["key_points"]), ""])
    lines.append(labels["decisions"])
    lines.extend(["• " + d["text"] for d in minutes["decisions"]] or [labels["no_decisions"]])
    lines.extend(["", labels["actions"], " | ".join(labels[key] for key in ("task", "owners", "due"))])
    for action in minutes["actions"]:
        owners = ", ".join(data["speakers"][key]["name"] for key in action["owners"]) or labels["unspecified"]
        lines.append(" | ".join((action["task"].replace("|", "/"), owners.replace("|", "/"), (action.get("due") or labels["unspecified_due"]).replace("|", "/"))))
    if not minutes["actions"]:
        lines.append(labels["no_actions"])
    return "\n".join(lines)

from __future__ import annotations

from wisper.meetings.summary.minutes._validate_language import _validate_language


def validate_minutes(value, segment_ids: set[str], speaker_ids: set[str] | dict[str, str]) -> dict:
    if not isinstance(value, dict) or not all(isinstance(value.get(k), str) for k in ("summary", "context")):
        raise ValueError("Réponse API invalide : résumé/contexte manquant")
    if "key_points" in value and (not isinstance(value["key_points"], list)
                                  or not all(isinstance(point, str) for point in value["key_points"])):
        raise ValueError("Réponse API invalide : key_points")
    if "language" in value or "labels" in value:
        _validate_language(value)
    for section in ("decisions", "actions"):
        if not isinstance(value.get(section), list):
            raise ValueError("Réponse API invalide : " + section)
        for item in value[section]:
            field = "text" if section == "decisions" else "task"
            if not isinstance(item, dict) or not isinstance(item.get(field), str):
                raise ValueError("Élément de compte rendu invalide")
            refs = item.get("sources")
            if not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r in segment_ids for r in refs):
                raise ValueError("Décision/action sans référence à la transcription")
            if section == "actions":
                owners = item.get("owners")
                if not isinstance(owners, list) or not all(isinstance(owner, str) for owner in owners):
                    raise ValueError("Responsable inconnu dans la réponse API")
                # Small local models write a participant's name for its id: resolve exact names, refuse anyone else.
                names = {" ".join(name.split()).casefold(): key for key, name in speaker_ids.items()} if isinstance(speaker_ids, dict) else {}
                item["owners"] = owners = list(dict.fromkeys(o if o in speaker_ids else names.get(" ".join(o.split()).casefold(), o) for o in owners))
                if not all(owner in speaker_ids for owner in owners):
                    raise ValueError("Responsable inconnu dans la réponse API")
                if item.get("due") is not None and not isinstance(item["due"], str):
                    raise ValueError("Échéance invalide")
    return value

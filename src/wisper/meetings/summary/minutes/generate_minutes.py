from __future__ import annotations

import hashlib
import json

from wisper.meetings.summary.minutes.summary_sections import summary_sections
from wisper.meetings.summary.minutes.validate_minutes import validate_minutes
from wisper.meetings.summary.request._request import _request


def generate_minutes(data: dict, config, key: str, cancel, progress=lambda value: None,
                     approve=lambda payload: True, *, cache=None, checkpoint=lambda value: None,
                     partial: bool = False) -> dict | None:
    if not config.summary_base_url or not config.summary_model:
        raise ValueError("Configurer l’URL et le modèle du compte rendu dans Paramètres.")
    parts = list(summary_sections(data, partial))
    if not parts and partial:
        return None
    if not parts:
        raise ValueError("La transcription est vide.")
    cache = cache if cache is not None else {"version": 1}
    entries = cache.setdefault("entries", {})
    # An action's owner need not speak in the section that assigns it.
    speakers = {key: data["speakers"][key]["name"] for key in sorted(data["speakers"])}
    results = []
    def request(content, ids):
        payload = json.dumps({"date": data.get("meeting_date", data["created_at"]), "title": data["title"], "participants": speakers,
                              "language_policy": "match_dominant_spoken_language",
                              **content}, ensure_ascii=False, sort_keys=True)
        if len(payload) > 60000:
            raise ValueError("Synthèse intermédiaire trop longue. Réduire la réunion en plusieurs parties.")
        signature = hashlib.sha256(json.dumps([2, config.summary_base_url, config.summary_model, payload],
                                              ensure_ascii=False).encode("utf-8")).hexdigest()
        if cancel.is_set():
            raise InterruptedError("Génération annulée")
        if signature in entries:
            return validate_minutes(entries[signature], ids, speakers)
        if cancel.is_set() or not approve(payload) or cancel.is_set():
            raise InterruptedError("Génération annulée")
        result = _request(config, key, payload)
        if cancel.is_set():
            raise InterruptedError("Génération annulée")
        result = validate_minutes(result, ids, speakers)
        entries[signature] = result
        checkpoint(cache)
        return result
    for index, (part, ids) in enumerate(parts):
        if cancel.is_set():
            raise InterruptedError("Génération annulée")
        progress(f"Compte rendu : section {index + 1}/{len(parts)}")
        results.append((request({"transcript": part}, ids), ids))
    # Bound every reduction request as well, even for many hours of meeting.
    while len(results) > 1:
        reduced = []
        for offset in range(0, len(results), 2):
            group = results[offset:offset + 2]
            if len(group) == 1:
                reduced.extend(group)
                continue
            if cancel.is_set():
                raise InterruptedError("Génération annulée")
            progress("Fusion du compte rendu")
            ids = set.union(*(entry[1] for entry in group))
            reduced.append((request({"partial_minutes": [entry[0] for entry in group]}, ids), ids))
        results = reduced
    return results[0][0]

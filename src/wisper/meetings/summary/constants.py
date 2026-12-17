import re


FRENCH_LABELS = {
    "date_summary": "Date & résumé général de la réunion", "participants": "Participants", "context": "Contexte",
    "decisions": "Décisions", "actions": "Actions à faire", "task": "Action", "owners": "Personnes concernées",
    "due": "Échéance", "unspecified": "Non précisé", "unspecified_due": "Non précisée", "unknown_date": "Date non précisée",
    "no_decisions": "Aucune décision explicite.", "no_actions": "Aucune action explicite.",
    "draft": "Brouillon provisoire · transcription partielle", "key_points": "Points clés",
}
# Minutes saved before key points existed carry no label for them: it stays optional.
_REQUIRED_LABELS = tuple(key for key in FRENCH_LABELS if key != "key_points")
_DASH_RE = re.compile(r"\s+[—–]\s+|[—–]")

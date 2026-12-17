import re

from wisper.meetings.summary.constants import _REQUIRED_LABELS


def _validate_language(value):
    language, labels = value.get("language"), value.get("labels")
    if not isinstance(language, str) or not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z]{2,4})?", language):
        raise ValueError("Réponse API invalide : langue du compte rendu manquante.")
    if not isinstance(labels, dict) or any(not isinstance(labels.get(key), str) or not labels[key].strip()
                                           or len(labels[key]) > 200 or any(c in labels[key] for c in "\r\n|")
                                           for key in _REQUIRED_LABELS):
        raise ValueError("Réponse API invalide : libellés du compte rendu manquants ou invalides.")
    key_points = labels.get("key_points")
    if key_points is not None and (not isinstance(key_points, str) or not key_points.strip() or len(key_points) > 200
                                   or any(c in key_points for c in "\r\n|")):
        raise ValueError("Réponse API invalide : libellés du compte rendu manquants ou invalides.")

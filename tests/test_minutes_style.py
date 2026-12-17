"""Minutes read like a participant's note: concrete key points, real decisions, no long dashes."""
import io
import json
from types import SimpleNamespace

import pytest

from wisper.config.config import Config
from wisper.meetings.summary.constants import FRENCH_LABELS
from wisper.meetings.summary.minutes.validate_minutes import validate_minutes
from wisper.meetings.summary.render.minutes_html import minutes_html
from wisper.meetings.summary.render.minutes_text import minutes_text
from wisper.meetings.summary.request._request import _request
from wisper.meetings.summary.translation.translate_minutes import translate_minutes

DATA = {"created_at": "2026-12-16T18:04:00+01:00", "title": "Programme", "speakers": {"a": {"name": "Alice"}},
        "segments": [{"id": "s1", "text": "Le prix est de 6 250 euros.", "speaker": "a", "start": 0, "end": 3}]}


def reply(monkeypatch, minutes, sent=None):
    def open_request(request, timeout):
        if sent is not None:
            sent.append(json.loads(request.data))
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(minutes)}}]}).encode())
    monkeypatch.setattr("urllib.request.build_opener", lambda *args: SimpleNamespace(open=open_request))


def config():
    return Config(summary_base_url="http://localhost:8000/v1", summary_model="test")


def test_prompt_asks_for_a_short_factual_note(monkeypatch):
    sent = []
    reply(monkeypatch, {"summary": "s", "context": "c", "decisions": [], "actions": [], "language": "fr",
                        "labels": FRENCH_LABELS}, sent)
    _request(config(), "", '{"transcript": "x"}')
    prompt = sent[0]["messages"][0]["content"]
    for rule in ("250 à 400 mots", "key_points", "tiret long", "selon X", "logistique de l'appel",
                 "Une décision est un choix acté"):
        assert rule in prompt


def test_long_dashes_are_removed_from_every_field(monkeypatch):
    reply(monkeypatch, {"summary": "Séjour — six semaines", "context": "Cadre – école", "key_points": ["Juillet—août", "2–3 semaines"],
                        "decisions": [{"text": "Départ — 15 juillet", "sources": ["s1"]}],
                        "actions": [{"task": "Payer — avant avril", "owners": [], "due": "15 avril — au plus tard", "sources": ["s1"]}],
                        "language": "fr", "labels": FRENCH_LABELS})
    result = _request(config(), "", '{"transcript": "x"}')
    assert result["summary"] == "Séjour, six semaines" and result["context"] == "Cadre, école"
    assert result["key_points"] == ["Juillet-août", "2-3 semaines"]
    assert result["decisions"][0]["text"] == "Départ, 15 juillet"
    assert result["actions"][0]["task"] == "Payer, avant avril" and result["actions"][0]["due"] == "15 avril, au plus tard"


def test_key_points_are_rendered_and_exported():
    minutes = {"summary": "Présentation.", "context": "Appel.", "key_points": ["Prix : 6 250 €."], "decisions": [],
               "actions": [], "language": "fr", "labels": FRENCH_LABELS}
    text = minutes_text(DATA, minutes)
    assert "Points clés\n• Prix : 6 250 €." in text
    assert "—" not in text and "16/12/2026 à 18:04 · Programme" in text
    assert "Points clés</h2>" in minutes_html(text, FRENCH_LABELS)


def test_minutes_without_key_points_or_their_label_still_render():
    legacy_labels = {key: value for key, value in FRENCH_LABELS.items() if key != "key_points"}
    minutes = {"summary": "s", "context": "c", "decisions": [], "actions": [], "language": "fr", "labels": legacy_labels}
    validate_minutes(minutes, set(), set())
    assert "Points clés" not in minutes_text(DATA, minutes)
    english = {**minutes, "language": "en", "labels": {**legacy_labels, "context": "Context"}, "key_points": ["Price"]}
    assert "Key points\n• Price" in minutes_text(DATA, english)


def test_key_points_must_be_a_list_of_text():
    with pytest.raises(ValueError, match="key_points"):
        validate_minutes({"summary": "s", "context": "c", "key_points": "Prix", "decisions": [], "actions": []}, set(), set())


def test_translation_accepts_labels_saved_before_key_points(monkeypatch):
    legacy_labels = {key: value for key, value in FRENCH_LABELS.items() if key != "key_points"}
    reply(monkeypatch, {"text": "Minutes", "language": "en", "labels": {**legacy_labels, "context": "Context"}})
    cancel = SimpleNamespace(is_set=lambda: False)
    result = translate_minutes("Compte rendu", legacy_labels, "English", config(), "", cancel, lambda v: None, lambda p: True)
    assert result["text"] == "Minutes"

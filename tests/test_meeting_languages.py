import io
import json
import threading
from types import SimpleNamespace

import pytest

from wisper.config.config import Config
from wisper.meetings.summary.constants import FRENCH_LABELS
from wisper.meetings.summary.minutes.generate_minutes import generate_minutes
from wisper.meetings.summary.minutes.validate_minutes import validate_minutes
from wisper.meetings.summary.render.minutes_html import minutes_html
from wisper.meetings.summary.render.minutes_text import minutes_text
from wisper.meetings.summary.request._request import _request
from wisper.meetings.summary.translation._translation_parts import _translation_parts
from wisper.meetings.summary.translation.translate_minutes import translate_minutes


ENGLISH_LABELS = {
    "date_summary": "Meeting date and summary", "participants": "Participants", "context": "Context",
    "decisions": "Decisions", "actions": "Action items", "task": "Task", "owners": "Owners", "due": "Due date",
    "unspecified": "Not specified", "unspecified_due": "Not specified", "unknown_date": "Date not specified",
    "no_decisions": "No explicit decisions.", "no_actions": "No explicit actions.", "draft": "Provisional draft — partial transcript",
}


def response(language="en"):
    return {"language": language, "labels": ENGLISH_LABELS if language == "en" else FRENCH_LABELS,
            "summary": "Project review" if language == "en" else "Point projet", "context": "Delivery" if language == "en" else "Livraison",
            "decisions": [], "actions": []}


def config():
    return Config(summary_base_url="http://localhost:8000/v1", summary_model="test")


def test_labels_come_after_the_minutes_in_the_requested_json(monkeypatch):
    seen = {}
    monkeypatch.setattr("wisper.meetings.summary.request._request._request_json", lambda config, key, instructions, payload:
                        seen.setdefault("instructions", instructions) and response("fr"))
    _request(config(), "", "{}")
    template = seen["instructions"].split("Réponds uniquement en JSON : ", 1)[1]
    # qwen3.5:4b wrote the whole minutes inside a labels object placed first (decisions, actions share its keys).
    assert template.index('"actions"') < template.index('"labels"')


def test_owners_named_like_a_participant_are_resolved():
    minutes = {"summary": "s", "context": "c", "decisions": [],
               "actions": [{"task": "Corriger l'export", "owners": [" julien robert", "speaker_2"], "due": None, "sources": ["a"]}]}
    validate_minutes(minutes, {"a"}, {"speaker_1": "Camille Martin", "speaker_2": "Julien Robert"})
    assert minutes["actions"][0]["owners"] == ["speaker_2"]
    minutes["actions"][0]["owners"] = ["Quelqu'un d'autre"]
    with pytest.raises(ValueError, match="Responsable inconnu"):
        validate_minutes(minutes, {"a"}, {"speaker_1": "Camille Martin", "speaker_2": "Julien Robert"})


@pytest.mark.parametrize("url, thinking_off", [("http://localhost:11434/v1", True), ("http://127.0.0.1:1234/v1", True),
                                               ("https://api.openai.com/v1", False)])
def test_local_servers_are_asked_not_to_think(monkeypatch, url, thinking_off):
    bodies = []
    def open_request(request, **kwargs):
        bodies.append(json.loads(request.data))
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(response("fr"))}}]}).encode())
    monkeypatch.setattr("urllib.request.build_opener", lambda *args: SimpleNamespace(open=open_request))
    _request(Config(summary_base_url=url, summary_model="qwen3.5:4b"), "", '{"transcript":"bonjour"}')
    # qwen3.5 on Ollama thinks by default: 48.6 s and 8295 tokens instead of 6.8 s on a 4-minute meeting.
    assert (bodies[0].get("reasoning_effort") == "none") is thinking_off
    assert thinking_off or "reasoning_effort" not in bodies[0]  # OpenAI's non-reasoning models reject it


@pytest.mark.parametrize("language", ["fr", "en"])
def test_request_uses_spoken_language_and_localized_document_including_html(monkeypatch, language):
    messages = []
    def open_request(request, **kwargs):
        messages.extend(json.loads(request.data)["messages"])
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(response(language))}}]}).encode())
    monkeypatch.setattr("urllib.request.build_opener", lambda *args: SimpleNamespace(open=open_request))
    result = _request(config(), "", '{"transcript":"hello"}')
    assert "langue dominante des paroles" in messages[0]["content"]
    assert "jamais du titre" in messages[0]["content"]
    assert "fidèle en français" not in messages[0]["content"]
    assert result["language"] == language
    validate_minutes(result, set(), set())
    data = {"created_at": "2026-12-09T10:00:00+01:00", "meeting_date": None, "title": "Project review",
            "speakers": {}, "segments": []}
    text = minutes_text(data, result)
    html = minutes_html(text, result["labels"])
    assert result["labels"]["no_decisions"] in text and result["labels"]["no_actions"] in text
    assert '<h2 style=' in html and result["labels"]["actions"] + "</h2>" in html
    if language == "en":
        assert "Date not specified" in text and "No explicit actions." in text
        assert not any(word in text for word in ("Contexte", "précisée", "Décisions", "Actions à faire"))


def test_auto_language_policy_prevents_reusing_old_french_only_cache(monkeypatch):
    import hashlib
    data = {"title": "Réunion", "created_at": "2026-12-09T10:00:00+01:00", "speakers": {"a": {"name": "Alice"}},
            "segments": [{"id": "s1", "text": "We will ship next week.", "speaker": "a", "start": 0, "end": 4}]}
    old_payload = json.dumps({"date": data["created_at"], "title": data["title"], "participants": {"a": "Alice"},
                              "transcript": "[s1] 0.0s Alice: We will ship next week."}, ensure_ascii=False, sort_keys=True)
    cfg = config()
    signature = hashlib.sha256(json.dumps([1, cfg.summary_base_url, cfg.summary_model, old_payload], ensure_ascii=False).encode()).hexdigest()
    cache = {"entries": {signature: response("fr")}}
    requests = []
    def request(cfg, key, payload):
        requests.append(json.loads(payload))
        return response()
    monkeypatch.setattr("wisper.meetings.summary.minutes.generate_minutes._request", request)
    result = generate_minutes(data, cfg, "", threading.Event(), cache=cache)
    assert result["language"] == "en" and len(requests) == 1
    assert requests[0]["language_policy"] == "match_dominant_spoken_language"


def test_translation_requires_each_approval_preserves_source_and_bounds_requests(monkeypatch):
    text = ("Contexte\nLe projet sera livré vendredi.\n\n" * 500).strip()
    cfg, cancel, approvals, requests = config(), threading.Event(), [], []
    def request(config, key, instructions, payload):
        assert payload in approvals
        value = json.loads(payload)
        assert value["target_language"] == "English" and len(value["text"]) <= 12000
        assert "sans le résumer" in instructions
        requests.append(value["text"])
        return {"text": value["text"].replace("Contexte", "Context").replace("Le projet sera livré vendredi.", "The project will ship on Friday."),
                "language": "en", "labels": ENGLISH_LABELS}
    monkeypatch.setattr("wisper.meetings.summary.translation.translate_minutes._request_json", request)
    with pytest.raises(InterruptedError):
        translate_minutes(text, FRENCH_LABELS, "English", cfg, "", cancel, lambda value: None, lambda payload: False)
    assert not requests
    result = translate_minutes(text, FRENCH_LABELS, "English", cfg, "", cancel, lambda value: None,
                               lambda payload: approvals.append(payload) or True)
    assert len(requests) > 1 and len(requests) == len(approvals)
    assert result["source_text"] == text and result["text"].count("The project will ship on Friday.") == 500
    assert result["language"] == "en" and result["target"] == "English"


def test_translation_cancel_after_response_and_malformed_language_are_rejected(monkeypatch):
    cancel = threading.Event()
    def request(*args):
        cancel.set()
        return {"text": "Hello", "language": "en", "labels": ENGLISH_LABELS}
    monkeypatch.setattr("wisper.meetings.summary.translation.translate_minutes._request_json", request)
    with pytest.raises(InterruptedError):
        translate_minutes("Bonjour", None, "English", config(), "", cancel, lambda value: None, lambda payload: True)
    bad = response()
    bad["labels"] = {**ENGLISH_LABELS, "actions": "line\nbreak"}
    with pytest.raises(ValueError, match="libellés"):
        validate_minutes(bad, set(), set())
    monkeypatch.setattr("wisper.meetings.summary.request._request._request_json", lambda *args: {"summary": "Missing language"})
    with pytest.raises(ValueError, match="langue"):
        _request(config(), "", "text")


def test_translation_sections_preserve_paragraphs_and_bracketed_text():
    text = "[A note] " + "long paragraph " * 2000 + "\n\nActions\nOne | Alice | Friday\n"
    parts = list(_translation_parts(text))
    assert len(parts) > 1 and all(len(part) <= 12000 for part, _ in parts)
    assert "".join(part + separator for part, separator in parts) == text
    assert sum(part.count("[A note]") for part, _ in parts) == 1
    assert all(not part[-1].isspace() for part, _ in parts[:-1])


@pytest.mark.parametrize("field", ["language", "labels"])
def test_inconsistent_translation_sections_are_rejected(monkeypatch, field):
    responses = [{"text": "First", "language": "en", "labels": ENGLISH_LABELS},
                 {"text": "Second", "language": "en", "labels": ENGLISH_LABELS}]
    responses[1][field] = "fr" if field == "language" else {**ENGLISH_LABELS, "context": "Background"}
    monkeypatch.setattr("wisper.meetings.summary.translation.translate_minutes._request_json", lambda *args: responses.pop(0))
    with pytest.raises(ValueError, match="entre les sections"):
        translate_minutes("paragraph\n" * 1500, None, "English", config(), "", threading.Event(), lambda _: None, lambda _: True)

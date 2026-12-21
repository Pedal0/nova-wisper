"""OpenRouter free-model fallback: a free model that is gone or busy gives way to another free one."""
import io
import json
import urllib.error

import pytest

from wisper.shared.free_models import free_models
from wisper.shared.free_models.call_with_fallback import call_with_fallback
from wisper.shared.free_models.reset import reset

BASE = "https://openrouter.ai/api/v1"
CATALOG = {"data": [
    {"id": "big/model:free", "context_length": 1_000_000, "created": 2,
     "pricing": {"prompt": "0", "completion": "0"}, "architecture": {"output_modalities": ["text"]},
     "supported_parameters": ["temperature"], "top_provider": {"max_completion_tokens": 65536}},
    {"id": "mid/model:free", "context_length": 262_144, "created": 3,
     "pricing": {"prompt": "0", "completion": "0"}, "architecture": {"output_modalities": ["text"]},
     "supported_parameters": ["temperature", "response_format"], "top_provider": {"max_completion_tokens": 32768}},
    {"id": "~alias/latest:free", "context_length": 2_000_000, "created": 9,
     "pricing": {"prompt": "0", "completion": "0"}, "architecture": {"output_modalities": ["text"]},
     "supported_parameters": ["temperature"], "top_provider": {"max_completion_tokens": 65536}},
    {"id": "tool/only:free", "context_length": 5_000_000, "created": 9,
     "pricing": {"prompt": "0", "completion": "0"}, "architecture": {"output_modalities": ["text"]},
     "supported_parameters": [], "top_provider": {"max_completion_tokens": 65536}},
    {"id": "tiny/model:free", "context_length": 262_144, "created": 9,
     "pricing": {"prompt": "0", "completion": "0"}, "architecture": {"output_modalities": ["text"]},
     "supported_parameters": ["temperature"], "top_provider": {"max_completion_tokens": 8192}},
    {"id": "paid/model", "context_length": 9_000_000, "created": 9,
     "pricing": {"prompt": "0.000001", "completion": "0.000002"}, "architecture": {"output_modalities": ["text"]},
     "supported_parameters": ["temperature"], "top_provider": {"max_completion_tokens": 65536}},
]}


@pytest.fixture(autouse=True)
def catalog(monkeypatch):
    reset()
    requests = []

    class Response(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            return False

    def fake_open(request, timeout):
        requests.append(request)
        return Response(json.dumps(CATALOG).encode())
    monkeypatch.setattr(free_models, "open_api", fake_open)
    return requests


def http_error(code):
    return urllib.error.HTTPError(BASE + "/chat/completions", code, "error", {}, io.BytesIO(b"{}"))


def test_candidates_are_free_text_models_with_room_to_answer_largest_first(catalog):
    assert free_models.free_models(BASE) == ["big/model:free", "mid/model:free"]
    assert catalog[0].full_url == BASE + "/models"
    assert catalog[0].get_header("Authorization") is None  # the API key never goes to the catalog


def test_catalog_url_accepts_a_full_endpoint_and_is_cached(catalog):
    free_models.free_models(BASE + "/chat/completions")
    free_models.free_models(BASE)
    assert [r.full_url for r in catalog] == [BASE + "/models"]


@pytest.mark.parametrize("code", [404, 429, 502, 503])
def test_unavailable_or_busy_free_model_falls_back_and_is_remembered(code):
    calls = []
    def call(model):
        calls.append(model)
        if model in ("gone/model:free", "big/model:free"):
            raise http_error(code)
        return "minutes by " + model
    assert call_with_fallback(BASE, "gone/model:free", call) == ("minutes by mid/model:free", "mid/model:free")
    assert calls == ["gone/model:free", "big/model:free", "mid/model:free"]
    calls.clear()
    assert call_with_fallback(BASE, "gone/model:free", call)[1] == "mid/model:free"
    assert calls == ["mid/model:free"]  # the working fallback goes first next time


def test_status_attribute_from_wrapped_errors_counts_too():
    error = RuntimeError("API : erreur HTTP 404")
    error.status = 404
    def call(model):
        if model == "gone/model:free":
            raise error
        return model
    assert call_with_fallback(BASE, "gone/model:free", call)[1] == "big/model:free"


@pytest.mark.parametrize("base, model, code", [
    (BASE, "paid/model", 404),                       # never swaps a paid model for a free one
    ("https://api.openai.com/v1", "x:free", 404),    # OpenRouter only
    (BASE, "gone/model:free", 401),                  # a bad key is not an unavailable model
])
def test_other_failures_are_raised_unchanged(catalog, base, model, code):
    error = http_error(code)
    def call(_model):
        raise error
    with pytest.raises(urllib.error.HTTPError) as raised:
        call_with_fallback(base, model, call)
    assert raised.value is error and not catalog


def test_every_candidate_failing_raises_the_last_error():
    def call(model):
        raise http_error(429)
    with pytest.raises(urllib.error.HTTPError) as raised:
        call_with_fallback(BASE, "gone/model:free", call)
    assert raised.value.code == 429


def test_unreachable_catalog_raises_the_original_error(monkeypatch):
    def broken(request, timeout):
        raise urllib.error.URLError("offline")
    monkeypatch.setattr(free_models, "open_api", broken)
    error = http_error(404)
    def call(model):
        raise error
    with pytest.raises(urllib.error.HTTPError) as raised:
        call_with_fallback(BASE, "gone/model:free", call)
    assert raised.value is error


def _api(monkeypatch, replies):
    """Route open_api by URL: the catalog, then one scripted reply per chat request."""
    sent = []

    class Response(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            return False

    def fake_open(request, timeout):
        if request.full_url.endswith("/models"):
            return Response(json.dumps(CATALOG).encode())
        model = json.loads(request.data)["model"]
        sent.append((model, request.get_header("Authorization")))
        reply = replies[model]
        if isinstance(reply, int):
            raise http_error(reply)
        return Response(json.dumps({"choices": [{"message": {"content": reply}}]}).encode())
    monkeypatch.setattr(free_models, "open_api", fake_open)
    return fake_open, sent


def test_minutes_request_falls_back_to_a_free_model(monkeypatch):
    from types import SimpleNamespace
    from wisper.meetings.summary.request._request_json import _request_json
    fake_open, sent = _api(monkeypatch, {"gone/model:free": 404, "big/model:free": '{"summary": "ok"}'})
    monkeypatch.setattr("wisper.meetings.summary.request._request_json.open_api", fake_open)
    config = SimpleNamespace(summary_base_url=BASE, summary_model="gone/model:free", summary_timeout=30)
    assert _request_json(config, "secret", "instructions", "payload") == {"summary": "ok"}
    assert sent == [("gone/model:free", "Bearer secret"), ("big/model:free", "Bearer secret")]


def test_minutes_request_still_reports_http_errors(monkeypatch):
    from types import SimpleNamespace
    from wisper.meetings.summary.request._request_json import _request_json
    fake_open, _ = _api(monkeypatch, {"paid/model": 404})
    monkeypatch.setattr("wisper.meetings.summary.request._request_json.open_api", fake_open)
    config = SimpleNamespace(summary_base_url=BASE, summary_model="paid/model", summary_timeout=30)
    with pytest.raises(RuntimeError, match="HTTP 404"):
        _request_json(config, "secret", "instructions", "payload")


def test_launcher_falls_back_to_a_free_model(monkeypatch):
    from wisper.launcher import _call_llm as call_llm_module
    from wisper.launcher._call_llm import _call_llm
    fake_open, sent = _api(monkeypatch, {"gone/model:free": 429,
                                         "big/model:free": '[{"app_name": "Discord", "action": "open"}]'})
    monkeypatch.setattr(call_llm_module, "open_api", fake_open)
    commands = _call_llm("Nova ouvre Discord", ["Discord"],
                         {"base_url": BASE, "api_key": "k", "model": "gone/model:free"})
    assert commands == [{"app_name": "Discord", "action": "open"}]
    assert [model for model, _ in sent] == ["gone/model:free", "big/model:free"]

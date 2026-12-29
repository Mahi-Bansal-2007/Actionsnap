"""Contract tests for GeminiGemmaProvider (mocked client, no live network needed)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from actionsnap.services.ai.base import (
    AuthenticationError,
    InferenceCancelledError,
    MissingAPIKeyError,
    RateLimitError,
)
from actionsnap.services.ai.gemini_provider import GeminiGemmaProvider


class _FakeModels:
    def __init__(self, reply: str = '{"ok": true}', exc: Exception | None = None) -> None:
        self._reply = reply
        self._exc = exc
        self.calls: list[dict[str, object]] = []

    def generate_content(self, **kwargs: object) -> object:
        self.calls.append(kwargs)
        if self._exc is not None:
            raise self._exc
        return SimpleNamespace(text=self._reply)


def test_missing_api_key_raises() -> None:
    provider = GeminiGemmaProvider(api_key=None)
    with pytest.raises(MissingAPIKeyError):
        provider.analyze([b"img"], "English")


def test_analyze_passes_model_and_image_part() -> None:
    fake_models = _FakeModels(reply='{"readable": true}')
    fake_client = SimpleNamespace(models=fake_models)
    provider = GeminiGemmaProvider(
        api_key="test-key-1234567890",
        model="gemma-4-26b-a4b-it",
        client_factory=lambda _key: fake_client,
    )
    out = provider.analyze([b"fake-jpeg"], "Hindi")
    assert out == '{"readable": true}'
    assert len(fake_models.calls) == 1
    assert fake_models.calls[0]["model"] == "gemma-4-26b-a4b-it"


def test_cancelled_token_aborts_before_request() -> None:
    fake_models = _FakeModels()
    fake_client = SimpleNamespace(models=fake_models)
    provider = GeminiGemmaProvider(
        api_key="test-key-1234567890",
        client_factory=lambda _key: fake_client,
    )
    with pytest.raises(InferenceCancelledError):
        provider.analyze([b"fake"], "English", is_cancelled=lambda: True)
    assert fake_models.calls == []


def test_error_mapping_auth_and_rate_limit() -> None:
    auth_err = RuntimeError("401 API key not valid")
    auth_client = SimpleNamespace(models=_FakeModels(exc=auth_err))
    provider = GeminiGemmaProvider(
        api_key="bad-key-1234567890",
        client_factory=lambda _key: auth_client,
    )
    with pytest.raises(AuthenticationError):
        provider.analyze([b"fake"], "English")

    rl_err = RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded")
    rl_client = SimpleNamespace(models=_FakeModels(exc=rl_err))
    rl_provider = GeminiGemmaProvider(
        api_key="ok-key-1234567890",
        client_factory=lambda _key: rl_client,
    )
    with pytest.raises(RateLimitError):
        rl_provider.analyze([b"fake"], "English")


def test_default_model_is_cheapest_flash_lite() -> None:
    from actionsnap.models.settings import AppSettings, DEFAULT_GEMINI_MODEL

    assert DEFAULT_GEMINI_MODEL == "gemini-2.5-flash-lite"
    assert AppSettings().gemini_model == "gemini-2.5-flash-lite"
    provider = GeminiGemmaProvider(api_key="test-key-1234567890")
    assert provider.model == "gemini-2.5-flash-lite"


def test_vertex_express_key_enables_vertexai(monkeypatch: pytest.MonkeyPatch) -> None:
    import google.genai as genai_mod

    captured: dict[str, object] = {}

    def fake_client(**kwargs: object) -> object:
        captured.update(kwargs)
        return SimpleNamespace(models=_FakeModels(reply="OK"))

    monkeypatch.setattr(genai_mod, "Client", fake_client)
    provider = GeminiGemmaProvider(api_key="AQ.fake_vertex_express_key_12345")
    ok, _msg = provider.health_check()
    assert ok is True
    assert captured.get("vertexai") is True
    assert captured.get("api_key") == "AQ.fake_vertex_express_key_12345"
    assert "gemini-2.5-flash-lite" in provider.list_models()


def test_list_models_filters_and_strips_prefix() -> None:
    fake_items = [
        SimpleNamespace(name="models/gemini-2.5-flash-lite", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-2.5-pro", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemma-4-31b-it", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/text-embedding-004", supported_actions=["embedContent"]),
        SimpleNamespace(name="models/gemini-embedding-001", supported_actions=["embedContent"]),
    ]
    fake_models = SimpleNamespace(list=lambda: fake_items)
    fake_client = SimpleNamespace(models=fake_models)
    provider = GeminiGemmaProvider(
        api_key="test-key-1234567890",
        client_factory=lambda _key: fake_client,
    )
    found = provider.list_models()
    assert found == ["gemini-2.5-flash-lite", "gemini-2.5-pro", "gemma-4-31b-it"]


def test_health_check_success() -> None:
    fake_client = SimpleNamespace(models=_FakeModels(reply="OK"))
    provider = GeminiGemmaProvider(
        api_key="ok-key-1234567890",
        model="gemini-2.5-flash-lite",
        client_factory=lambda _key: fake_client,
    )
    ok, msg = provider.health_check()
    assert ok is True
    assert "gemini-2.5-flash-lite" in msg

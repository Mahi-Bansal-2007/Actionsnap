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


def test_health_check_success() -> None:
    fake_client = SimpleNamespace(models=_FakeModels(reply="OK"))
    provider = GeminiGemmaProvider(
        api_key="ok-key-1234567890",
        model="gemma-4-31b-it",
        client_factory=lambda _key: fake_client,
    )
    ok, msg = provider.health_check()
    assert ok is True
    assert "gemma-4-31b-it" in msg

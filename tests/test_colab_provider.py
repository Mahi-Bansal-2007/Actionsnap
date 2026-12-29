"""Contract tests for ColabGemmaProvider, InferenceRouter Colab default, and notebook validity."""

from __future__ import annotations

import base64
import json
from pathlib import Path

import httpx
import pytest

from actionsnap.models.settings import AppSettings
from actionsnap.services.ai.base import (
    AuthenticationError,
    InferenceCancelledError,
    MissingEndpointError,
    ModelNotFoundError,
    NetworkError,
)
from actionsnap.services.ai.colab_provider import ColabGemmaProvider
from actionsnap.services.ai.router import InferenceRouter


def test_colab_notebook_is_valid_ipynb() -> None:
    nb_path = Path(__file__).resolve().parent.parent / "colab" / "actionsnap_gemma4_colab.ipynb"
    assert nb_path.exists()
    data = json.loads(nb_path.read_text(encoding="utf-8"))
    assert data["nbformat"] == 4
    assert len(data["cells"]) >= 6
    code_cells = [c for c in data["cells"] if c["cell_type"] == "code"]
    combined_code = "\n".join("".join(c["source"]) for c in code_cells)
    assert "/health" in combined_code
    assert "/analyze" in combined_code
    assert "/repair" in combined_code
    assert "gemma4:e4b" in combined_code
    assert "cloudflared" in combined_code


def test_missing_and_invalid_url_raises() -> None:
    with pytest.raises(MissingEndpointError):
        ColabGemmaProvider(base_url="").analyze([b"jpg"], "English")

    with pytest.raises(MissingEndpointError):
        ColabGemmaProvider(base_url="not-a-url").analyze([b"jpg"], "English")


def test_colab_analyze_sends_base64_and_bearer_token() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(200, json={"text": '{"readable": true}', "model": "gemma4:e4b"})

    provider = ColabGemmaProvider(
        base_url="https://demo-tunnel.trycloudflare.com/",
        model="gemma4:e4b",
        access_token="as_secret_token",
        transport=httpx.MockTransport(handler),
    )
    out = provider.analyze([b"raw-jpeg-bytes"], "Hindi")
    assert out == '{"readable": true}'
    assert captured["url"] == "https://demo-tunnel.trycloudflare.com/analyze"
    assert captured["auth"] == "Bearer as_secret_token"
    body = captured["body"]
    assert isinstance(body, dict)
    assert body["images"] == [base64.b64encode(b"raw-jpeg-bytes").decode("ascii")]
    assert body["model"] == "gemma4:e4b"
    assert body["target_language"] == "Hindi"


def test_colab_health_check_and_error_mapping() -> None:
    def ok_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/health"
        return httpx.Response(
            200,
            json={"status": "ok", "default_model": "gemma4:e4b", "gpu": "Tesla T4, 15360 MiB"},
        )

    ok_provider = ColabGemmaProvider(
        base_url="https://demo.trycloudflare.com",
        transport=httpx.MockTransport(ok_handler),
    )
    ok, msg = ok_provider.health_check()
    assert ok is True
    assert "gemma4:e4b" in msg
    assert "Tesla T4" in msg

    # 401 -> AuthenticationError
    p_401 = ColabGemmaProvider(
        base_url="https://demo.trycloudflare.com",
        transport=httpx.MockTransport(lambda _r: httpx.Response(401, json={"detail": "bad token"})),
    )
    with pytest.raises(AuthenticationError):
        p_401.analyze([b"img"], "English")

    # 404 -> ModelNotFoundError
    p_404 = ColabGemmaProvider(
        base_url="https://demo.trycloudflare.com",
        transport=httpx.MockTransport(lambda _r: httpx.Response(404, json={"detail": "no model"})),
    )
    with pytest.raises(ModelNotFoundError):
        p_404.analyze([b"img"], "English")

    # 502 -> NetworkError (expired tunnel)
    p_502 = ColabGemmaProvider(
        base_url="https://demo.trycloudflare.com",
        transport=httpx.MockTransport(lambda _r: httpx.Response(502, text="Bad Gateway")),
    )
    with pytest.raises(NetworkError):
        p_502.analyze([b"img"], "English")


def test_colab_cancelled_before_call() -> None:
    called = False

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, json={"text": "{}"})

    provider = ColabGemmaProvider(
        base_url="https://demo.trycloudflare.com",
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(InferenceCancelledError):
        provider.analyze([b"img"], "English", is_cancelled=lambda: True)
    assert called is False


def test_router_defaults_to_colab_provider() -> None:
    settings = AppSettings(colab_base_url="https://demo.trycloudflare.com", colab_model="gemma4:12b")
    assert settings.active_provider == "colab"
    router = InferenceRouter(
        settings=settings,
        colab_token_getter=lambda: "as_tok",
    )
    provider = router.get_provider()
    assert isinstance(provider, ColabGemmaProvider)
    assert provider.base_url == "https://demo.trycloudflare.com"
    assert provider.model == "gemma4:12b"
    assert provider.access_token == "as_tok"

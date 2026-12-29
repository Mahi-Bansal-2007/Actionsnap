"""Google Colab Gemma 4 provider communicating with the Colab FastAPI backend over HTTPS."""

from __future__ import annotations

import base64
from collections.abc import Callable
import logging

import httpx

from actionsnap.services.ai.base import (
    AIProviderError,
    AuthenticationError,
    InferenceCancelledError,
    MissingEndpointError,
    ModelNotFoundError,
    NetworkError,
)
from actionsnap.services.ai.prompts import SYSTEM_PROMPT, build_repair_prompt

logger = logging.getLogger(__name__)


def normalize_base_url(url: str | None) -> str:
    """Trim whitespace and trailing slashes from the Colab tunnel URL."""
    cleaned = (url or "").strip().rstrip("/")
    return cleaned


def _map_http_error(exc: Exception, base_url: str, model: str) -> AIProviderError:
    """Convert httpx errors into clear, actionable messages for Colab users."""
    if isinstance(exc, httpx.TimeoutException):
        return NetworkError(
            "Your Google Colab server timed out. On a free T4 GPU, try a lighter model "
            "(such as gemma4:e4b or gemma4:e2b) or click Retry."
        )
    if isinstance(exc, httpx.ConnectError):
        return NetworkError(
            f"Could not connect to {base_url}. Make sure your Google Colab notebook is "
            "still running and paste the latest tunnel URL in Settings."
        )
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        detail = ""
        try:
            data = exc.response.json()
            if isinstance(data, dict) and data.get("detail"):
                detail = str(data["detail"])
        except Exception:
            detail = exc.response.text[:160].strip()

        if status in (401, 403):
            return AuthenticationError(
                "Access token was rejected by your Colab server. Copy the exact token "
                "from Step 5 of the Colab notebook into Settings."
            )
        if status == 404:
            return ModelNotFoundError(
                detail or f"Model '{model}' was not found on your Colab server."
            )
        if status in (502, 503, 504):
            return NetworkError(
                "The Colab tunnel is temporarily unavailable or expired (HTTP "
                f"{status}). Re-run Step 5 in Colab and update the URL in Settings."
            )
        return AIProviderError(
            f"Colab server returned HTTP {status}: {detail or 'unexpected error'}."
        )
    return AIProviderError(f"Colab request failed: {str(exc)[:220]}")


class ColabGemmaProvider:
    """Calls Gemma 4 hosted on a user's Google Colab notebook via HTTPS."""

    name = "colab"

    def __init__(
        self,
        base_url: str | None,
        model: str = "gemma4:e4b",
        access_token: str | None = None,
        timeout_seconds: float = 120.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = normalize_base_url(base_url)
        self.model = model.strip() or "gemma4:e4b"
        self.access_token = (access_token or "").strip()
        self.timeout_seconds = timeout_seconds
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    def _ensure_url(self) -> str:
        if not self.base_url:
            raise MissingEndpointError(
                "Paste your Google Colab Server URL in Settings (run colab/actionsnap_gemma4_colab.ipynb first)."
            )
        if not (self.base_url.startswith("http://") or self.base_url.startswith("https://")):
            raise MissingEndpointError(
                "Colab Server URL must start with https:// (for example https://xxxx.trycloudflare.com)."
            )
        return self.base_url

    def _make_client(self, timeout: float | None = None) -> httpx.Client:
        return httpx.Client(
            timeout=timeout or self.timeout_seconds,
            transport=self._transport,
            follow_redirects=True,
        )

    def analyze(
        self,
        images: list[bytes],
        target_language: str,
        system_prompt: str = SYSTEM_PROMPT,
        user_prompt: str = "",
        *,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> str:
        if not images:
            raise AIProviderError("No image provided for analysis.")
        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        url = self._ensure_url()
        encoded_images = [base64.b64encode(img).decode("ascii") for img in images]
        payload = {
            "images": encoded_images,
            "target_language": target_language,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt or f"Respond in {target_language}. Return valid JSON only.",
            "model": self.model,
        }

        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        try:
            with self._make_client() as client:
                resp = client.post(
                    f"{url}/analyze",
                    json=payload,
                    headers=self._headers(),
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            logger.warning("Colab analyze failed (url=%s, model=%s): %s", url, self.model, exc)
            raise _map_http_error(exc, url, self.model) from exc

        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        text = data.get("text") if isinstance(data, dict) else None
        if not text:
            raise AIProviderError("Colab Gemma 4 server returned an empty response.")
        return str(text)

    def repair_json(
        self,
        malformed_text: str,
        target_language: str,
        *,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> str:
        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        url = self._ensure_url()
        payload = {
            "malformed_text": malformed_text,
            "target_language": target_language,
            "prompt": build_repair_prompt(malformed_text, target_language),
            "model": self.model,
        }

        try:
            with self._make_client(timeout=min(self.timeout_seconds, 90.0)) as client:
                resp = client.post(
                    f"{url}/repair",
                    json=payload,
                    headers=self._headers(),
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            raise _map_http_error(exc, url, self.model) from exc

        text = data.get("text") if isinstance(data, dict) else None
        if not text:
            raise AIProviderError("Colab repair pass returned an empty response.")
        return str(text)

    def health_check(self) -> tuple[bool, str]:
        """Ping /health on the Colab server and report active GPU and model."""
        try:
            url = self._ensure_url()
        except MissingEndpointError as exc:
            return False, str(exc)

        try:
            with self._make_client(timeout=15.0) as client:
                resp = client.get(f"{url}/health", headers=self._headers())
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            return False, str(_map_http_error(exc, url, self.model))

        if isinstance(data, dict) and data.get("status") == "ok":
            gpu = data.get("gpu") or "Colab GPU"
            active_model = data.get("default_model") or self.model
            return True, f"Connected to {active_model} on {gpu}."
        return False, "Unexpected response from Colab /health endpoint."

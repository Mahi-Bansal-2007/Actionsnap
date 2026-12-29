"""Hosted Gemma 4 provider backed by the official google-genai SDK."""

from __future__ import annotations

from collections.abc import Callable
import logging

from actionsnap.services.ai.base import (
    AIProviderError,
    AuthenticationError,
    InferenceCancelledError,
    MissingAPIKeyError,
    ModelNotFoundError,
    NetworkError,
    RateLimitError,
)
from actionsnap.services.ai.prompts import SYSTEM_PROMPT, build_repair_prompt

logger = logging.getLogger(__name__)


def _map_genai_error(exc: Exception) -> AIProviderError:
    """Translate google-genai / httpx exceptions into clear user-facing errors."""
    msg = str(exc)
    lowered = msg.lower()
    status = getattr(exc, "code", None) or getattr(exc, "status_code", None)

    if status in (401, 403) or (
        "api key" in lowered
        and ("invalid" in lowered or "not valid" in lowered or "permission" in lowered)
    ):
        detail = msg.strip().replace("\n", " ")[:180]
        return AuthenticationError(
            f"API key rejected ({detail})" if detail else "Your API key was rejected. Please check it in Settings."
        )
    if status == 429 or "quota" in lowered or "rate limit" in lowered or "resource_exhausted" in lowered:
        return RateLimitError(
            "Gemini API rate limit or quota reached. Wait a moment and click Retry."
        )
    if status == 404 or "not found" in lowered and "model" in lowered:
        return ModelNotFoundError(
            f"The configured model was not found on the Gemini API ({msg[:140]})."
        )
    if any(
        token in lowered
        for token in ("connect", "timeout", "timed out", "network", "dns", "getaddrinfo", "offline")
    ):
        return NetworkError(
            "Could not reach Google Gemini API. Check your internet connection and retry."
        )
    return AIProviderError(f"Gemini API request failed: {msg[:240]}")


class GeminiGemmaProvider:
    """Calls Google AI Studio models (Gemini & Gemma) via the official google-genai SDK."""

    name = "gemini"

    def __init__(
        self,
        api_key: str | None,
        model: str = "gemini-2.5-flash-lite",
        timeout_seconds: float = 60.0,
        client_factory: Callable[[str], object] | None = None,
    ) -> None:
        self.api_key = (api_key or "").strip().strip('"').strip("'")
        self.model = model.strip() or "gemini-2.5-flash-lite"
        self.timeout_seconds = timeout_seconds
        self._client_factory = client_factory

    def _build_client(self) -> tuple[object, object]:
        if not self.api_key:
            raise MissingAPIKeyError(
                "Add your Google Gemini API key in Settings to start analyzing snaps."
            )
        from google import genai
        from google.genai import types

        if self._client_factory is not None:
            return self._client_factory(self.api_key), types

        timeout_ms = int(self.timeout_seconds * 1000)
        is_vertex_express = self.api_key.startswith("AQ.")
        client = genai.Client(
            vertexai=True if is_vertex_express else None,
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )
        return client, types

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

        client, types = self._build_client()
        contents: list[object] = [
            types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg")
            for img_bytes in images
        ]
        prompt = user_prompt or f"Respond in {target_language}. Return valid JSON only."
        contents.append(prompt)

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.2,
            response_mime_type="application/json",
        )

        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        try:
            response = client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            logger.warning("Gemini analyze failed (model=%s): %s", self.model, exc)
            raise _map_genai_error(exc) from exc

        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        text = getattr(response, "text", None)
        if not text:
            raise AIProviderError("Gemini API returned an empty response.")
        return text

    def repair_json(
        self,
        malformed_text: str,
        target_language: str,
        *,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> str:
        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        client, types = self._build_client()
        prompt = build_repair_prompt(malformed_text, target_language)
        config = types.GenerateContentConfig(
            temperature=0.0,
            response_mime_type="application/json",
        )
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
        except Exception as exc:
            raise _map_genai_error(exc) from exc

        text = getattr(response, "text", None)
        if not text:
            raise AIProviderError("Repair pass returned an empty response.")
        return text

    def list_models(self) -> list[str]:
        """Fetch generateContent-capable Gemini/Gemma models available on this key."""
        if not self.api_key:
            raise MissingAPIKeyError(
                "Add your Google AI Studio or Vertex AI API key in Settings first."
            )
        # Vertex AI Express Mode (AQ. keys) supports generateContent but not models.list()
        if self.api_key.startswith("AQ."):
            return [
                "gemini-2.5-flash-lite",
                "gemini-2.5-flash",
                "gemini-2.5-pro",
            ]
        client, _types = self._build_client()
        try:
            models: list[str] = []
            for item in client.models.list():
                raw_name = str(getattr(item, "name", "") or "")
                short_name = raw_name.removeprefix("models/").strip()
                if not short_name:
                    continue
                lowered = short_name.lower()
                if not (lowered.startswith("gemini-") or lowered.startswith("gemma-")):
                    continue
                if "embedding" in lowered or "aqa" in lowered or "tts" in lowered or "imagen" in lowered:
                    continue
                actions = getattr(item, "supported_actions", None)
                if actions and "generateContent" not in actions:
                    continue
                models.append(short_name)
            return sorted(set(models))
        except Exception as exc:
            raise _map_genai_error(exc) from exc

    def health_check(self) -> tuple[bool, str]:
        """Run a minimal ping against the configured Gemma 4 model."""
        if not self.api_key:
            return False, "Please enter a Gemini API key first."
        try:
            client, types = self._build_client()
            response = client.models.generate_content(
                model=self.model,
                contents="Reply with the single word OK.",
                config=types.GenerateContentConfig(temperature=0.0, max_output_tokens=16),
            )
            if getattr(response, "text", None):
                return True, f"Connected to {self.model} successfully."
            return False, f"Received an empty reply from {self.model}."
        except MissingAPIKeyError as exc:
            return False, str(exc)
        except Exception as exc:
            mapped = _map_genai_error(exc)
            return False, str(mapped)

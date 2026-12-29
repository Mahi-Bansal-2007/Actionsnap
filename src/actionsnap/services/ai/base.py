"""Provider abstraction and custom error types for Gemma 4 inference."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class AIProviderError(RuntimeError):
    """Base error for inference failures."""

    def __init__(self, message: str, *, error_code: str = "unknown") -> None:
        super().__init__(message)
        self.error_code = error_code


class MissingAPIKeyError(AIProviderError):
    def __init__(self, message: str = "No Gemini API key configured.") -> None:
        super().__init__(message, error_code="missing_api_key")


class MissingEndpointError(AIProviderError):
    def __init__(self, message: str = "No Google Colab server URL configured.") -> None:
        super().__init__(message, error_code="missing_endpoint")


class AuthenticationError(AIProviderError):
    def __init__(self, message: str = "Invalid Gemini API key.") -> None:
        super().__init__(message, error_code="auth_error")


class RateLimitError(AIProviderError):
    def __init__(
        self, message: str = "Rate limit reached. Please wait a moment and retry."
    ) -> None:
        super().__init__(message, error_code="rate_limit")


class NetworkError(AIProviderError):
    def __init__(
        self, message: str = "Could not reach the AI service. Check your internet connection."
    ) -> None:
        super().__init__(message, error_code="network_error")


class ModelNotFoundError(AIProviderError):
    def __init__(self, message: str = "Configured model was not found.") -> None:
        super().__init__(message, error_code="model_not_found")


class InferenceCancelledError(AIProviderError):
    def __init__(self, message: str = "Analysis cancelled.") -> None:
        super().__init__(message, error_code="cancelled")


class InferenceProvider(Protocol):
    """Protocol implemented by GeminiGemmaProvider and (Phase 2) OllamaGemmaProvider."""

    name: str

    def analyze(
        self,
        images: list[bytes],
        target_language: str,
        system_prompt: str,
        user_prompt: str,
        *,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> str:
        """Analyze one or more JPEG image payloads and return the raw model text."""
        ...

    def repair_json(
        self,
        malformed_text: str,
        target_language: str,
        *,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> str:
        """Run a lightweight text-only pass to fix malformed JSON into the required schema."""
        ...

    def health_check(self) -> tuple[bool, str]:
        """Verify credentials and model connectivity. Returns (ok, message)."""
        ...

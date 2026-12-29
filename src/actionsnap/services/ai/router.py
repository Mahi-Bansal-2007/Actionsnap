"""Routes analysis requests to the active AI provider (Colab or Gemini) with repair."""

from __future__ import annotations

from collections.abc import Callable
import logging

from actionsnap.models.settings import AppSettings
from actionsnap.models.snap import SnapAnalysis
from actionsnap.services.ai.base import InferenceCancelledError, InferenceProvider
from actionsnap.services.ai.colab_provider import ColabGemmaProvider
from actionsnap.services.ai.gemini_provider import GeminiGemmaProvider
from actionsnap.services.ai.parser import build_fallback_analysis, parse_snap_analysis
from actionsnap.services.ai.prompts import SYSTEM_PROMPT, build_analyze_user_prompt
from actionsnap.storage.credentials import get_colab_token, get_gemini_api_key

logger = logging.getLogger(__name__)


class InferenceRouter:
    """Selects provider, invokes Gemma 4, validates schema, and performs single-shot repair."""

    def __init__(
        self,
        settings: AppSettings,
        api_key_getter: Callable[[], str | None] = get_gemini_api_key,
        colab_token_getter: Callable[[], str | None] = get_colab_token,
        provider_override: InferenceProvider | None = None,
    ) -> None:
        self.settings = settings
        self._api_key_getter = api_key_getter
        self._colab_token_getter = colab_token_getter
        self._provider_override = provider_override

    def get_provider(self) -> InferenceProvider:
        if self._provider_override is not None:
            return self._provider_override

        if self.settings.active_provider == "gemini":
            return GeminiGemmaProvider(
                api_key=self._api_key_getter(),
                model=self.settings.gemini_model,
                timeout_seconds=self.settings.request_timeout_seconds,
            )

        return ColabGemmaProvider(
            base_url=self.settings.colab_base_url,
            model=self.settings.colab_model,
            access_token=self._colab_token_getter(),
            timeout_seconds=self.settings.request_timeout_seconds,
        )

    def analyze_images(
        self,
        images: list[bytes],
        target_language: str,
        *,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> tuple[SnapAnalysis, str]:
        """Run analysis and return (validated SnapAnalysis, provider_name)."""
        provider = self.get_provider()
        user_prompt = build_analyze_user_prompt(target_language, image_count=len(images))
        raw_text = provider.analyze(
            images=images,
            target_language=target_language,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            is_cancelled=is_cancelled,
        )

        if is_cancelled and is_cancelled():
            raise InferenceCancelledError()

        try:
            analysis = parse_snap_analysis(raw_text, target_language)
            return analysis, provider.name
        except ValueError as first_err:
            logger.info("Initial JSON parse failed (%s); running single-shot repair.", first_err)

        try:
            repaired_text = provider.repair_json(
                raw_text,
                target_language,
                is_cancelled=is_cancelled,
            )
            analysis = parse_snap_analysis(repaired_text, target_language)
            return analysis, provider.name
        except InferenceCancelledError:
            raise
        except Exception as repair_err:
            logger.warning("JSON repair failed (%s); using plain-text fallback.", repair_err)
            return build_fallback_analysis(raw_text, target_language), provider.name

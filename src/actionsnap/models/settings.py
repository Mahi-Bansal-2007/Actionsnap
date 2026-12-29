"""Application settings model and defaults."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ThemeMode = Literal["system", "light", "dark"]
ProviderKind = Literal["colab", "gemini", "ollama"]

DEFAULT_COLAB_MODELS: tuple[str, ...] = (
    "gemma4:e4b",
    "gemma4:e2b",
    "gemma4:12b",
    "gemma4:26b",
    "gemma4:31b",
)
DEFAULT_COLAB_MODEL = "gemma4:e4b"

# Google AI Studio (Paid / Free API) multimodal models ordered with cheapest first
GEMINI_MODEL_OPTIONS: tuple[tuple[str, str], ...] = (
    ("gemini-2.5-flash-lite", "gemini-2.5-flash-lite — Cheapest (Default)"),
    ("gemini-2.5-flash", "gemini-2.5-flash — Fast & Balanced"),
    ("gemini-2.5-pro", "gemini-2.5-pro — High Accuracy"),
    ("gemma-4-26b-a4b-it", "gemma-4-26b-a4b-it — Gemma 4 MoE"),
    ("gemma-4-31b-it", "gemma-4-31b-it — Gemma 4 Dense"),
)

DEFAULT_GEMINI_MODELS: tuple[str, ...] = tuple(model_id for model_id, _ in GEMINI_MODEL_OPTIONS)
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash-lite"


class AppSettings(BaseModel):
    """Non-sensitive user preferences stored in config.json."""

    default_language: str = "English"
    recent_languages: list[str] = Field(default_factory=list)
    active_provider: ProviderKind = "colab"
    colab_base_url: str = ""
    colab_model: str = DEFAULT_COLAB_MODEL
    gemini_model: str = DEFAULT_GEMINI_MODEL
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma4:latest"
    theme_mode: ThemeMode = "system"
    hotkey: str = "Ctrl+Shift+Space"
    save_thumbnails: bool = True
    show_redact_preview: bool = False
    request_timeout_seconds: float = Field(default=120.0, ge=10.0, le=300.0)
    pill_pos_x: int | None = None
    pill_pos_y: int | None = None

    def record_recent_language(self, language: str, max_recent: int = 5) -> None:
        cleaned = language.strip()
        if not cleaned:
            return
        updated = [cleaned] + [
            lang for lang in self.recent_languages if lang.lower() != cleaned.lower()
        ]
        self.recent_languages = updated[:max_recent]

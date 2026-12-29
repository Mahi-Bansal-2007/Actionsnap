"""Tests for AppSettings, ConfigStore, languages, and SnapAnalysis markdown export."""

from __future__ import annotations

from pathlib import Path

from actionsnap.core.languages import PINNED_LANGUAGES, filter_languages, get_language_entry
from actionsnap.models.settings import AppSettings
from actionsnap.models.snap import ChecklistItem, RiskItem, SnapAnalysis
from actionsnap.storage.config_store import ConfigStore


def test_pinned_languages_has_15_entries() -> None:
    assert len(PINNED_LANGUAGES) == 15
    assert get_language_entry("hindi") is not None
    assert get_language_entry("hindi").bcp47 == "hi-IN"
    matches = filter_languages("español")
    assert any(entry.name == "Spanish" for entry in matches)


def test_config_store_roundtrip_and_corrupt_recovery(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    store = ConfigStore(path=cfg_path)

    default = store.load()
    assert default.default_language == "English"

    default.default_language = "Spanish"
    default.theme_mode = "dark"
    default.record_recent_language("Spanish")
    default.record_recent_language("Hindi")
    store.save(default)

    reloaded = store.load()
    assert reloaded.default_language == "Spanish"
    assert reloaded.theme_mode == "dark"
    assert reloaded.recent_languages == ["Hindi", "Spanish"]

    # Corrupt file falls back gracefully
    cfg_path.write_text("{not-json", encoding="utf-8")
    recovered = store.load()
    assert recovered.default_language == "English"


def test_sensitive_category_disclaimer_and_markdown_export() -> None:
    analysis = SnapAnalysis(
        readable=True,
        category="medicine_health",
        title="Antibiotic Label Guide",
        language="English",
        what_it_says=["Take 1 pill every 12 hours with food."],
        what_to_watch_out_for=[
            RiskItem(
                title="Finish all pills",
                detail="Do not stop early even if you feel better.",
                severity="high",
                kind="warning",
                extracted_value="7 days",
            )
        ],
        what_to_do_next=[
            ChecklistItem(step="Set a morning and evening reminder.", is_urgent=True),
            ChecklistItem(step="Store bottle in a cool, dry place.", is_urgent=False),
        ],
    )
    assert analysis.disclaimer_needed is True
    assert "pharmacist" in (analysis.disclaimer_text or "").lower()

    md = analysis.to_markdown(checked_indices={0})
    assert "## Antibiotic Label Guide" in md
    assert "- [x] Set a morning and evening reminder." in md
    assert "- [ ] Store bottle in a cool, dry place." in md
    assert "[HIGH]" in md
    assert "7 days" in md

"""Tests for Gemma 4 JSON extraction, validation, repair routing, and fallback."""

from __future__ import annotations

import json

import pytest

from actionsnap.models.settings import AppSettings
from actionsnap.services.ai.parser import (
    build_fallback_analysis,
    extract_json_object,
    parse_snap_analysis,
    strip_code_fences,
)
from actionsnap.services.ai.router import InferenceRouter


SAMPLE_VALID = {
    "readable": True,
    "unreadable_reason": None,
    "category": "utility_bill",
    "title": "Electric Bill Past Due Notice",
    "language": "Spanish",
    "what_it_says": [
        "Your electric bill of $142.50 is overdue.",
        "Power may be turned off if not paid soon.",
    ],
    "what_to_watch_out_for": [
        {
            "title": "Disconnection Deadline",
            "detail": "Service may stop after Friday unless you pay or call.",
            "severity": "high",
            "kind": "deadline",
            "extracted_value": "Nov 14, 2026",
        },
        {
            "title": "Late Fee",
            "detail": "An extra fee is added after the due date.",
            "severity": "medium",
            "kind": "fee",
            "extracted_value": "$15.00",
        },
    ],
    "what_to_do_next": [
        {"step": "Pay $142.50 before Nov 14.", "is_urgent": True},
        {"step": "Call support to ask about a payment plan.", "is_urgent": False},
    ],
    "disclaimer_needed": False,
    "disclaimer_text": None,
}


def test_parse_valid_json() -> None:
    analysis = parse_snap_analysis(json.dumps(SAMPLE_VALID), "Spanish")
    assert analysis.readable is True
    assert analysis.category == "utility_bill"
    assert analysis.language == "Spanish"
    assert len(analysis.what_it_says) == 2
    assert len(analysis.what_to_watch_out_for) == 2
    assert analysis.what_to_watch_out_for[0].severity == "high"
    assert analysis.what_to_do_next[0].is_urgent is True


def test_parse_markdown_fenced_and_trailing_comma() -> None:
    fenced = """Here is the summary:
```json
{
  "readable": true,
  "category": "bank_finance",
  "title": "Overdraft Fee Alert",
  "language": "English",
  "what_it_says": ["Your checking account went below $0.",],
  "what_to_watch_out_for": [{"title": "Overdraft Fee", "detail": "Charged automatically.", "severity": "high", "kind": "fee", "extracted_value": "$35.00",},],
  "what_to_do_next": [{"step": "Deposit funds today.", "is_urgent": true,},],
}
```
Hope this helps!"""
    assert strip_code_fences(fenced).startswith("{")
    assert extract_json_object(fenced) is not None
    analysis = parse_snap_analysis(fenced, "English")
    assert analysis.category == "bank_finance"
    # Sensitive financial category automatically enforces disclaimer
    assert analysis.disclaimer_needed is True
    assert analysis.disclaimer_text is not None


def test_parse_unreadable_image_response() -> None:
    payload = {
        "readable": False,
        "unreadable_reason": "The photo is too blurry to read the pill bottle label.",
        "category": "medicine_health",
        "title": "Blurry Image",
        "language": "English",
        "what_it_says": [],
        "what_to_watch_out_for": [],
        "what_to_do_next": [],
        "disclaimer_needed": False,
    }
    analysis = parse_snap_analysis(json.dumps(payload), "English")
    assert analysis.readable is False
    assert "blurry" in (analysis.unreadable_reason or "").lower()


def test_parse_empty_raises() -> None:
    with pytest.raises(ValueError):
        parse_snap_analysis("   ", "English")


def test_fallback_analysis_preserves_lines() -> None:
    raw = "- Error 0x80070005 means access denied.\n- Try running as Administrator."
    fallback = build_fallback_analysis(raw, "English")
    assert fallback.readable is True
    assert len(fallback.what_it_says) == 2
    assert fallback.what_to_watch_out_for[0].severity == "low"


class _FakeRepairProvider:
    name = "fake"

    def __init__(self, first: str, repaired: str) -> None:
        self._first = first
        self._repaired = repaired
        self.repair_calls = 0

    def analyze(self, images, target_language, system_prompt, user_prompt, *, is_cancelled=None) -> str:
        return self._first

    def repair_json(self, malformed_text, target_language, *, is_cancelled=None) -> str:
        self.repair_calls += 1
        return self._repaired

    def health_check(self) -> tuple[bool, str]:
        return True, "ok"


def test_router_repairs_malformed_json_once() -> None:
    provider = _FakeRepairProvider(
        first="NOT VALID JSON AT ALL",
        repaired=json.dumps(SAMPLE_VALID),
    )
    router = InferenceRouter(settings=AppSettings(), provider_override=provider)
    analysis, provider_name = router.analyze_images([b"jpeg"], "Spanish")
    assert provider.repair_calls == 1
    assert provider_name == "fake"
    assert analysis.title == "Electric Bill Past Due Notice"


def test_router_falls_back_when_repair_fails() -> None:
    provider = _FakeRepairProvider(
        first="Line one\nLine two",
        repaired="still broken",
    )
    router = InferenceRouter(settings=AppSettings(), provider_override=provider)
    analysis, _ = router.analyze_images([b"jpeg"], "English")
    assert provider.repair_calls == 1
    assert analysis.title == "Summary (Unformatted Response)"
    assert "Line one" in analysis.what_it_says

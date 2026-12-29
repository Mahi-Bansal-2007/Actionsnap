"""Resilient JSON extraction, validation, and fallback parsing for Gemma 4 output."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from actionsnap.models.snap import (
    ChecklistItem,
    RiskItem,
    SnapAnalysis,
)

_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.IGNORECASE | re.DOTALL)
_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")

_VALID_CATEGORIES = frozenset(
    {
        "error_message",
        "rental_legal",
        "bank_finance",
        "medicine_health",
        "utility_bill",
        "other",
    }
)
_VALID_SEVERITIES = frozenset({"high", "medium", "low"})
_VALID_KINDS = frozenset({"fee", "penalty", "deadline", "risk_clause", "warning", "other"})


def strip_code_fences(raw_text: str) -> str:
    """Remove surrounding markdown code fences if present."""
    match = _CODE_FENCE_RE.search(raw_text)
    if match:
        return match.group(1).strip()
    return raw_text.strip()


def extract_json_object(raw_text: str) -> str | None:
    """Extract the outermost balanced JSON object from raw model text."""
    cleaned = strip_code_fences(raw_text)
    start = cleaned.find("{")
    if start == -1:
        return None

    depth = 0
    in_string = False
    escape = False
    for idx in range(start, len(cleaned)):
        ch = cleaned[idx]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return cleaned[start : idx + 1]
    return cleaned[start:]


def _coerce_analysis_dict(data: dict[str, Any], target_language: str) -> dict[str, Any]:
    """Normalize minor model deviations before strict Pydantic validation."""
    result: dict[str, Any] = dict(data)
    result.setdefault("language", target_language)
    if not result.get("language"):
        result["language"] = target_language

    category = str(result.get("category", "other")).strip().lower()
    result["category"] = category if category in _VALID_CATEGORIES else "other"

    title = result.get("title")
    result["title"] = str(title).strip() if title else "Snap Summary"

    raw_says = result.get("what_it_says")
    if isinstance(raw_says, str):
        result["what_it_says"] = [raw_says.strip()] if raw_says.strip() else []
    elif isinstance(raw_says, list):
        result["what_it_says"] = [str(item).strip() for item in raw_says if str(item).strip()]
    else:
        result["what_it_says"] = []

    raw_risks = result.get("what_to_watch_out_for")
    normalized_risks: list[dict[str, Any]] = []
    if isinstance(raw_risks, list):
        for item in raw_risks:
            if isinstance(item, str) and item.strip():
                normalized_risks.append(
                    {
                        "title": item.strip(),
                        "detail": "",
                        "severity": "medium",
                        "kind": "warning",
                        "extracted_value": None,
                    }
                )
            elif isinstance(item, dict) and str(item.get("title", "")).strip():
                severity = str(item.get("severity", "medium")).strip().lower()
                kind = str(item.get("kind", "warning")).strip().lower()
                val = item.get("extracted_value")
                normalized_risks.append(
                    {
                        "title": str(item["title"]).strip(),
                        "detail": str(item.get("detail") or "").strip(),
                        "severity": severity if severity in _VALID_SEVERITIES else "medium",
                        "kind": kind if kind in _VALID_KINDS else "warning",
                        "extracted_value": str(val).strip() if val is not None and str(val).strip() else None,
                    }
                )
    result["what_to_watch_out_for"] = normalized_risks

    raw_steps = result.get("what_to_do_next")
    normalized_steps: list[dict[str, Any]] = []
    if isinstance(raw_steps, list):
        for item in raw_steps:
            if isinstance(item, str) and item.strip():
                normalized_steps.append({"step": item.strip(), "is_urgent": False})
            elif isinstance(item, dict):
                step_text = str(item.get("step") or item.get("action") or "").strip()
                if step_text:
                    normalized_steps.append(
                        {"step": step_text, "is_urgent": bool(item.get("is_urgent", False))}
                    )
    result["what_to_do_next"] = normalized_steps
    return result


def parse_snap_analysis(raw_text: str, target_language: str) -> SnapAnalysis:
    """Parse raw model text into a validated SnapAnalysis. Raises ValueError if unparseable."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Model returned an empty response.")

    json_str = extract_json_object(raw_text)
    if not json_str:
        raise ValueError("No JSON object found in model output.")

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError:
        sanitized = _TRAILING_COMMA_RE.sub(r"\1", json_str)
        parsed = json.loads(sanitized)

    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object from model output.")

    coerced = _coerce_analysis_dict(parsed, target_language)
    try:
        return SnapAnalysis.model_validate(coerced)
    except ValidationError as exc:
        raise ValueError(f"Model JSON did not match schema: {exc}") from exc


def build_fallback_analysis(raw_text: str, target_language: str) -> SnapAnalysis:
    """Graceful fallback when both direct parsing and JSON repair fail."""
    cleaned = strip_code_fences(raw_text).strip()
    paragraphs = [line.strip("-• ").strip() for line in cleaned.splitlines() if line.strip()]
    bullets = paragraphs[:5] if paragraphs else ["We received a response, but could not format it cleanly."]

    return SnapAnalysis(
        readable=True,
        category="other",
        title="Summary (Unformatted Response)",
        language=target_language,
        what_it_says=bullets,
        what_to_watch_out_for=[
            RiskItem(
                title="Formatting fallback",
                detail="The AI response could not be parsed into structured cards, so the plain text is shown above.",
                severity="low",
                kind="warning",
            )
        ],
        what_to_do_next=[
            ChecklistItem(step="Review the summary above carefully.", is_urgent=False),
            ChecklistItem(step="Try clicking Re-analyze for a structured breakdown.", is_urgent=False),
        ],
        disclaimer_needed=False,
    )

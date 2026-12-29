"""Domain models for ActionSnap."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

Severity = Literal["high", "medium", "low"]
RiskKind = Literal["fee", "penalty", "deadline", "risk_clause", "warning", "other"]
SnapCategory = Literal[
    "error_message",
    "rental_legal",
    "bank_finance",
    "medicine_health",
    "utility_bill",
    "other",
]

CATEGORY_LABELS: dict[str, str] = {
    "error_message": "Tech Error",
    "rental_legal": "Lease & Legal",
    "bank_finance": "Bank & Finance",
    "medicine_health": "Health & Meds",
    "utility_bill": "Utility Bill",
    "other": "General",
}

SENSITIVE_CATEGORIES: frozenset[str] = frozenset(
    {"rental_legal", "bank_finance", "medicine_health"}
)

DEFAULT_DISCLAIMERS: dict[str, str] = {
    "medicine_health": (
        "Informational summary only — verify dosages and warnings with your doctor or pharmacist."
    ),
    "rental_legal": (
        "Informational summary only — not legal advice. Consider consulting a qualified attorney or tenant aid office."
    ),
    "bank_finance": (
        "Informational summary only — confirm exact amounts, dates, and terms directly with your bank or provider."
    ),
}


class RiskItem(BaseModel):
    """A single fee, penalty, deadline, risky clause, or warning."""

    title: str = Field(..., min_length=1)
    detail: str = Field(default="")
    severity: Severity = "medium"
    kind: RiskKind = "warning"
    extracted_value: str | None = None


class ChecklistItem(BaseModel):
    """A single actionable step rendered as an interactive checkbox."""

    step: str = Field(..., min_length=1)
    is_urgent: bool = False


class FollowUpTurn(BaseModel):
    """A single contextual Q&A turn attached to a snap."""

    question: str
    answer: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SnapAnalysis(BaseModel):
    """Validated 3-part structured output returned by Gemma 4."""

    readable: bool = True
    unreadable_reason: str | None = None
    category: SnapCategory = "other"
    title: str = "Snap Summary"
    language: str = "English"
    what_it_says: list[str] = Field(default_factory=list)
    what_to_watch_out_for: list[RiskItem] = Field(default_factory=list)
    what_to_do_next: list[ChecklistItem] = Field(default_factory=list)
    disclaimer_needed: bool = False
    disclaimer_text: str | None = None

    def model_post_init(self, __context: object) -> None:
        if self.readable and self.category in SENSITIVE_CATEGORIES:
            self.disclaimer_needed = True
            if not self.disclaimer_text:
                self.disclaimer_text = DEFAULT_DISCLAIMERS.get(self.category)

    def to_markdown(self, checked_indices: set[int] | None = None) -> str:
        """Export the analysis as clean, readable Markdown."""
        checked = checked_indices or set()
        lines: list[str] = [f"## {self.title}"]
        category_label = CATEGORY_LABELS.get(self.category, "General")
        lines.append(f"*{category_label} • {self.language}*")
        lines.append("")

        if not self.readable:
            lines.append(
                self.unreadable_reason
                or "Could not clearly read this image. Please try capturing a clearer view."
            )
            return "\n".join(lines)

        if self.disclaimer_needed and self.disclaimer_text:
            lines.append(f"> **Note:** {self.disclaimer_text}")
            lines.append("")

        lines.append("### What it says")
        for bullet in self.what_it_says:
            lines.append(f"- {bullet}")
        lines.append("")

        if self.what_to_watch_out_for:
            lines.append("### What to watch out for")
            for item in self.what_to_watch_out_for:
                badge = f"[{item.severity.upper()}]"
                val = f" ({item.extracted_value})" if item.extracted_value else ""
                detail = f" — {item.detail}" if item.detail else ""
                lines.append(f"- {badge} **{item.title}**{val}{detail}")
            lines.append("")

        if self.what_to_do_next:
            lines.append("### What to do next")
            for idx, item in enumerate(self.what_to_do_next):
                mark = "x" if idx in checked else " "
                urgent = " *(urgent)*" if item.is_urgent else ""
                lines.append(f"- [{mark}] {item.step}{urgent}")

        return "\n".join(lines).strip()


class SnapRecord(BaseModel):
    """In-memory representation of a completed snap analysis session."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    provider: str = "gemini"
    analysis: SnapAnalysis
    checked_steps: set[int] = Field(default_factory=set)
    source_label: str = "Screen Snip"

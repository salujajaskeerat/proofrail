"""Typed contracts shared by the workflow, tools, API, and audit log."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class FrozenModel(BaseModel):
    """Immutable value object used at orchestration boundaries."""

    model_config = ConfigDict(frozen=True)


class Interpretation(StrEnum):
    """Human-approved reading of the Section 4.2(a)(ii) catch-up condition."""

    ECONOMIC_INTENT = "economic_intent"
    LITERAL_TEXT = "literal_text"


class RunStatus(StrEnum):
    """Externally visible lifecycle of a workflow run."""

    REVIEW_REQUIRED = "review_required"
    COMPLETED = "completed"
    FAILED = "failed"


class CaseFacts(FrozenModel):
    """Synthetic transaction facts applied to the real filed agreement."""

    limited_partner: str = "Demonstration LP"
    unreturned_capital: Decimal = Decimal("1000000.00")
    prior_lp_distributions: Decimal = Decimal("0.00")
    prior_gp_distributions: Decimal = Decimal("0.00")
    distributable_cash: Decimal = Decimal("3000000.00")


class WaterfallTerms(FrozenModel):
    """Structured terms extracted from Article IV, Section 4.2(a)."""

    preferred_return_rate: Decimal = Decimal("0.10")
    tier_one_lp_rate: Decimal = Decimal("0.865")
    tier_one_gp_rate: Decimal = Decimal("0.135")
    tier_two_lp_rate: Decimal = Decimal("0.835")
    tier_two_gp_rate: Decimal = Decimal("0.165")
    carried_interest_rate: Decimal = Decimal("0.15")
    residual_lp_rate: Decimal = Decimal("0.85")
    residual_gp_rate: Decimal = Decimal("0.15")


class SourceReference(FrozenModel):
    """Human-readable pointer back to the governing source."""

    document: str
    section: str
    filing_url: str
    pdf_page: int


class ExtractedTerms(FrozenModel):
    """Output of the contract-reading tool, including its unresolved ambiguity."""

    terms: WaterfallTerms
    source: SourceReference
    confidence: Decimal = Field(ge=0, le=1)
    ambiguity: str
    candidate_interpretations: tuple[Interpretation, Interpretation]


class AllocationLine(FrozenModel):
    """One reproducible tier in a distribution waterfall."""

    tier: str
    source_section: str
    gross_distribution: Decimal
    limited_partner: Decimal
    general_partner: Decimal
    rule: str


class CheckResult(FrozenModel):
    """A machine-verifiable postcondition."""

    name: str
    passed: bool
    detail: str


class WaterfallResult(FrozenModel):
    """Exact calculation output and its reconciliation evidence."""

    interpretation: Interpretation
    lines: tuple[AllocationLine, ...]
    limited_partner_total: Decimal
    general_partner_total: Decimal
    total_distributed: Decimal
    checks: tuple[CheckResult, ...]


class AuditEvent(FrozenModel):
    """Append-only, hash-linked record of a workflow decision or tool call."""

    run_id: str
    sequence: int
    event_type: str
    payload: dict[str, Any]
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    previous_hash: str
    event_hash: str


class RunView(FrozenModel):
    """Read model returned to the frontend."""

    run_id: str
    status: RunStatus
    events: tuple[AuditEvent, ...]
    audit_verified: bool


class CreateRunRequest(FrozenModel):
    """Controls the visible failure path in the demonstration."""

    simulate_transient_failure: bool = True


class ApprovalRequest(FrozenModel):
    """Accountable decision required before deterministic execution."""

    interpretation: Interpretation
    reviewed_by: str = Field(min_length=2, max_length=120)
    decision_note: str = Field(min_length=4, max_length=500)


EventPayload = dict[str, Any]
ToolOutcome = Literal["success", "retryable_failure"]

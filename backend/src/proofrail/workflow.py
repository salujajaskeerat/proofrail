"""Explicit orchestration policy for the contract-to-distribution workflow."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any
from uuid import uuid4

from proofrail.models import (
    ApprovalRequest,
    CaseFacts,
    RunStatus,
    RunView,
)
from proofrail.store import EventStore
from proofrail.tools import ContractExtractor, RetryableToolError
from proofrail.waterfall import calculate_distribution


class WorkflowConflictError(RuntimeError):
    """The requested transition is invalid for the run's current state."""


class ProofRailWorkflow:
    """Coordinate tools with bounded retries, a review gate, and exact execution."""

    def __init__(
        self,
        store: EventStore,
        extractor_factory: Callable[[bool], ContractExtractor],
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self._store = store
        self._extractor_factory = extractor_factory
        self._sleeper = sleeper

    def create_run(self, *, simulate_transient_failure: bool) -> RunView:
        """Read the contract and stop before the first consequential decision."""

        run_id = str(uuid4())
        facts = CaseFacts()
        self._store.append(
            run_id,
            "case_opened",
            {
                "case": "Klondike §4.2 distribution demonstration",
                "facts": facts.model_dump(mode="json"),
                "facts_are_synthetic": True,
            },
        )
        extractor = self._extractor_factory(simulate_transient_failure)
        extracted = None
        for attempt in range(1, 3):
            self._store.append(
                run_id,
                "tool_started",
                {"tool": extractor.name, "version": extractor.version, "attempt": attempt},
            )
            try:
                extracted = extractor.extract()
                break
            except RetryableToolError as error:
                self._store.append(
                    run_id,
                    "tool_retry_scheduled",
                    {
                        "tool": extractor.name,
                        "attempt": attempt,
                        "reason": str(error),
                        "backoff_ms": 250,
                    },
                )
                if attempt == 2:
                    self._store.append(run_id, "run_failed", {"reason": "retry budget exhausted"})
                    return self.view(run_id)
                self._sleeper(0.25)

        if extracted is None:  # Defensive: the loop either extracts or returns after failure.
            raise AssertionError("Extractor finished without an outcome")
        self._store.append(run_id, "terms_extracted", extracted.model_dump(mode="json"))
        self._store.append(
            run_id,
            "review_required",
            {
                "reason": extracted.ambiguity,
                "choices": [choice.value for choice in extracted.candidate_interpretations],
            },
        )
        return self.view(run_id)

    def approve(self, run_id: str, approval: ApprovalRequest) -> RunView:
        """Record accountability, execute the calculator, and reconcile the result."""

        events = self._store.events(run_id)
        if not events:
            raise KeyError(run_id)
        if events[-1].event_type != "review_required":
            raise WorkflowConflictError("Only a run awaiting review can be approved")

        extracted_payload = next(
            event.payload for event in events if event.event_type == "terms_extracted"
        )
        from proofrail.models import ExtractedTerms  # Avoid a circular type-only import.

        extracted = ExtractedTerms.model_validate(extracted_payload)
        self._store.append(run_id, "review_approved", approval.model_dump(mode="json"))
        result = calculate_distribution(CaseFacts(), extracted.terms, approval.interpretation)
        self._store.append(run_id, "calculation_completed", result.model_dump(mode="json"))

        failed_checks = [check.name for check in result.checks if not check.passed]
        if failed_checks:
            self._store.append(run_id, "run_failed", {"failed_checks": failed_checks})
        else:
            self._store.append(
                run_id,
                "reconciliation_passed",
                {"checks": [check.model_dump(mode="json") for check in result.checks]},
            )
            self._store.append(
                run_id,
                "run_completed",
                {"evidence": "all reconciliation checks passed"},
            )
        return self.view(run_id)

    def view(self, run_id: str) -> RunView:
        """Build status entirely from the append-only event history."""

        events = self._store.events(run_id)
        if not events:
            raise KeyError(run_id)
        last_type = events[-1].event_type
        status = {
            "review_required": RunStatus.REVIEW_REQUIRED,
            "run_completed": RunStatus.COMPLETED,
            "run_failed": RunStatus.FAILED,
        }.get(last_type, RunStatus.FAILED)
        return RunView(
            run_id=run_id,
            status=status,
            events=events,
            audit_verified=self._store.verify(events),
        )

    def replay(self, run_id: str) -> dict[str, Any]:
        """Verify and summarize a run without invoking any external tool again."""

        view = self.view(run_id)
        calculation = next(
            (event.payload for event in view.events if event.event_type == "calculation_completed"),
            None,
        )
        return {
            "run_id": run_id,
            "audit_verified": view.audit_verified,
            "events_replayed": len(view.events),
            "calculation": calculation,
            "external_tools_invoked": 0,
        }

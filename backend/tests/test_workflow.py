from pathlib import Path

import pytest

from proofrail.models import ApprovalRequest, Interpretation, RunStatus
from proofrail.store import EventStore
from proofrail.tools import FiledContractExtractor
from proofrail.workflow import ProofRailWorkflow, WorkflowConflictError


@pytest.fixture
def workflow(tmp_path: Path) -> ProofRailWorkflow:
    return ProofRailWorkflow(
        EventStore(tmp_path / "events.db"),
        extractor_factory=lambda fail: FiledContractExtractor(fail_first_attempt=fail),
        sleeper=lambda _seconds: None,
    )


def test_run_retries_then_pauses_for_review(workflow: ProofRailWorkflow) -> None:
    run = workflow.create_run(simulate_transient_failure=True)

    assert run.status is RunStatus.REVIEW_REQUIRED
    assert run.audit_verified
    assert [event.event_type for event in run.events] == [
        "case_opened",
        "tool_started",
        "tool_retry_scheduled",
        "tool_started",
        "terms_extracted",
        "review_required",
    ]


def test_approval_executes_reconciles_and_replays_without_tools(
    workflow: ProofRailWorkflow,
) -> None:
    pending = workflow.create_run(simulate_transient_failure=False)
    completed = workflow.approve(
        pending.run_id,
        ApprovalRequest(
            interpretation=Interpretation.ECONOMIC_INTENT,
            reviewed_by="Jaskeerat Singh Saluja",
            decision_note="Apply the cumulative 15% economic interpretation for this demo.",
        ),
    )

    assert completed.status is RunStatus.COMPLETED
    assert completed.audit_verified
    replay = workflow.replay(pending.run_id)
    assert replay["audit_verified"] is True
    assert replay["external_tools_invoked"] == 0
    assert replay["calculation"]["general_partner_total"] == "450000.00"


def test_completed_run_cannot_be_approved_twice(workflow: ProofRailWorkflow) -> None:
    run = workflow.create_run(simulate_transient_failure=False)
    approval = ApprovalRequest(
        interpretation=Interpretation.ECONOMIC_INTENT,
        reviewed_by="Reviewer",
        decision_note="Reviewed against the filed contract.",
    )
    workflow.approve(run.run_id, approval)

    with pytest.raises(WorkflowConflictError):
        workflow.approve(run.run_id, approval)

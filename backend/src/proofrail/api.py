"""FastAPI transport for the ProofRail demonstration workflow."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from proofrail.models import ApprovalRequest, CreateRunRequest, RunView
from proofrail.store import EventStore
from proofrail.tools import FiledContractExtractor
from proofrail.workflow import ProofRailWorkflow, WorkflowConflictError


def _build_workflow() -> ProofRailWorkflow:
    database_path = Path(os.getenv("PROOFRAIL_DB_PATH", "proofrail.db"))
    return ProofRailWorkflow(
        store=EventStore(database_path),
        extractor_factory=lambda fail_first: FiledContractExtractor(fail_first_attempt=fail_first),
    )


app = FastAPI(
    title="ProofRail API",
    version="0.1.0",
    description="Auditable orchestration for a filed private-fund distribution workflow.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.state.workflow = _build_workflow()


async def workflow(request: Request) -> ProofRailWorkflow:
    return request.app.state.workflow  # type: ignore[no-any-return]


Workflow = Annotated[ProofRailWorkflow, Depends(workflow)]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/runs", response_model=RunView, status_code=status.HTTP_201_CREATED)
async def create_run(body: CreateRunRequest, service: Workflow) -> RunView:
    return service.create_run(simulate_transient_failure=body.simulate_transient_failure)


@app.get("/api/v1/runs/{run_id}", response_model=RunView)
async def get_run(run_id: str, service: Workflow) -> RunView:
    try:
        return service.view(run_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Run not found") from error


@app.post("/api/v1/runs/{run_id}/approve", response_model=RunView)
async def approve_run(run_id: str, body: ApprovalRequest, service: Workflow) -> RunView:
    try:
        return service.approve(run_id, body)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Run not found") from error
    except WorkflowConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@app.post("/api/v1/runs/{run_id}/replay")
async def replay_run(run_id: str, service: Workflow) -> dict[str, Any]:
    try:
        return service.replay(run_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Run not found") from error

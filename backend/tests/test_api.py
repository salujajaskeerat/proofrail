from pathlib import Path

import httpx
import pytest

from proofrail.api import app
from proofrail.store import EventStore
from proofrail.tools import FiledContractExtractor
from proofrail.workflow import ProofRailWorkflow


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_api_end_to_end(tmp_path: Path) -> None:
    app.state.workflow = ProofRailWorkflow(
        EventStore(tmp_path / "api.db"),
        extractor_factory=lambda fail: FiledContractExtractor(fail_first_attempt=fail),
        sleeper=lambda _seconds: None,
    )
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        created = (
            await client.post(
                "/api/v1/runs", json={"simulate_transient_failure": True}
            )
        ).json()
        assert created["status"] == "review_required"

        completed = (
            await client.post(
                f"/api/v1/runs/{created['run_id']}/approve",
                json={
                    "interpretation": "economic_intent",
                    "reviewed_by": "Jaskeerat Singh Saluja",
                    "decision_note": "Apply the cumulative economic interpretation.",
                },
            )
        ).json()
        assert completed["status"] == "completed"
        assert completed["audit_verified"] is True

        replay = (await client.post(f"/api/v1/runs/{created['run_id']}/replay")).json()
        assert replay["external_tools_invoked"] == 0

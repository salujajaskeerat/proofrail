# ProofRail

> An AI can read the contract. It cannot approve its own ambiguity or move a dollar without deterministic checks.

![An auditable distribution workflow passing through a review gate into a balanced ledger](./public/proofrail-social.png)

ProofRail is a compact, auditable workflow for a private-fund distribution. It coordinates contract extraction, bounded retry, human review, exact waterfall arithmetic, reconciliation, and offline replay.

The demonstration is grounded in a real document: the SEC-filed [Limited Partnership Agreement of Klondike Royalties II, LP](https://www.sec.gov/Archives/edgar/data/2028792/000202879224000001/ppm.pdf), Article IV, Section 4.2(a). The transaction facts are synthetic and clearly separated from the governing terms.

## The problem

High-stakes agents do more than answer questions. They read documents, invoke tools, resolve data, and initiate consequential calculations. A plausible final number is not enough. An operator needs to know:

- which source provision produced each term;
- where the workflow retried or changed course;
- which ambiguity a person approved;
- whether exact postconditions passed; and
- whether the run can be reproduced without calling the model again.

ProofRail treats the language model as an **untrusted proposer** and the orchestrator as the policy boundary.

```text
Filed agreement
      │
      ▼
Contract extractor ── transient failure ── bounded retry
      │
      ▼
Evidence validator ── ambiguous catch-up test
      │
      ▼
Human approval gate
      │
      ▼
Decimal waterfall calculator
      │
      ▼
Reconciliation ── hash-linked audit log ── offline replay
```

![Animated workflow from contract extraction through human review to deterministic proof](./public/proofrail-workflow.gif)

## Skills demonstrated

- **AI workflow engineering:** typed tool contracts, bounded retries, human-in-the-loop routing, and offline replay.
- **Python backend:** FastAPI, Pydantic contracts, `Decimal` financial arithmetic, SQLite, SHA-256 audit chaining, and pytest.
- **TypeScript frontend:** React state modelling, accessible approval controls, a responsive case-review interface, and a zero-setup demo transport.
- **Product engineering:** a real public source, explicit modelling boundaries, reproducible assets, clear documentation, and end-to-end verification.

## The case

The filed agreement specifies three distribution tiers:

| Tier | Structured rule | Source |
| --- | --- | --- |
| Preferred return | 86.5% LP / 13.5% GP until the LP has received unreturned capital plus 10% | §4.2(a)(i) |
| GP catch-up | 83.5% LP / 16.5% GP until an approved 15% test is met | §4.2(a)(ii) |
| Residual | 85% LP / 15% GP thereafter | §4.2(a)(iii) |

The demonstration applies those published terms to this synthetic first-distribution event:

```text
Unreturned LP capital       $1,000,000.00
Prior LP distributions              $0.00
Prior GP distributions              $0.00
Distributable cash           $3,000,000.00
```

### A consequential ambiguity

The catch-up sentence can be read in two ways: test the GP's tier-two distributions alone, or test cumulative GP economics across tiers one and two. ProofRail does not hide that interpretation inside a prompt. It pauses and presents both consequences to a reviewer.

With the cumulative economic interpretation approved, the exact result is:

| Tier | LP | GP | Gross |
| --- | ---: | ---: | ---: |
| Preferred return | $1,100,000.00 | $171,676.30 | $1,271,676.30 |
| GP catch-up | $1,061,849.74 | $209,826.59 | $1,271,676.33 |
| Residual | $388,150.26 | $68,497.11 | $456,647.37 |
| **Total** | **$2,550,000.00** | **$450,000.00** | **$3,000,000.00** |

This is an engineering demonstration, not a legal interpretation, investment recommendation, or representation of an actual Klondike transaction.

## What the MVP proves

- **Typed tool boundaries:** the extractor must return structured terms, a source location, confidence, and unresolved ambiguity.
- **Explicit orchestration:** a small state machine—not an LLM—owns transitions, retry budget, and approval policy.
- **Exact arithmetic:** Python `Decimal` and a disclosed cent-rounding convention prevent binary floating-point drift.
- **Cash conservation:** LP allocation + GP allocation must equal distributable cash at every completed run.
- **Tamper evidence:** each SQLite event commits to the preceding event through SHA-256.
- **Offline replay:** the audit chain and calculation can be inspected without invoking an external model or tool.
- **Credential-free demo:** a deterministic extraction fixture makes the repository work immediately; a production model adapter can implement the same protocol.

## Run it

Requirements: Python 3.12+, [`uv`](https://docs.astral.sh/uv/), and Node.js 22.13+.

Start the API:

```bash
cd backend
uv sync --all-groups
uv run uvicorn proofrail.api:app --reload --port 8000
```

In another terminal, start the interface:

```bash
NEXT_PUBLIC_PROOFRAIL_API_URL=http://localhost:8000 npm install
NEXT_PUBLIC_PROOFRAIL_API_URL=http://localhost:8000 npm run dev
```

Open `http://localhost:3000`, run the case, inspect the retry, approve an interpretation, and review the reconciled evidence bundle. Without `NEXT_PUBLIC_PROOFRAIL_API_URL`, the interface uses the same precomputed case as a zero-setup product walkthrough.

## API in three calls

```bash
# 1. Start: extraction retries once, then pauses for review.
curl -X POST http://localhost:8000/api/v1/runs \
  -H 'content-type: application/json' \
  -d '{"simulate_transient_failure": true}'

# 2. Approve the disclosed interpretation.
curl -X POST http://localhost:8000/api/v1/runs/<run-id>/approve \
  -H 'content-type: application/json' \
  -d '{
    "interpretation": "economic_intent",
    "reviewed_by": "Fund controller",
    "decision_note": "Approved against Article IV Section 4.2(a)."
  }'

# 3. Replay without invoking the extractor.
curl -X POST http://localhost:8000/api/v1/runs/<run-id>/replay
```

Interactive API documentation is available at `http://localhost:8000/docs`.

## Tests and quality checks

```bash
cd backend
uv run pytest -q
uv run ruff check .
uv run mypy

cd ..
npm test
npm run lint
```

The tests cover both interpretations, cent-level conservation across partial tiers, bounded retry, the human-review transition, double-approval rejection, API execution, hash verification, and tool-free replay.

## Refresh the workflow visual

The animated explainer is generated from a small, reproducible script:

```bash
uv run --with pillow python scripts/create_workflow_gif.py
```

It renders the contract-to-review-to-reconciliation flow without requiring a browser or external service.

## Project layout

```text
backend/src/proofrail/
  api.py          FastAPI transport
  models.py       Typed workflow and financial contracts
  store.py        SQLite event log and SHA-256 chain
  tools.py        Replaceable contract-extraction boundary
  waterfall.py    Exact deterministic fund math
  workflow.py     Retry, approval, reconciliation, replay policy

app/              React case-review interface
lib/              Browser API adapter and zero-setup demo transport
tests/            Rendered interface contract
```

## Deliberate boundaries

This MVP models one LP's first distribution under Section 4.2(a). It deliberately excludes prior-period balances, tax distributions, withholding, reserves, multiple LPs, amendments, side letters, and legal enforceability. Those are separate domain decisions—not edge cases to smuggle into a demo.

## License

MIT — see [LICENSE](./LICENSE).

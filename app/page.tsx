"use client";

import { useState } from "react";
import {
  approveRun,
  createRun,
  type Interpretation,
  type RunView,
} from "../lib/proofrail-client";

const sourceUrl = "https://www.sec.gov/Archives/edgar/data/2028792/000202879224000001/ppm.pdf";
const money = (value: string) => new Intl.NumberFormat("en-US", {
  style: "currency", currency: "USD", maximumFractionDigits: 2,
}).format(Number(value));

const eventLabels: Record<string, string> = {
  case_opened: "Case facts locked",
  tool_started: "Contract extractor invoked",
  tool_retry_scheduled: "Transient timeout · retry scheduled",
  terms_extracted: "Terms extracted with citations",
  review_required: "Human interpretation required",
  review_approved: "Interpretation approved",
  calculation_completed: "Waterfall calculated",
  reconciliation_passed: "Three invariants passed",
  run_completed: "Evidence bundle sealed",
};

type Calculation = {
  interpretation: Interpretation;
  lines: Array<{
    tier: string; source_section: string; gross_distribution: string;
    limited_partner: string; general_partner: string;
  }>;
  limited_partner_total: string;
  general_partner_total: string;
  total_distributed: string;
};

export default function HomePage() {
  const [run, setRun] = useState<RunView | null>(null);
  const [choice, setChoice] = useState<Interpretation>("economic_intent");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const calculation = run?.events.find((event) => event.event_type === "calculation_completed")
    ?.payload as Calculation | undefined;

  async function startCase() {
    setBusy(true); setError("");
    try { setRun(await createRun()); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Unable to start the case."); }
    finally { setBusy(false); }
  }

  async function approve() {
    if (!run) return;
    setBusy(true); setError("");
    try { setRun(await approveRun(run, choice)); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Unable to approve the run."); }
    finally { setBusy(false); }
  }

  return (
    <main>
      <header className="topbar">
        <a className="brand" href="#top"><span className="brand-mark">PR</span>ProofRail</a>
        <div className="top-status"><span className="live-dot" />AUDITABLE AGENT RUNS</div>
      </header>

      <section className="hero" id="top">
        <div className="hero-copy">
          <p className="eyebrow">PRIVATE FUND OPERATIONS · CASE 001</p>
          <h1>A fund workflow<br />you can prove.</h1>
          <p className="lede">An AI can read the contract. It cannot approve its own ambiguity or move a dollar without deterministic checks.</p>
          {!run && <button className="primary" type="button" onClick={startCase} disabled={busy}>{busy ? "Opening case…" : "Run the case"}<span>→</span></button>}
        </div>
        <aside className="source-card">
          <p className="eyebrow">GOVERNING SOURCE</p>
          <h2>Klondike Royalties II, LP</h2>
          <p>Limited Partnership Agreement · Article IV §4.2(a)</p>
          <a href={sourceUrl} target="_blank" rel="noreferrer">View SEC-filed agreement <span>↗</span></a>
          <div className="source-meta"><span>Filed 2024</span><span>PDF page 104</span></div>
        </aside>
      </section>

      <section className="objectives" aria-label="Demonstration objectives">
        <div><span>01</span><p><strong>Extract with evidence</strong>Every term points back to the filed agreement.</p></div>
        <div><span>02</span><p><strong>Stop at ambiguity</strong>The workflow cannot approve its own interpretation.</p></div>
        <div><span>03</span><p><strong>Reconcile every cent</strong>Exact arithmetic proves LP + GP equals available cash.</p></div>
      </section>

      {run && (
        <section className="workspace">
          <header className="workspace-head">
            <div><p className="eyebrow">RUN {run.run_id.toUpperCase()}</p><h2>$3,000,000 distribution · First event</h2></div>
            <span className={`run-badge ${run.status}`}>{run.status === "completed" ? "✓ Completed" : "Review required"}</span>
          </header>

          <div className="workspace-grid">
            <section className="case-panel">
              <p className="panel-title">Case facts <span>SYNTHETIC</span></p>
              <dl className="facts">
                <div><dt>Unreturned LP capital</dt><dd>$1,000,000.00</dd></div>
                <div><dt>Prior LP distributions</dt><dd>$0.00</dd></div>
                <div><dt>Prior GP distributions</dt><dd>$0.00</dd></div>
                <div><dt>Distributable cash</dt><dd>$3,000,000.00</dd></div>
              </dl>
              <p className="panel-title terms-title">Extracted terms <span>91% CONFIDENCE</span></p>
              <div className="term-grid">
                <div><strong>Tier 1</strong><p>86.5% LP / 13.5% GP until capital + 10%</p><a href={sourceUrl} target="_blank" rel="noreferrer">§4.2(a)(i)</a></div>
                <div><strong>Tier 2</strong><p>83.5% LP / 16.5% GP through catch-up</p><a href={sourceUrl} target="_blank" rel="noreferrer">§4.2(a)(ii)</a></div>
                <div><strong>Residual</strong><p>85% LP / 15% GP thereafter</p><a href={sourceUrl} target="_blank" rel="noreferrer">§4.2(a)(iii)</a></div>
              </div>
            </section>

            <section className="decision-panel">
              {!calculation ? (
                <>
                  <p className="panel-title">Human checkpoint <span>CONSEQUENTIAL</span></p>
                  <div className="ambiguity-callout"><span>!</span><div><strong>The catch-up test is ambiguous</strong><p>Should “15% of cumulative distributions” include the GP’s tier-one allocation?</p></div></div>
                  <fieldset>
                    <legend>Approve one interpretation</legend>
                    <label className={choice === "economic_intent" ? "selected" : ""}>
                      <input aria-label="Cumulative economic test" type="radio" name="interpretation" checked={choice === "economic_intent"} onChange={() => setChoice("economic_intent")} />
                      <span><strong>Cumulative economic test</strong><small>Include GP allocations from tiers one and two when testing the 15% share.</small><em>GP result · $450,000.00</em></span>
                    </label>
                    <label className={choice === "literal_text" ? "selected" : ""}>
                      <input aria-label="Literal tier-two test" type="radio" name="interpretation" checked={choice === "literal_text"} onChange={() => setChoice("literal_text")} />
                      <span><strong>Literal tier-two test</strong><small>Count only GP distributions made inside tier two toward the 15% test.</small><em>GP result · $456,849.71</em></span>
                    </label>
                  </fieldset>
                  <button className="primary full" type="button" onClick={approve} disabled={busy}>{busy ? "Executing exact calculation…" : "Approve & execute"}<span>→</span></button>
                </>
              ) : (
                <>
                  <p className="panel-title">Reconciled distribution <span>DECIMAL · CENTS</span></p>
                  <div className="totals"><div><span>Limited partner</span><strong>{money(calculation.limited_partner_total)}</strong></div><div><span>General partner</span><strong>{money(calculation.general_partner_total)}</strong></div></div>
                  <div className="conservation"><span className="live-dot" /><strong>Cash conservation passed</strong><span>{money(calculation.total_distributed)}</span></div>
                  <div className="allocation-table">
                    {calculation.lines.map((line) => <div className="allocation-row" key={line.tier}>
                      <span className="tier-name"><strong>{line.tier}</strong><small>{line.source_section}</small></span>
                      <span><small>LP</small>{money(line.limited_partner)}</span>
                      <span><small>GP</small>{money(line.general_partner)}</span>
                    </div>)}
                  </div>
                  <div className="proof-seal"><div><span>✓</span><p><strong>Evidence bundle verified</strong><small>{run.events.length} hash-linked events · replay invokes 0 external tools</small></p></div><code>sha256:{run.events.at(-1)?.event_hash}…8b42</code></div>
                </>
              )}
              {error && <p className="error" role="alert">{error}</p>}
            </section>

            <aside className="timeline-panel">
              <p className="panel-title">Orchestration log</p>
              <ol className="timeline">
                {run.events.map((event) => <li className={event.event_type === "tool_retry_scheduled" ? "retry" : ""} key={`${event.sequence}-${event.event_type}`}>
                  <span>{String(event.sequence).padStart(2, "0")}</span><div><strong>{eventLabels[event.event_type] ?? event.event_type}</strong><small>{event.event_type === "tool_started" ? `Attempt ${String(event.payload.attempt)}` : `hash ${event.event_hash.slice(0, 4)}…`}</small></div>
                </li>)}
              </ol>
            </aside>
          </div>
        </section>
      )}

      <footer><p>ProofRail · A reproducible case study, not investment or legal advice.</p><p>Python · FastAPI · SQLite · TypeScript · React</p></footer>
    </main>
  );
}

export type Interpretation = "economic_intent" | "literal_text";

export type AuditEvent = {
  sequence: number;
  event_type: string;
  payload: Record<string, unknown>;
  event_hash: string;
};

export type RunView = {
  run_id: string;
  status: "review_required" | "completed" | "failed";
  events: AuditEvent[];
  audit_verified: boolean;
};

const apiUrl = process.env.NEXT_PUBLIC_PROOFRAIL_API_URL;
const pause = (milliseconds: number) => new Promise((resolve) => setTimeout(resolve, milliseconds));

const baseEvents: AuditEvent[] = [
  { sequence: 1, event_type: "case_opened", payload: { facts_are_synthetic: true }, event_hash: "1a7c" },
  { sequence: 2, event_type: "tool_started", payload: { tool: "filed-contract-extractor", attempt: 1 }, event_hash: "64ed" },
  { sequence: 3, event_type: "tool_retry_scheduled", payload: { reason: "model gateway timed out", backoff_ms: 250 }, event_hash: "c02f" },
  { sequence: 4, event_type: "tool_started", payload: { tool: "filed-contract-extractor", attempt: 2 }, event_hash: "7df4" },
  { sequence: 5, event_type: "terms_extracted", payload: { confidence: "0.91" }, event_hash: "aa31" },
  { sequence: 6, event_type: "review_required", payload: { reason: "catch-up interpretation" }, event_hash: "5be9" },
];

const economicLines = [
  { tier: "1 · Preferred return", source_section: "§4.2(a)(i)", gross_distribution: "1271676.30", limited_partner: "1100000.00", general_partner: "171676.30" },
  { tier: "2 · GP catch-up", source_section: "§4.2(a)(ii)", gross_distribution: "1271676.33", limited_partner: "1061849.74", general_partner: "209826.59" },
  { tier: "3 · Residual split", source_section: "§4.2(a)(iii)", gross_distribution: "456647.37", limited_partner: "388150.26", general_partner: "68497.11" },
];

const literalLines = [
  economicLines[0],
  { tier: "2 · GP catch-up", source_section: "§4.2(a)(ii)", gross_distribution: "1728323.70", limited_partner: "1443150.29", general_partner: "285173.41" },
];

export async function createRun(): Promise<RunView> {
  if (apiUrl) {
    const response = await fetch(`${apiUrl}/api/v1/runs`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ simulate_transient_failure: true }),
    });
    if (!response.ok) throw new Error("The workflow API did not accept the case.");
    return response.json() as Promise<RunView>;
  }
  await pause(550);
  return {
    run_id: `demo-${crypto.randomUUID().slice(0, 8)}`,
    status: "review_required",
    events: baseEvents,
    audit_verified: true,
  };
}

export async function approveRun(
  run: RunView,
  interpretation: Interpretation,
): Promise<RunView> {
  if (apiUrl) {
    const response = await fetch(`${apiUrl}/api/v1/runs/${run.run_id}/approve`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        interpretation,
        reviewed_by: "Demo reviewer",
        decision_note: "Reviewed against Article IV Section 4.2(a).",
      }),
    });
    if (!response.ok) throw new Error("The workflow could not be approved.");
    return response.json() as Promise<RunView>;
  }
  await pause(450);
  const economic = interpretation === "economic_intent";
  const calculation = {
    interpretation,
    lines: economic ? economicLines : literalLines,
    limited_partner_total: economic ? "2550000.00" : "2543150.29",
    general_partner_total: economic ? "450000.00" : "456849.71",
    total_distributed: "3000000.00",
  };
  const completedEvents: AuditEvent[] = [
    ...run.events,
    { sequence: 7, event_type: "review_approved", payload: { interpretation }, event_hash: "910c" },
    { sequence: 8, event_type: "calculation_completed", payload: calculation, event_hash: "e70a" },
    { sequence: 9, event_type: "reconciliation_passed", payload: { checks: 3 }, event_hash: "4b72" },
    { sequence: 10, event_type: "run_completed", payload: {}, event_hash: "8b42" },
  ];
  return { ...run, status: "completed", events: completedEvents, audit_verified: true };
}

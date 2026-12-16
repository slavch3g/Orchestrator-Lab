# Observability, LOG/RETRO and health — MVP design

**Status:** Seven founder-approved design decisions and reporting amendments, 16 December 2026. Artifact pending final acceptance. Planning only; no implementation or deployment authorized.

**Authority:** [LLM-126](https://linear.app/ai-reference-library/issue/LLM-126), [MVP design](Orchestrator%20MVP%20Design.md), [Daemon Design](Daemon%20Design.md), [Control Plane Design](Control%20Plane%20Design.md), [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md), [LOG](../roles/LOG.md), [RETRO](../roles/RETRO.md). Concrete wire schemas, examples and metric definitions below are implementation proposals unless explicitly approved.

## 1. Collection and attribution

Continuously collect available Codex app-server events and existing control-plane/handoff evidence; no extra synchronous reporting work for DEV/REV/QA. No continuous LOG agent, direct daemon project-file reads, local log tailing, extra worker service or database entity. The daemon forwards sanitized events via REST to PostgreSQL in Railway. Control-plane events originate in the application; preserve source and correlation. Capture only supported, authorized data; do not invent unavailable model metrics or policy violations.

| Category | Examples |
|---|---|
| Session | initialize, resume, close, fail |
| Execution | commands, tool calls, outputs and errors |
| Usage | model, reasoning level, token usage where exposed, duration |
| Delivery | authenticated handoffs, correction cycles, reviews, QA/CI outcomes, candidate/reviewed SHA and integration/cleanup evidence |
| Authorization | founder approvals/rejections, revocations and interventions |
| Health | heartbeat, connectivity, execution errors |

Linear is authoritative for issue specifications and delivery status, GitHub for code/PR evidence, Railway for persisted control and telemetry records. A heartbeat or process exit is not proof of completed work. Preserve the distinction between an observed event, an authenticated agent claim, independently verified evidence and a missing record.

## 2. Event envelope

One events entity. Approved common fields: unique event ID, occurred timestamp, category/type, applicable issue/DT/attempt/session correlation IDs, source, severity (Info/Warning/Error) and JSONB payload. Retain project/role/agent/daemon and source references where available. Candidate fields:

| Field | Meaning |
|---|---|
| event_id | stable unique identifier for deduplication |
| occurred_at, received_at | UTC source and ingest timestamps; distinguish unknown source time |
| category, type | one approved category and specific event kind |
| issue_id, dt_id, attempt_id, session_id | applicable correlation, null only when genuinely inapplicable/unavailable |
| source, severity | origin and Info/Warning/Error |
| payload | sanitized event-specific JSONB |
| evidence_refs | optional PR/comment/command or source-event reference |

Proposed implementation: deduplicate by stable event ID; distinguish transport duplicates from legitimate repeated actions. Do not infer chronology solely from receipt order. Concrete types, IDs and source mappings require M2 verification.

## 3. Connectivity, redaction and retention

MVP accepts missing communication and telemetry on Railway connectivity loss. No offline telemetry buffering, replay or backfill requirement. Preserve already persisted and available evidence; disclose gaps instead of imputing metrics. Let the current agent turn finish on loss of connection, prevent further role triggers until explicit founder authorization. Recovery of connectivity is not authorization to resume delivery or replay reporting. Preserve existing fail-stop/revocation rules.

Exclude credentials, tokens and secrets before transmission/persistence. Preserve as much remaining authorized evidence as possible, including sanitized outputs. Do not disclose secrets in reports or comments. Retain all sanitized events/reports throughout MVP; no automated archival or retention deletion. M2 must verify redaction and evidence access controls. Deferred: [LLM-134](https://linear.app/ai-reference-library/issue/LLM-134) telemetry buffering/replay and [LLM-135](https://linear.app/ai-reference-library/issue/LLM-135) automated retention/archival. Offline commands remain separate M3 LLM-128.

## 4. LOG — factual current-issue report

LOG summarizes all applicable collected metrics for the current issue, or the explicitly selected attempt(s) of that issue. It does not retrieve unrelated historical reports or propose improvements. Facts only: cite evidence, mark unverified claims as such, distinguish unavailable from zero, and record completeness and limitations. Use the following evolvable report template:

| Section | Contents |
|---|---|
| Scope | issue, DT/attempts, time range, report ID/version and evidence coverage |
| Timeline | observed actions/handoffs by role and timestamps |
| Usage | actual models/reasoning, available tokens and execution duration by role; totals with units/coverage |
| Outcomes | corrections, REV/QA/CI results, actual reviewed/final candidate SHA, merge/cleanup evidence |
| Exceptions | errors, blockers, founder interventions and recorded decisions |
| Status | current recorded delivery status and next action from authoritative records |
| Evidence | source references, gaps and known limitations |

Persist versioned Markdown TEXT plus structured JSONB metrics in PostgreSQL; issue-scoped report attached as a Linear comment. Do not estimate credits or infer missing token counts. Candidate metrics distinguish active role duration, wall-clock elapsed time and reported token counts; preserve measurement definitions and avoid double-counting across attempts.

## 5. RETRO — evidence-backed improvements

Use the current LOG report as primary factual summary, raw issue evidence as needed, and relevant previous LOG/RETRO reports for patterns and comparisons. May analyze an issue or multiple completed deliveries when requested. Report estimated vs actual time, resource consumption by role/model, recurring defects/corrections, bottlenecks/inefficiencies, prioritized improvements and supporting evidence/limitations. Clearly separate observation, interpretation, recommendation and uncertainty. Reference report versions and underlying evidence; do not conflate distinct estimates or compare incomplete measurements as if complete. Recommendations are proposals, not policy or implementation authorization; founder approves subsequent governance changes or planning tasks.

Persist versioned Markdown and JSONB metrics. Attach issue-scoped RETRO reports as comments. For multi-issue analysis without a single owning issue, proposed publication behavior is to return/persist the report and use an explicitly designated comment destination, not indiscriminately post to every issue.

## 6. Invocation, publication and completion

Both roles support interactive ChatGPT ("operate as LOG/RETRO", with scope) and local Codex via the daemon. Same role contracts, authorized evidence, report format and publication policy. Interactive ChatGPT obtains authorized evidence through MCP; local role sessions use approved role-scoped evidence/report interfaces. Persist centrally, retrieve via MCP. Existing founder-facing request_report and get_report remain. M2 must specify and test scoped evidence-read/report-write MCP operations to support direct ChatGPT analysis; names/schema not yet approved. Do not put credentials in prompts or logs. Local daemon does not inspect repository files or evaluate report quality.

```mermaid
flowchart TD
 D[DEV verified merge and cleanup] --> E[Issue Done; clear active phase]
 E --> C[Close integration DEV session]
 C --> L[Separate LOG session: current issue facts]
 L --> P[Persist LOG and attach issue comment]
 P --> R[Separate RETRO session: LOG plus historical evidence]
 R --> Q[Persist RETRO and attach issue comment]
 L -.->|Reporting failure| F[Missing/incomplete report; delivery unchanged]
 R -.->|Reporting failure| F
```

Automatic sequence only follows successful DEV merge and verified cleanup; no additional founder prompt for normal reporting in that authorized workflow. DEV/REV/QA sessions need not be retained; run LOG and RETRO sequentially in separate sessions. Reporting is not a delivery gate. No changes to already established delivery labeling or status, no reopening/undoing merge, no automatic correction or recovery. Both reports appear as comments on the worked issue. Absence after the reporting attempt indicates unsuccessful/incomplete reporting. Distinguish not yet generated from failed; preserve any available report/evidence. Proposed failure handling: if current LOG report cannot be produced, do not claim a successful dependent RETRO; surface missing report, stop that automatic reporting sequence and allow explicit on-demand investigation. No new delivery labels or services.

## 7. Health-only dashboard

Read-only React view hosted by the application service; approved heartbeat 15s and offline threshold 45s. Show current recorded data and freshness; do not infer completion. Conceptual wireframe:

```text
Orchestrator / Health                Last updated: <UTC>
Daemon: <online/offline/unknown>      Last heartbeat: <time>
Current DT: <issue or none>           Active role: <role or none>
Sessions: role | Working/Idle/Closed/Failed | duration
Command: <ID/type>                    <recorded state>
Latest errors/blockers: <observed records or none recorded>
```

Include the current reporting agent when one is active, distinguishing it from completed delivery. No buttons/controls, report browser, historical analytics or configuration interface. Freshness and failure information only; do not present no recorded errors as proof of health. Detailed layout and read-only API validation belong to M2.

## 8. Acceptance and implementation boundaries

LLM-127 must include: correlated event collection and deduplication; credential exclusion; accurate usage and missing-data disclosure; connectivity loss without replay/automatic restart; issue-only factual LOG and history-aware RETRO; post-cleanup sequence in separate sessions, central persistence and both issue comments; failure does not alter Done/labels; interactive ChatGPT invocation with scoped MCP evidence/report access; health-only UI and stale data. M2 PLAN defines exact schemas, tested event availability, auth, safe publication and sequence mechanics. No implementation or live reporting performed as part of this design.

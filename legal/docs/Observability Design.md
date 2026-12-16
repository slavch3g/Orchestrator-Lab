# Observability, LOG/RETRO and health — MVP design

**Status:** Design approved and accepted by the founder, 16 December 2026 (LLM-126 complete). Planning only; no implementation or deployment authorized.

**Amendment:** 16 December 2026, founder-approved independent M1 Board improvements; see the living project design and owning Linear decision records. The [later LLM-127 decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8edae7cb-21b0-441a-9007-4ec6c4fee1c7) separates reporting tests from MVP acceptance.

**Authority:** [LLM-126](https://linear.app/ai-reference-library/issue/LLM-126), [MVP design](Orchestrator%20MVP%20Design.md), [Daemon Design](Daemon%20Design.md), [Control Plane Design](Control%20Plane%20Design.md), [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md), [LOG](../roles/LOG.md), [RETRO](../roles/RETRO.md). Concrete wire schemas, examples and metric definitions below are implementation proposals unless explicitly approved.

## 1. Collection and attribution

Collect available Codex app-server events and existing control-plane and handoff evidence continuously, without adding synchronous reporting work for QA1, DEV, REV or QA2. No continuous LOG agent, direct daemon project-file reads, local log tailing, extra worker service or database entity. The daemon forwards sanitized events via REST to PostgreSQL in Railway. Control-plane events originate in the application. Preserve source and correlation. Capture only supported, authorized data. Do not invent unavailable model metrics or policy violations.

| Category | Examples |
|---|---|
| Session | initialize, resume, close, fail |
| Execution | commands, tool calls, outputs and errors |
| Usage | requested model and effort, independently reported runtime values where available, token usage where exposed, duration |
| Delivery | authenticated handoffs, assignment acceptance, per-route corrections, QA1 test revisions, pre-PR CI, PR checks, REV and QA2 outcomes, candidate and reviewed SHAs, tested base SHA, integration and cleanup evidence |
| Authorization | founder approvals/rejections, revocations and interventions |
| Health | heartbeat, connectivity, execution errors |

Linear is authoritative for issue specifications and delivery status, GitHub for code/PR evidence, Railway for persisted control and telemetry records. A heartbeat or process exit is not proof of completed work. Preserve the distinction between an observed event, an authenticated agent claim, independently verified evidence and a missing record.

Attribute readiness, acceptance test and checklist changes to QA1, and application and implementation test changes to DEV. Distinguish the fresh QA2 verification session from QA1 and the S0 QA trial actor. Preserve evidence that QA2 established expectations before inspecting QA1’s suite, then correlate each reassessment with a fresh assignment in QA2’s retained thread. Record QA2’s acceptance checks, applicable live validations and required final CI. Distinguish the actual REV-reviewed revision from the final candidate, particularly after corrections returned directly to QA2.

Record which active owner ran pre-PR CI, the tested head and base, the green result before opening or updating the single ready PR and the required PR check results before REV on each applicable revision. A green test-only correction by QA1 before REV advances directly to REV. Attribute each accepted cross-role request to its [directional counter](Control%20Plane%20Design.md#delivery-routing). Separate the owner’s own CI fixes, reruns and reassessments from new correction requests.

Under the [LLM-141 waiver](https://linear.app/ai-reference-library/issue/LLM-141/validate-installed-codex-app-server-model-selection-session-lifecycle#comment-9566268f-93ee-481e-a1f6-fb1577d26b13), keep unavailable runtime model or reasoning effort unknown. Disclose the evidence gap without inferring actual execution from the request or thread configuration. Preserve reported mismatches and reroutes. Independent proof is deferred to [LLM-145](https://linear.app/ai-reference-library/issue/LLM-145) in M2 / S5 — Post-MVP.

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
| Usage | requested and observed model and reasoning values by role, unknowns, available tokens and execution duration, totals with units and coverage |
| Outcomes | corrections by route, QA1 tests, DEV implementation, pre-PR CI and PR checks, REV and QA2 results, actual reviewed and final candidate SHAs, merge and cleanup evidence |
| Exceptions | errors, blockers, founder interventions and recorded decisions |
| Status | current recorded delivery status and next action from authoritative records |
| Evidence | source references, gaps and known limitations |

Persist versioned Markdown TEXT plus structured JSONB metrics in PostgreSQL; issue-scoped report attached as a Linear comment. Do not estimate credits or infer missing token counts. Candidate metrics distinguish active role duration, wall-clock elapsed time and reported token counts; preserve measurement definitions and avoid double-counting across attempts.

## 5. RETRO — evidence-backed improvements

Use the exact persisted current LOG report version as primary factual summary, raw issue evidence as needed, and relevant previous LOG/RETRO reports for patterns and comparisons. May analyze an issue or multiple completed deliveries when requested. Report estimated vs actual time, resource consumption by role/model, recurring defects/corrections, bottlenecks/inefficiencies, prioritized improvements and supporting evidence/limitations. Clearly separate observation, interpretation, recommendation and uncertainty. Reference the exact input LOG report ID/version and underlying evidence; do not conflate distinct estimates or compare incomplete measurements as if complete. Recommendations are proposals, not policy or implementation authorization; founder approves subsequent governance changes or planning tasks.

Persist versioned Markdown and JSONB metrics. Attach issue-scoped RETRO reports as comments. For multi-issue analysis without a single owning issue, proposed publication behavior is to return/persist the report and use an explicitly designated comment destination, not indiscriminately post to every issue.

## 6. Invocation, publication and completion

Both roles support interactive ChatGPT ("operate as LOG/RETRO", with scope) and local Codex via the daemon. Same role contracts, authorized evidence, report format and publication policy. Interactive ChatGPT obtains authorized evidence through MCP; local role sessions use approved role-scoped evidence/report interfaces. Persist centrally, retrieve via MCP. Existing founder-facing request_report and get_report remain. Scoped evidence-read and report-write operations for direct ChatGPT analysis are approved capabilities, separate from the eight founder-facing tool names; M2 must specify/test exact authorization, names and schemas. LOG's access remains current-issue only; RETRO may read relevant authorized historical evidence. Do not put credentials in prompts or logs. Local daemon does not inspect repository files or evaluate report quality.

```mermaid
flowchart TD
 D[DEV verified merge and cleanup] --> E[Issue Done; clear active phase]
 E --> C[Register verified completion; close integration DEV]
 C --> L[Separate LOG session: current issue facts]
 L --> P[Persist LOG: immutable ID/version]
 P --> LC[Attempt LOG issue comment]
 LC --> R[Separate RETRO session: exact LOG version plus historical evidence]
 R --> Q[Persist RETRO]
 Q --> RC[Attempt RETRO issue comment]
 C -.->|Missing completion registration| F[Incomplete reporting; delivery unchanged]
 LC -.->|Publication failure| F
 RC -.->|Publication failure| F
 L -.->|Reporting failure| F
 R -.->|Reporting failure| F
```

Automatic sequence requires authenticated registration of successful DEV merge and verified cleanup, plus recorded Done; no additional founder prompt for normal reporting in that authorized workflow. Reporting does not require the QA1, DEV, REV or QA2 delivery sessions. Run LOG and RETRO sequentially in separate sessions. Reporting is not a delivery gate. No changes to already established delivery labeling or status, no reopening/undoing merge, no automatic correction or recovery. Both reports appear as comments on the worked issue. Track completion registration, report persistence and Linear publication separately for both reports; associate publication result/comment ID with the exact report version. A missing completion registration can strand automatic reporting; absence is incomplete/unknown rather than success, even if the issue is Done. Surface the missing or uncertain registration from available authoritative records; if connectivity prevents observation, disclose missing evidence and freshness. A stored LOG with failed publication remains available to RETRO; RETRO uses that exact persisted version after LOG's publication attempt, without treating missing comment as successful publication. If LOG persistence fails, stop dependent automatic RETRO and surface the gap. If RETRO persistence or either publication fails, preserve any available report/evidence. No automatic retry or replay in MVP. Explicit on-demand investigation remains available. It cannot establish that automatic reporting ran. No new delivery labels or services.

## 7. Health-only dashboard

Basic sanitized diagnostic evidence and health/freshness are available in S0/S1. S3 implements the read-only React view hosted by the application service; approved heartbeat 15s and offline threshold 45s. Show current recorded data and freshness; do not infer completion. Conceptual wireframe:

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

MVP acceptance still requires correlated event collection and deduplication, credential exclusion, accurate usage and missing-data disclosure, connectivity loss without replay or automatic restart, and a health-only UI with stale data clearly identified. Use delivery and telemetry records to verify these requirements independently of LOG and RETRO.

S3 retains automatic and interactive reporting. The [optional reporting test](MVP%20Acceptance%20and%20Roadmap.md#41-optional-reporting-test) covers the post-Done sequence, exact LOG version, report storage, both issue comments, scoped interactive access and partial failures. A skipped or failed test or a missing report or comment leaves MVP acceptance, the three-issue streak, Done and labels unchanged.

M2 PLAN defines exact schemas, tested event availability, auth, safe publication and sequence mechanics. No implementation or live reporting performed as part of this design.

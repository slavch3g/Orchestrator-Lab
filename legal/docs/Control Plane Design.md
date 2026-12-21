# Hosted control plane — MVP design

**Status:** Design approved and accepted by the founder, 15 December 2026 (LLM-123 complete). No implementation or deployment authorized.

**Amendment:** 16 December 2026, founder-approved independent M1 Board improvements; see the living project design and owning Linear decision records.

**Authority:** [LLM-123](https://linear.app/ai-reference-library/issue/LLM-123), [MVP design](Orchestrator%20MVP%20Design.md), [Daemon Design](Daemon%20Design.md), [DT governance](../governance/DT.md).

## 1. Architecture and responsibilities

Two Railway services only: one application service hosting FastMCP, REST API, read-only health API and React dashboard; one PostgreSQL service. No worker service, Redis, broker or offline queue. Share application logic and database. Daemon communicates by outbound REST only, not MCP or direct database connection. The app owns control records, authorization and durable audit; agents own Linear delivery state and technical decisions. Linear owns specifications/status; GitHub owns source/PRs.

```mermaid
flowchart TD
 F[Founder via ChatGPT] -->|OAuth| M[Application: FastMCP]
 D[Local daemon] <-->|HTTPS REST polling and events| R[Same app: REST]
 A[Active agent] -->|Session credential| R
 A --> L[Linear and GitHub]
 M --> S[Shared application logic]
 R --> S
 H[React dashboard] --> HA[Read-only health API]
 HA --> S
 S <--> DB[(PostgreSQL service)]
```

All components labeled same app run in the application service, not separate Railway services. Basic diagnostics begin in S0/S1; the read-only React dashboard is implemented in S3.

## 2. Founder-facing MCP tools

Approved names and purposes below. Inputs/outputs are a **proposed logical contract**, not frozen API schemas or newly approved decisions.

| Tool | Minimum input | Result |
|---|---|---|
| start_dt | issue ID, repo, cwd, target, authorized permissions, instructions, idempotency key | DT/attempt/command IDs or explicit refusal |
| stop_dt | DT/attempt ID, reason, idempotency key | stop command ID or unavailable response; not proof of stop |
| resume_dt | DT/attempt ID, explicit continuation authorization, idempotency key | new command ID or refusal |
| approve | DT/attempt, reserved action, exact action target/revision, idempotency key | approval ID and relevant command reference |
| reject | DT/attempt, action reference, feedback, idempotency key | rejection record and resulting hold status |
| get_status | DT/attempt or daemon ID, optional | current recorded health, command/session state, evidence and freshness |
| request_report | LOG/RETRO, issue/attempt/scope, idempotency key | report request/command reference |
| get_report | report ID or issue/attempt/type | stored report, evidence, creation time and version |

No merge authorization inferred from a status or a comment. Rejection records a control-plane hold; when delivery sessions are closed the founder or explicitly instructed ChatGPT applies In Progress + Blocked in Linear, with hold retained if the update fails pending manual reconciliation. A rejection with actionable feedback requires explicit authorization of a new attempt; no automatic retry. Tool success denotes accepted/completed control operation, not issue completion. Under LLM-126, automatic post-cleanup LOG then RETRO each publish issue report comments and persist centrally; both are also available on demand or directly in ChatGPT. Report operations never change delivery labels/status.

## 3. REST and health interface

The versioned routes below are illustrative. PLAN, DEV, QA1 and QA2 must validate the concrete serialization, errors, transport security and schemas within their assigned scopes.

| Route | Caller | Contract |
|---|---|---|
| POST /v1/daemons/heartbeat | daemon | authenticate daemon, report health and session summary, return server time |
| GET /v1/commands/pending | daemon | eligible unexpired online commands for authenticated daemon |
| POST /v1/commands/{id}/accept | daemon | atomic acceptance of a pending, authorized command; establish ownership |
| POST /v1/commands/{id}/result | daemon | state/result transition, error and evidence; validate ownership |
| POST /v1/sessions | daemon | register the exact role, thread, attempt and lifecycle, distinguishing QA1, QA2 and the S0 trial actor |
| PATCH /v1/sessions/{id} | daemon | report session state; no Linear status edits |
| POST /v1/handoffs | active session | register authenticated addressed outcome and Linear comment ID/content hash (approved LLM-125 binding) |
| POST /v1/events | daemon | ingest sanitized correlated events; deduplicate event IDs |
| POST /v1/reports | authorized LOG/RETRO | persist versioned report and evidence |
| GET /v1/evidence | authorized role | scoped evidence retrieval for assigned reporting task |
| GET /v1/health | authenticated read-only dashboard | health snapshot, timestamp, stale indicator; no command or mutation capability |

Session-authenticated calls remain scoped to assigned work. The approved authenticated handoff contract (LLM-125) requires the active agent to post its structured Linear comment, then register its actual comment ID and content hash with Railway using its session credential, bound to the unique current assignment ID and machine-readable workflow version. The daemon monitors Linear and routes only a matching registered comment, after checking assignment, authorization and permitted workflow. Atomically accept at most one valid outcome/transition per assignment, even when separate comment IDs or different hashes arrive. Stale/duplicate records are retained as sanitized audit evidence; they never advance a workflow or reset counters. No role prefix or self-declared ID alone suffices. Registering a result does not authorize the server to judge its technical merit or change Linear status. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md) for the approved mechanics. Concrete hashing/serialization and endpoint behavior remain implementation-validation work; endpoints are not tested or deployed.

### Delivery routing

Bind a handoff to the specific role and current assignment in the approved workflow. Under the [QA role decision](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-751bf9bd-7775-4f5d-9397-954add05fb1f), QA1 owns readiness, independent acceptance tests and their checklist. DEV owns the application and its implementation tests. QA2 begins independent final verification on a fresh thread after the required REV pass. It derives expectations from the approved specification and amendments before reading QA1’s suite for coverage gaps. It runs acceptance checks, applicable live validations and required final CI. Retain its own thread for reassessment with a fresh assignment each time. Keep the S0 QA probe separate from both delivery sessions.

Apply the [approved limit](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-746d70d6-36de-4e8d-bb16-b5dbbc04a49b) of one correction per directed route and attempt. Track QA1→PLAN for specification corrections, DEV→QA1 and QA2→QA1 for acceptance test defects, and QA1→DEV, REV→DEV and QA2→DEV for application defects. Charge only a new accepted cross-role request. Own-domain fixes, reruns, returns, reassessment and resumption spend no additional cycle. Preserve counters across workflow changes within the attempt. Block and escalate an unresolved finding on an exhausted route.

Under the [shared CI and PR decision](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-24971ee4-8e88-43b4-b8a6-939551d96cfa), the active owner, DEV or QA1, runs required pre-PR CI on the exact candidate against the tested target base. Only after green results may that authorized owner open one ready-for-review PR or update that same PR. No draft PR. Repeat the candidate gate for each pre-review change and verify required PR checks before REV. A green test-only repair by QA1 advances directly to REV without a DEV turn. REV corrections return to REV. Final fixes by either owner return with current CI evidence to QA2 without routine repeat REV. The control plane checks assignment, route and evidence binding. The assigned agents judge the changes and results.

## 4. Authentication and authority

| Identity | Approved authentication | Authority |
|---|---|---|
| Founder through ChatGPT | OAuth | authorize DT, stop/resume, approve/reject specific reserved action, reports/status |
| Local daemon | dedicated service token | project-scoped orchestration, state and event reporting; broad feasible Railway project access under owner limits |
| Agent | revocable session-scoped credential | authenticate its assigned role/DT/attempt/session; authorized scoped evidence and result/report operations |
| Health dashboard | read-only authenticated access (candidate) | health only; no control operations |

Use TLS and validate identity, authorization, scope, validity and revocation server-side. Do not put credentials in prompts, Linear comments, telemetry or reports; provision through secure runtime mechanisms, verify availability. Session credentials cannot approve reserved founder actions. Maintain one shared Linear integration identity; separate internal identity binding is required. Preserve context-only local agent role restrictions: authentication is not local sandboxing. Exact OAuth provider, token storage/rotation/issuance, session delivery and hash binding remain implementation choices requiring validation. Broad Railway access is not permission to deploy/delete or expand privileges without founder authorization.

Approval records identify the founder, DT, attempt, reserved action, canonical parameters, decision, timestamp and validity or revocation. Merge approval binds the PR head SHA, target branch name and exact tested base SHA. Preserve the actual REV-reviewed SHA separately. A changed action, head or tested base invalidates approval. Under authorized continuation, revalidate affected review, QA2 and CI evidence before QA2 requests renewed founder approval. Require a fresh successful online authorization check immediately before merge. Deny initiation offline or when authority is revoked, invalid or uncertain. Verify any in-flight merge before continuation. Never blindly retry. A head-only merge constraint cannot establish base freshness. Record use and prevent duplicate side effects. PLAN thresholds and decomposition approvals remain required. Agents remain responsible for checking their assigned operation and reporting evidence.

## 5. Command lifecycle

| State | Meaning |
|---|---|
| Pending | Submitted for an online daemon, awaiting acceptance |
| Running | Authenticated daemon has accepted and is executing |
| Succeeded | Requested operation verified complete |
| Failed | Execution unsuccessful or outcome uncertain (record uncertainty) |
| Expired | Not accepted within validity or daemon unavailable before acceptance |
| Cancelled | Explicit withdrawal before acceptance or confirmed stop after acceptance |

```mermaid
stateDiagram-v2
 [*] --> Pending: online and authorized
 Pending --> Running: accepted atomically
 Pending --> Expired: validity ends/unavailable
 Pending --> Cancelled: withdrawal
 Running --> Succeeded: verified result
 Running --> Failed: failure/uncertain result
 Running --> Cancelled: confirmed stopped
```

No offline queue or automatic replay. Persist command ID, idempotency key, type, scope/authorization, daemon/attempt ownership, timestamps, payload reference, state/result/evidence. Proposed implementation: transactionally accept only an unexpired Pending record for the authenticated eligible daemon; unique idempotency key per caller/action scope, reject reuse with different payload; duplicate delivery/result cannot launch a second session. On uncertain acceptance/side effect, halt and report; no blind reissue. Terminal command states immutable except append-only audit evidence. A failed/expired command is not automatically reactivated. Running expiry forbidden. Server stop request alone is not proof of cancellation. Keep stop/revocation authorization separate from evidence of actual interruption.

## 6. Connectivity and health defaults

| Config | Default |
|---|---:|
| Command polling | 2 s |
| Heartbeat | 15 s |
| Offline threshold | 45 s |
| Pending expiry | 45 s |

Configurable; server time used for validity. Reject commands to unavailable daemon; expire unaccepted commands, retain records. A successful heartbeat does not prove issue success. On Railway connectivity loss allow current turn to finish, prohibit further triggers until explicit founder reauthorization, but never initiate a merge without the fresh online authorization check. Stop/revocation interrupts when received; if disconnected, remote stop cannot be guaranteed or acknowledged until connectivity is restored. No automatic recovery, queue/replay, or time/credit interruption. Preserve already persisted/available evidence; missing telemetry during disconnection is accepted for MVP, with no telemetry buffering or replay (M3 LLM-134). Reconnection for reporting/health is not authorization to resume work.

## 7. Persistence — logical data model

Eight approved core entities; fields below are candidate minimum schema, not DDL. Use stable IDs, UTC timestamps, foreign keys and audit correlation; no duplicate Linear/GitHub source of truth.

| Entity | Key fields/references |
|---|---|
| delivery_teams | id, issue ID, project/repo/cwd/target references, config/permission snapshot, state |
| attempts | id, dt_id, authorization reference, versioned machine-readable workflow/spec reference, current unique assignment and accepted-transition record, correction counters, start/end/state |
| sessions | id, attempt_id, role, app-server thread ID, bootstrap references, requested model and effort, logical state, credential reference (not secret), timestamps |
| commands | id, attempt_id where applicable, daemon_id, type, authorization/approval ref, idempotency key, payload, state, expiry, timestamps, result/evidence |
| approvals | id, founder identity, dt/attempt, action/target/revision binding, decision/revocation, timestamps |
| events | id, category/type, severity, correlation IDs, source, occurred/received times, sanitized JSONB payload, evidence refs |
| reports | id, issue/attempt, LOG/RETRO type, version, author, timestamps, Markdown TEXT, metrics JSONB, source refs, exact LOG version for RETRO, independent publication state |
| daemons | id, authenticated identity reference, health, last heartbeat, current assignment, connection state |

Relationship: DT 1:N attempts; attempt 1:N sessions/commands/approvals/events; daemon 1:N commands/sessions; reports reference their issue/attempt and evidence. Events include authenticated completion registration, assignment/handoff acceptance and audit metadata as appropriate; separate report persistence and comment publication outcomes; no additional core entity approved. Missing completion registration or report publication must be visible as incomplete/unknown, with no autonomous retry and no change to Done. Enforce one active DT and sequential role execution; preserve independent per-route correction counters and exact reviewed/final revisions. Agent status writes remain in Linear.

## 8. Validation and unresolved technical details

- LLM-125: approved authenticated comment-ID/content-hash binding and delivery transitions/evidence gates; see [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md). Implementation verification remains.
- LLM-126: approved event/report envelopes, redaction/retention, health UI and automatic post-delivery reporting; see [Observability Design](Observability%20Design.md). Interactive LOG/RETRO require scoped MCP evidence-read and report-write operations, including exact report-version references and authorized publication. Local agents use scoped evidence/report interfaces. Exact role-facing operation names/schema are M2 planning proposals; preserve the eight approved founder-facing tool names. Track completion registration, persistence and publication separately.
- LLM-127 covers positive and negative authorization, expired and duplicate commands, stop, connection loss, explicit resume and evidence. Reporting tests remain separate and optional.
- M2 PLAN: specify API schemas, migrations, auth provisioning, tests and installed app-server capability verification. Verify OAuth integration and runtime credential delivery; no direct deployment or access changes performed. Candidate route names, columns and transaction mechanics are proposals for implementation, not separate founder-approved design decisions.

No build or deployment authorized. All seven founder-approved decisions recorded separately in Linear.

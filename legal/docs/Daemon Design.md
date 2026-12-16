# Local daemon — MVP design

**Status:** Design approved and accepted by the founder, 15 December 2026 (LLM-124 complete). Planning artifact only; no implementation, installation, deployment or live execution authorized.

**Amendment:** 16 December 2026, founder-approved independent M1 Board improvements; see the living project design and owning Linear decision records.

**Authority:** [LLM-124](https://linear.app/ai-reference-library/issue/LLM-124), [living MVP design](Orchestrator%20MVP%20Design.md), [DT governance](../governance/DT.md), [PLAN](../roles/PLAN.md). The living design and founder decision comments govern conflicts.

## 1. Runtime and responsibilities

Minimal custom deterministic daemon with local Codex app-server. OpenClaw is not selected unless a material capability gap warrants a new founder decision. Automated PLAN correction runs through the same app-server. Owner-initiated planning may remain in ChatGPT.

| Resource | Approved boundary |
|---|---|
| Linear | Read issues and comments; agents own operational updates |
| Railway | Maximum feasible access within the Orchestrator project; founder retains deployment and other reserved authority |
| Codex app-server | Start/resume/interrupt/close sessions; receive events |
| Local project files | No direct access; pass working directory and configuration |
| GitHub | No direct access; agents perform repository operations |

Broad Railway access is not authorization for unapproved deployment, deletion, permission expansion or other reserved actions. LLM-123 approves dedicated daemon service-token authentication and session-scoped agent credentials, with exact platform provisioning subject to validation. No technical role-specific local isolation added for MVP. Do not confuse behavioral instructions with a security boundary.

## 2. Start, poll, dispatch, stop

- Start the selected local app-server and initialize the adapter; report readiness. No automatic system-start/recovery in MVP.
- Poll the hosted control plane exclusively through outbound REST (no direct PostgreSQL or MCP connection); send heartbeat and execution status. Approved configurable defaults: 2-second command polling, 15-second heartbeat, 45-second offline threshold and 45-second pending expiry. Railway persists command and execution records; see [Control Plane Design](Control%20Plane%20Design.md). No persistent Railway WebSocket, local inbound listener or offline command queue. Commands expire while unaccepted, including when the daemon becomes unavailable; no replay. Expiry never interrupts active execution.
- Accept authorized commands only. Correlate issue, DT, attempt, role and session; check recorded eligibility/identity and permitted routing, not substantive agent work. One globally active DT, one checkout, sequential active role work.
- Dispatch the required role with reference-based bootstrap and exact planned model/reasoning. Monitor addressed comments and app-server events. No direct file reads, git operations or operational Linear writes. Do not silently substitute models.
- Interrupt affected execution on founder stop/revocation; prevent further triggers. Report failures through Railway. No automatic retries of uncertain side effects.

## 3. Bootstrap envelope

Logical fields (not final wire schema): role; role-contract location; project/repository; local working directory; authorized target branch; Linear issue ID; governance/workflow and evidence references; planned model/reasoning; authorized permissions; founder instructions; DT, attempt, session and unique assignment correlation IDs, versioned machine-readable workflow reference. Agents retrieve artifacts and assemble context. Persist bootstrap references and identity in PostgreSQL. Resume with new instructions/findings/context changes and a fresh assignment ID even on the same thread. Do not pass raw credentials in prompts or logs. If a necessary reference or permission is missing, assigned agent reports the blocker.

## 4. Session adapter

Working = active turn; Idle = retained thread with no active assignment; Closed = intentionally ended for this workflow; Failed = unexpected interruption. These are logical Orchestrator states. One persistent Codex thread per role/attempt, reused for corrections. Close DEV/REV/QA when promoted to founder approval; integration uses a fresh DEV thread only after explicit approval. Retain evidence; closing does not imply deleting thread history. Runtime mapping must be verified.

Documentation-based candidate mapping, subject to the installed version:

| Operation | Candidate app-server interface |
|---|---|
| Initialize local client | Default stdio JSON-RPC; initialize/initialized |
| Create role context | thread/start; then turn/start |
| Continue retained role | thread/resume as needed; turn/start on the same thread |
| Interrupt | turn/interrupt; confirm execution actually stopped |
| Observe | Streamed notifications, including turn and item lifecycle |
| Close | End workflow ownership and use supported thread/session release; verify exact semantics |

These are proposed adapter mappings, not additional founder decisions or tested capabilities. Generate/inspect the installed version's protocol schema in a separately authorized feasibility step. Official documentation: https://developers.openai.com/codex/app-server ; https://github.com/openai/codex/blob/main/codex-rs/app-server/README.md . Default stdio is a candidate local transport, distinct from approved HTTP polling to Railway. Do not rely on an RPC response alone for success or assume start operations are idempotent. A reported app-server issue illustrates ambiguous retries: https://github.com/openai/codex/issues/67930 (unverified against our installed version).

## 5. Handoff and telemetry

Structured Linear comments: sender/recipient role, DT/attempt/session/assignment IDs, workflow version, outcome, requested action, evidence references; correlate with issue and actual assignment. Authenticated identity binding must not rely solely on text claiming a role or session. Accept at most one valid outcome and workflow transition per unique current assignment, not merely one per comment ID/hash. Reject stale prior-turn outcomes even in the same retained thread, retain sanitized audit records for LOG, and do not replay uncertain operations. Agents decide outcomes, apply approved labels before handoff and relinquish lifecycle ownership while idle. LLM-123 defines the authentication model. LLM-125 approves the active agent posting a structured Linear comment then registering its actual ID/content hash using its session credential. Route only matching authenticated, permitted, nonduplicate handoffs. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md). Verify actual session credential binding in M2.

Receive app-server events and forward sanitized activity/duration, model/reasoning, available token usage, command/tool calls/errors, transitions and agent outputs to Railway/PostgreSQL. Exclude secrets before transmission/persistence. Use the approved six-category event envelope and secret redaction in [Observability Design](Observability%20Design.md). No direct file tailing, offline telemetry buffer/replay or extra continuous LLM logger. Retain sanitized data during MVP. On verified merge/cleanup and Done, close the integration DEV session and run separate LOG then RETRO sessions sequentially. Both publish reports as issue comments and persist centrally without modifying delivery labels; both remain available on demand. Require verified completion registration for automatic initiation; track registration, persistence and comment publication separately. Trigger RETRO only using the exact persisted LOG ID/version. A missing or uncertain registration or report step remains visible without automatic retry or change to Done. Interactive ChatGPT reporting does not require the daemon to run the role.

## 6. Failure behavior

| Condition | Required behavior |
|---|---|
| Unexpected session failure | Halt affected DT; report failure to Railway |
| Founder stop or revocation | Interrupt active execution; prevent further triggers |
| Railway connectivity loss | Let current turn finish; no subsequent role triggering; do not initiate merge without fresh online authorization |
| Recovery/continuation | Explicit founder authorization; preserve available evidence and sessions |
| Uncertain side effects | Stop and report; never blindly repeat |
| Time/credit estimate exceeded | No automatic interruption |

No automatic restart, recovery or replay. If an already initiated merge is uncertain, verify its actual effect before continuation; no blind retry. A lost connection may prevent immediate reporting or delivery of a stop command; respect the LLM-123 expiry/authorization contract and LLM-126 accepted missing telemetry on connectivity loss. Preserve already persisted/available evidence; no buffering or replay in MVP. Report gaps without treating them as zero usage. Do not claim disconnected execution is remotely stoppable.

## 7. Remaining validation and dependencies

- LLM-123: approved HTTP/auth, command states/expiry, service layout, core persistence and candidate approval/identity binding. See [Control Plane Design](Control%20Plane%20Design.md); implementation validation remains.
- LLM-125: approved addressed outcomes, authenticated registration, sequential handoff, self-managed status/label semantics; see [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md).
- LLM-126: approved event/redaction/retention policy, automatic and interactive reporting, and health-only dashboard; see [Observability Design](Observability%20Design.md). Exact event coverage and runtime interfaces require M2 validation.
- S0 Validation (LLM-141–144): verify installed app-server initialization, model/reasoning selection, session creation/resumption, artifact access and sanitized event capture; live ChatGPT→Railway→daemon→Codex path with basic diagnostics; QA→PLAN→same QA thread with exactly one accepted transition per assignment; confirmed interruption, logical closure and safe handling of uncertain launch. Hold full implementation on an unresolved material feasibility gap. No live trial conducted.
- LLM-127: incorporate positive/negative acceptance tests and incremental build sequencing. Automatic restart/reconciliation remains LLM-119; offline queue LLM-128.

Founder accepted the completed planning artifact. LLM-123 defines the control-plane design; LLM-125/126 define delivery transitions and observability; local feasibility and capability checks belong to S0 before full implementation (LLM-141–144); PLAN specifies precise boundaries and dependencies before execution. No application code or infrastructure changed.

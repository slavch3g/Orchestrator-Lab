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

Working means an active turn. Idle means a retained thread with no active assignment. Closed ends ownership for this workflow. Failed records an unexpected interruption. These logical session states are separate from Linear phases. Verify the runtime mapping and retain evidence when closing sessions.

Use one persistent Codex thread per delivery role and attempt. Under the [QA role decision](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-751bf9bd-7775-4f5d-9397-954add05fb1f), retain QA1 for readiness, independent acceptance tests, their checklist and corrections. After REV passes where required, create a fresh QA2 thread for independent final verification. QA2 derives expected behavior from the approved specification and amendments before inspecting QA1’s suite for gaps. QA2 runs acceptance checks, applicable live validations and required final CI. Resume that same QA2 thread for reassessment, with a fresh assignment each time. Never reuse QA1’s thread for QA2. Keep the S0 QA trial actor separate. At promotion for founder merge approval, close the QA1, DEV, REV and QA2 delivery sessions that were opened. Integration uses a fresh DEV thread only after explicit approval.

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

Agents follow the [DT assignment checklist](../governance/DT.md#assignment-checklist). The addressed comment carries a first-line verdict, sender, intended recipient, workflow version, requested action, exact versioned attachment links and evidence. Correlate DT, attempt, session and assignment privately. The daemon transports the authorized reference after settlement. It never writes prompts or labels, opens project files or judges the verdict. The recipient retrieves the files under its own permissions. Active supervision routes through an assigned SUP, preserving the original handoff. A file upload or role label cannot trigger a turn. Authenticated identity binding must not rely solely on text claiming a role or session. Accept at most one valid outcome and workflow transition per unique current assignment, not merely one per comment ID/hash. Reject stale prior-turn outcomes even in the same retained thread, retain sanitized audit records for LOG, and do not replay uncertain operations. Agents decide outcomes and relinquish lifecycle ownership while idle. LLM-123 defines the authentication model. LLM-125 approves the active agent posting a structured Linear comment then registering its actual ID/content hash using its session credential. Route only matching authenticated, permitted, nonduplicate handoffs. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md). Verify actual session credential binding in M2.

Every issue assignment and delegation must require the recipient to retrieve, verify and follow the current founder-approved MVP Q20 procedure, its amendments and PLAN §9. Before handoff or pause, the outgoing role sets and verifies In Progress + Idle for authorized work awaiting an agent, or In Progress + For approval for a founder decision. Preserve the specific correction, blocker, CI, completion and In Review + Reviewed gates. The incoming role immediately sets and verifies Active role and the phase for its actual activity on takeover. Clear Active role on release. Keep at most one Agent phase, use general In progress if uncertain and preserve valid milestone, stage and Planned labels. Idle roles and the daemon never write lifecycle fields.

Route on authenticated evidence for the exact candidate and tested base. The active owner, DEV or QA1, runs required CI before opening one ready PR or updating that same PR. Require green results before publication and verified required PR checks before REV. Repeat the candidate gate after any pre-review change. A green QA1 test-only fix before REV goes directly to REV without resuming DEV. QA2 sends application findings to DEV and acceptance test findings to QA1. Final corrections return to retained QA2 with fresh applicable CI, without routine repeat REV. Enforce the [control plane’s per-route limits](Control%20Plane%20Design.md#delivery-routing). An owner fixing its own CI failure consumes no cross-role allowance.

Forward sanitized app-server activity, duration, requested model and effort, independently reported runtime values where available, usage, commands, tool calls, errors, transitions and agent outputs to Railway. Keep unavailable per-turn settings unknown under the [LLM-141 waiver](https://linear.app/ai-reference-library/issue/LLM-141/validate-installed-codex-app-server-model-selection-session-lifecycle#comment-9566268f-93ee-481e-a1f6-fb1577d26b13). Preserve reported discrepancies and reroutes for verification. Exclude secrets before transmission or persistence. Use the approved six-category event envelope and secret redaction in [Observability Design](Observability%20Design.md). No direct file tailing, offline telemetry buffer, replay or extra continuous LLM logger. Retain sanitized data during MVP.

On verified merge, cleanup and Done, close the integration DEV session and run separate LOG then RETRO sessions sequentially. Both publish reports as issue comments and persist centrally without modifying delivery labels. Both remain available on demand. Require verified completion registration for automatic initiation. Track registration, persistence and comment publication separately. Trigger RETRO only using the exact persisted LOG ID and version. A missing or uncertain registration or report step remains visible without automatic retry or change to Done. Interactive ChatGPT reporting does not require the daemon to run the role.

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
- S0 Validation (LLM-141–144) exercises installed app-server initialization, explicit supported model and reasoning requests, session creation and resumption, artifact access and sanitized event capture. Verify the live ChatGPT→Railway→daemon→Codex path, the probe’s QA→PLAN→same QA thread with one accepted transition per assignment, confirmed interruption, logical closure and safe handling of uncertain launch. Independent proof of each turn’s runtime model and effort is deferred to [LLM-145](https://linear.app/ai-reference-library/issue/LLM-145) in M2 / S5 — Post-MVP. Missing runtime settings alone do not block MVP. Hold on unsupported selections, missing explicit requests, reported mismatches, unresolved reroutes or other material feasibility gaps. No live trial conducted.
- LLM-127: incorporate positive/negative acceptance tests and incremental build sequencing. Automatic restart/reconciliation remains LLM-119; offline queue LLM-128.

Founder accepted the completed planning artifact. LLM-123 defines the control-plane design; LLM-125/126 define delivery transitions and observability; local feasibility and capability checks belong to S0 before full implementation (LLM-141–144); PLAN specifies precise boundaries and dependencies before execution. No application code or infrastructure changed.

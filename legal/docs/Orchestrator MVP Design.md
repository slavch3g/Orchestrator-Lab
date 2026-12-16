# Orchestrator MVP Design

**Status:** Living, founder-approved design baseline as of 16 December 2026, incorporating all 11 independent M1 Board improvement approvals and the [later reporting amendment](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8edae7cb-21b0-441a-9007-4ec6c4fee1c7). M1 accepted by the founder on 16 December 2026 ([decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-611c8451-b05f-4370-9059-74cc3229e759)); planning only, not implementation authorization.

**Scope:** Orchestrator MVP only. This document consolidates the approved requirements and design decisions, not implementation authorization or proof of feasibility. Open decisions and proposed parameters are marked explicitly.

## 0. Governance and maintenance

- Original discovery: [LLM-118 — Q1–Q33](https://linear.app/ai-reference-library/document/orchestrator-mvp-initial-design-requirements-q1-q33-9bc7cb03f21c). The founder supplied its complete Markdown export for reconciliation.
- Approved planning governance: [LLM-121](https://linear.app/ai-reference-library/issue/LLM-121), [PLAN.md](../roles/PLAN.md), amended on 15 December 2026.
- Approved delivery-governance decisions and clarifications: [LLM-122](https://linear.app/ai-reference-library/issue/LLM-122), including QA-first delivery, deterministic orchestration, bounded correction cycles, agent session retention, QA test-writing permission, DEV-led integration, execution prerequisites and no repeated REV after QA corrections.
- Further design: [Orchestrator planning — Milestone 1](https://linear.app/ai-reference-library/project/orchestrator-planning-54f8b8bf7d39); LLM-123 through LLM-127.
- Record every new founder-approved design decision immediately as a separate comment on its responsible Linear issue. General MVP-wide decisions without a specific issue belong in LLM-118. Preserve the historical requirements and comment records; avoid duplicates.
- During Milestone 1, update this living document to reflect each newly agreed design decision, including any superseded requirement, relevant cross-references and remaining open questions. Reusable role contracts remain under `legal/roles/`; keep project-specific restrictions in the MVP design, rather than hardcoding them into generic roles.
- The latest explicit founder-approved decision supersedes contradictory earlier wording. Do not silently interpret an unresolved proposal as approved. Planned specifications and approvals are not interchangeable. No application implementation, deployment or new execution authorization follows from editing this document.

## 1. MVP definition

A founder-controlled system that eliminates manual prompt/handoff copying and terminal commands across planning, delivery and retrospective analysis. PLAN prepares issue-specific workflows. A deterministic local daemon orchestrates the required agent sessions, monitors addressed Linear comments and supplies instructions; no mandatory SUP agent is needed. QA readiness and test preparation start every development issue; PLAN selects appropriate roles and verification for other issues. The selected roles execute within one issue-specific Delivery Team (DT), one selected repository and one checkout. Railway hosts FastMCP and PostgreSQL. GitHub PRs carry technical evidence, Linear issues and comments carry specifications and operational communications, and a read-only React dashboard shows health only. Founder retains control of execution authorization, scope, permissions, every merge and deployment. DEV performs authorized integration and cleanup. After registered verified DEV merge/cleanup, LOG and then RETRO automatically produce issue reports from centralized evidence; both also support interactive ChatGPT and on-demand local invocation.

## 2. Current requirements register (Q1–Q33)

The original numbering is preserved for traceability. The answers below incorporate the subsequent approved amendments; the original discovery remains historical evidence.

### Q1 — What minimum outcome is useful?

Cover issue definition, execution and retrospective analysis, including code quality. No manual copying of prompts, handoffs or normal-operation terminal commands. The founder remains responsible for reserved approvals rather than routine coordination.

### Q2 — Where and how do participants communicate?

Linear issue descriptions contain scope, requirements, acceptance criteria, execution prerequisites, permission requirements, role flow and execution configuration. Operational messages are comments with explicit sender/recipient and outcome, e.g. `[REV → DEV] CHANGES_REQUESTED`, with relevant PR/evidence and requested action. Detailed review findings belong in GitHub PRs. Record approved design decisions as separate comments under the responsible issue. PLAN may refine specifications within approved scope, including a bounded QA-requested correction; no execution agent may silently change scope. Scope changes require founder approval.

### Q3 — Must SUP mediate every handoff?

No. PLAN defines the issue-specific flow, allowed recipients and conditional transitions. The daemon monitors the issue, authenticates and validates addressed outcomes against the current assignment and permitted transitions, then triggers/resumes the permitted recipient. It orchestrates and routes outcomes; it does not substantively evaluate another agent's work or write operational Linear statuses and labels. Each sequentially active role manages those fields within its assigned authority before posting its addressed handoff. Prevent duplicates and unauthorized scope expansion. SUP is optional for exception handling, not a mandatory coordinator. A comment prefix, status or label alone is not authorization. Maintain a versioned machine-readable workflow and current assignment. Structured Linear handoffs include sender/recipient roles, DT/attempt/session/unique assignment IDs, workflow version, outcome, requested action and evidence references. Each invocation, including a resumed thread, gets a fresh assignment ID. Active agents post structured comments and register actual comment ID/content hash with Railway using session-scoped credentials bound to the assignment. Accept at most one valid outcome and workflow transition per assignment, beyond comment ID/hash deduplication. Retain sanitized stale/duplicate records for LOG; they never trigger work or reset counters. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md). Concrete wire encoding remains implementation work.

### Q4 — Who assigns agents?

After the founder authorizes an issue's delivery, the daemon selects and initializes the required roles according to the Planned workflow, without requesting repeated founder staffing approvals. QA readiness and test preparation are mandatory for development issues. For non-development issues, PLAN determines whether QA or other independent verification is needed. The daemon triggers only the roles needed during the DT cycle, not all roles at initialization; DEV is not universally required. Required verification gates remain applicable. SUP may be selected for an exception where appropriate. No automatic global scheduling or unauthorized self-assignment. Scope, permission increases, execution authorization and reserved approvals remain with the founder.

### Q5 — How are sessions managed?

Use one persistent session per role per issue during a delivery attempt. Retain the session idle after a handoff; resume it with new findings and changed context for corrections or subsequent verification. QA's readiness and final verification use the same session when available. Sequential active work does not prohibit retaining idle sessions. Approved logical session states: Working (actively executing), Idle (retained context awaiting instruction), Closed (intentionally terminated) and Failed (unexpected interruption). Map these to the installed Codex app-server protocol; these are Orchestrator states, not native API enum values. Monitoring should not require LLM calls; durable messages and evidence remain available. When the issue is promoted for founder approval, DEV, REV and QA sessions close before the founder decides. After explicit approval, initialize a new DEV session when needed for authorized merge and cleanup. Unexpected session loss stops the affected workflow and is reported as a failure through the control plane. If the founder revokes authorization, stop affected sessions and prevent further role triggering. Recovery or continuation requires explicit founder authorization. Preserve available evidence; no automatic restart or crash recovery, and do not blindly repeat uncertain operations. The daemon reports health and failures without modifying operational Linear status/phase fields or evaluating agent work.

### Q6 — Which roles exist?

| Role | Responsibility and boundary |
|---|---|
| PLAN | Independent planning; issue specification, workflow, readiness, bounded readiness corrections. No implementation or execution authorization. |
| QA | Mandatory initial readiness challenge, issue-branch preparation and test preparation for development issues; otherwise selected by PLAN where needed. Independent functional/acceptance/regression verification. Can write its assigned tests, not application code. |
| DEV | Implementation, corrections and own implementation tests; read/run but never modify QA-owned tests; authorized merge and cleanup after founder approval. |
| REV | Independent technical correctness, architecture, security, maintainability and test-quality review. Read-only with respect to tracked repository files. |
| SUP | Optional exception-handling/advisory role; no mandatory coordination, self-granted permissions or autonomous reserved decisions. |
| LOG | Factual metrics and evidence summary for the current issue only; automatic after successful merge/cleanup and available on demand. |
| RETRO | Evidence-backed improvement recommendations from exact persisted current LOG report version, raw evidence and relevant historical reports; automatic after LOG and available on demand. |

REV and QA have distinct responsibilities and independent evidence. Optional staffing never waives applicable verification gates. The reusable role contracts and DT governance are approved and published under LLM-122. Their approval does not authorize implementation.

### Q7 — Where are instructions stored?

Governance lives under `legal/`. Reusable Markdown role contracts live in `legal/roles/`: PLAN.md, DEV.md, REV.md, QA.md, SUP.md, LOG.md and RETRO.md. This project-specific living design lives in `legal/docs/Orchestrator MVP Design.md`. Retrieve approved project requirements, role contracts and later amendments when working on an issue.

### Q8 — Which agent runtime?

Local Codex for MVP delivery roles, using a minimal custom daemon with Codex app-server as the selected local execution substrate, subject to feasibility verification. PLAN supports owner-initiated conversational work in ChatGPT and authorized daemon-triggered specification refinement when QA identifies a blocker. Automated PLAN corrections also use local Codex app-server. LOG and RETRO support both local Codex sessions and interactive ChatGPT using the same role contracts and authorized centralized evidence interfaces. No new cloud-execution authorization follows. Keep the protocol independent of runtime. OpenClaw is not selected for MVP; reconsider only if a material capability gap emerges.

### Q9 — How does the founder control execution?

Railway hosts two services: a single application service (FastMCP for ChatGPT, REST for the daemon, read-only health API and React dashboard) and PostgreSQL. All interfaces share application logic and persistence. No separate worker, Redis or message broker in MVP. ChatGPT prepares founder-authorized commands through FastMCP. The daemon uses REST exclusively, with no direct database connection or MCP client. See [Control Plane Design](Control%20Plane%20Design.md). Founder-facing MCP tools: start_dt, stop_dt, resume_dt, approve, reject, get_status, request_report, get_report. The local daemon executes authorized orchestration commands, initializes/resumes/closes sessions and routes prompts. Linear remains the work/communication channel; MCP is the control plane. Secure authentication is required. The founder authorizes execution and reserved actions; normal delivery does not require additional approval of routine actions.

### Q10 — What happens when the daemon is offline?

The daemon polls Railway over outbound HTTP for authorized commands and sends heartbeats and execution status; no exposed local inbound ports or persistent Railway WebSocket connections required. Offline command queueing is excluded from MVP and deferred to M3 ([LLM-128](https://linear.app/ai-reference-library/issue/LLM-128)). Control commands require an available daemon; commands expire if the daemon becomes unavailable, with no automatic deferred delivery or replay. Preserve unique command IDs and online status/audit records. Approved online command states: Pending (awaiting online acknowledgment), Running (accepted and executing), Succeeded, Failed, Expired (unaccepted before expiry), Cancelled (withdrawn or stopped). Each command has a unique ID, timestamps, authorization reference and result. Pending requires online daemon; expired commands are never replayed. Command success is not issue completion. Detailed proposed API and deduplication contracts: [Control Plane Design](Control%20Plane%20Design.md). No automatic crash reconciliation in MVP.

### Q11 — Health and recovery?

Daemon heartbeats to Railway; PostgreSQL records last heartbeat and execution health. Basic sanitized diagnostics begin in S0/S1; the read-only React health dashboard arrives in S3. Approved configurable defaults: command polling 2 seconds, heartbeat 15 seconds, offline threshold 45 seconds, pending command expiry 45 seconds. Expiry applies only before acceptance, never to active execution. Automatic startup, reconnection/reconciliation and safe interrupted-session recovery are deferred to M3 ([LLM-119](https://linear.app/ai-reference-library/issue/LLM-119)). Offline queueing is also deferred to M3 (LLM-128), separately from startup/recovery. MVP must stop and report unexpected session loss. Founder stop/revocation interrupts active execution and prevents further role triggering. If Railway connectivity is lost, let the current agent turn finish but prohibit subsequent role triggering until explicit founder authorization. The current-turn allowance does not permit initiating a merge without a fresh live authorization check. Preserve available sessions and already persisted evidence. Missing communication/telemetry during disconnection is accepted for MVP; no telemetry buffering or replay (deferred to M3, LLM-134). Detailed detection, expiry and stop/report interfaces must be reconciled in LLM-123/124; automatic recovery is not MVP.

### Q12 — Dashboard permissions?

Read-only health indicators only. Commands through ChatGPT/MCP. Communication timelines, report display and additional dashboard controls are outside MVP.

### Q13 — What is a DT?

One issue-specific team, named by issue (e.g. DT-LLM-122), with one globally active DT. PLAN defines the workflow and required roles. Deterministic orchestration replaces the mandatory SUP. QA starts every development workflow; for other issues PLAN selects QA or other verification when needed. Agents join as needed during the cycle, without requiring every role at initialization. DEV is optional when no implementation is needed. Retain issue sessions for subsequent tasks as applicable. LOG and RETRO do not participate in delivery gates. After authenticated registration of successful DEV merge/cleanup and Done, run LOG then RETRO automatically in separate sequential reporting sessions; both are also available on demand. Reporting does not retain prior DEV/REV/QA sessions, alter delivery labels or reopen the issue. DEV, REV and QA sessions may be closed upon promotion for founder approval, before the decision. If merge/cleanup is required, a new DEV session may be initialized after explicit approval. DT ends after verified completion or is held/stopped according to founder decision. Batches are deferred.

### Q14 — How are agents initialized and delegation introduced?

The daemon triggers required role sessions as needed on authorized demand according to the Planned workflow; QA-first is mandatory for development, with QA or independent verification for other issues selected by PLAN. No requirement to initialize all roles upfront. PLAN defines model/role/configuration, and the daemon handles on-site needs and orchestration. Routine in-scope decisions and corrections do not require founder approval. Optional SUP defaults to advisory; any additional authority must be explicitly granted per DT. The earlier proposed delegation levels 0 advisory, 1 staffing, 2 coordination, 3 routine autonomy are not a finalized permission matrix and do not imply mandatory SUP or new authority. Agent role permissions are supplied in context for MVP; command authorization and exact daemon access: LLM-123/124. Never authorize merges automatically.

### Q15 — How are permissions scoped?

Per DT, with founder-controlled authority and advisory SUP default. PLAN records required execution prerequisites, permissions and restrictions in the Planned issue; recording requirements does not grant authority. The daemon holds on-site needs and coordinates actual runtime validation; no routine reapproval of already authorized work. For MVP, role-specific agent permissions are enforced behaviorally through each agent's supplied context/instructions, not additional local file/tool restrictions or workspace isolation. This is not a technical security boundary; monitor violations. Control-plane authentication, command authorization and permitted workflow transitions remain requirements. No agent self-escalation. Daemon access: read Linear issues/comments (no operational status/label writes); maximum feasible access within the Orchestrator Railway project, preserving founder-reserved deployment authority; Codex app-server initialize/resume/interrupt/close sessions and receive events; no direct GitHub or local project-file access. Founder OAuth, dedicated daemon service token and session-scoped agent credentials are approved in LLM-123. Broad Railway project access remains subject to founder-reserved authority; exact platform credential provisioning requires implementation validation.

### Q16 — How are identities authenticated?

One shared Linear integration identity for MVP. Founder via ChatGPT uses OAuth, daemon uses a dedicated service token, and each agent uses revocable session-scoped credentials bound to role, DT, issue, attempt and session. Agent credentials cannot authorize founder-only actions; exclude credentials from prompts and logs. Individually authenticate agent identities. Verify actual sender/assignment and permitted transition rather than trusting a role prefix; record privileged operations and prevent duplicate processing. Separate Linear identities deferred ([LLM-120](https://linear.app/ai-reference-library/issue/LLM-120)). Approved authentication model and candidate binding contract are in [Control Plane Design](Control%20Plane%20Design.md); exact implementation and transition binding require verification with LLM-125/M2.

### Q17 — Workspace isolation and concurrency?

One active DT globally, one selected repository, one checkout, no worktrees or additional workspace isolation. Active role work is sequential; independent sessions, not independent environments. DEV owns application implementation. QA may write and correct its own assigned tracked tests, but not application code. DEV must not modify QA-owned tests. QA documents any test correction and performs applicable re-verification. REV may inspect/run tests and report findings but not modify tracked files. LOG/RETRO are read-only with respect to implementation and planning records. The founder accepts the baseline residual shared-workspace risk; monitor violations. Role-specific test/file boundaries are stated in agent context for MVP; no additional technical workspace isolation or local permission enforcement is required.

### Q18 — Git and delivery workflow?

Founder chooses the target branch per issue; PLAN must explicitly record it in every applicable Planned issue before readiness is granted. Never assume develop. Target changes require founder approval. Where implementation is required, preserve the issue-branch/PR workflow. QA challenges the issue and prepares branch llm-XXX from the founder-approved target before writing tracked tests. QA commits its initial tests before DEV starts and hands over the branch, baseline/test revision, test suite and readiness findings. DEV continues on that branch, creates one draft PR per issue, records implementation/test evidence there, and marks the same PR ready before REV handoff (or next applicable verification if REV omitted). All corrections use the same PR. REV records technical findings and QA records verification results in the PR; Linear holds concise operational outcomes and evidence links. Advisory findings go to the required delivery role. Non-development issues follow their specified role workflow; QA or independent verification is included when PLAN determines it is needed, without an unnecessary DEV or merge. Blocking readiness findings go to PLAN for bounded correction and return to QA. DEV considers QA findings and implements; required CI passes before handoff to REV. If DEV suspects a defective QA-owned test, request bounded QA investigation through independent DEV→QA counter. QA alone corrects the test as needed, documents the reason and new test revision, and itself reruns required CI before returning evidence and control to DEV; DEV reassesses without re-running CI solely for that completed correction. DEV remains responsible for required checks on its later changes. Unresolved blocker or unavailable correction route escalates. REV conducts required independent review; QA executes independent verification; changed candidates require fresh applicable CI before founder approval. Final QA CI failure routes to DEV using the existing QA→DEV allowance, then directly back to QA; exhausted allowance blocks and escalates. No separate CI counter or agent. Changes requested by REV return to DEV then REV. Changes requested by QA after implementation return to DEV then directly to QA, without automatic repeated REV. Preserve actual reviewed revision and final candidate as distinct evidence, bound to the tested base revision. DEV squash merges only after explicit founder approval and performs cleanup. Non-development issues need no branch or PR unless scope requires it. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md) for the approved branch/PR and gate conventions.

### Q19 — Merge authority?

Explicit founder approval for every PR merge. No pre-authorized merges. When required gates pass and work is promoted for founder approval, DEV, REV and QA sessions close before the founder decides. For a required merge, final QA handoff records PR ID, target branch, tested base SHA, final candidate (head) SHA, actual REV-reviewed SHA (or not applicable), QA/CI results and advisory findings. QA promotes to In Review + Reviewed after all applicable gates pass. Explicit approval binds exact head SHA, target branch and tested base SHA and permits a fresh DEV integration session. If either revision changes before merge, pause, revalidate affected review/QA/CI evidence, and QA requests renewed founder approval under authorized continuation. No reset of correction counters. DEV performs a fresh successful online control-plane authorization check immediately before initiating the merge; no initiation while offline, revoked, invalid or uncertain. A head-only constraint does not guarantee base freshness; validate concrete race controls. If a merge is already in flight, cancellation cannot be guaranteed; verify its actual effect, hold on uncertainty, and never blindly retry. DEV squash merges only the approved combination, switches to and synchronizes the target, deletes local/remote issue branches and verifies integration and cleanup before marking Done and clearing active phase. A cleanup failure after merge is reported without repeating the merge. Following successful merge and verified cleanup, DEV marks Done, clears its phase, authenticates completion registration and closes its session; automatic LOG then RETRO reporting follows registered completion independently of delivery status. Daemon does not execute repository operations. Rejection records a control-plane hold. If delivery sessions have closed, founder or ChatGPT acting on explicit founder instructions updates Linear to In Progress + Blocked; if write fails the hold persists pending manual reconciliation. Daemon remains read-only. No automatic restart; new attempt requires explicit founder authorization and only then fresh correction counters. Done requires verified integration and cleanup where applicable, or satisfaction of the specified non-implementation acceptance criteria and applicable approvals. Deployment also requires founder approval.

### Q20 — Linear lifecycle and labels?

Use founder-approved procedure and latest amendments; never invent labels or silently deviate. Apply at most one active Agent phase, preserve applicable roadmap/provenance and milestone labels. General `In progress` is the fallback when the correct active phase is uncertain.

MVP uses self-managed agents. The active assigned role updates permitted issue status and phase, verifies its updates and posts its addressed outcome/handoff before becoming idle. Idle roles do not write lifecycle fields. The next role takes ownership on activation. PLAN owns specification and Planned readiness changes, including during bounded specification corrections. Automatic and on-demand LOG/RETRO do not modify the source issue's delivery status or labels. Both attach issue reports as comments; report failure never reopens completed delivery. The daemon monitors comments and triggers, resumes or closes sessions; operational tracker updates belong to agents, not the daemon. Narrow exception: after sessions close and founder rejects, founder or explicitly instructed ChatGPT applies In Progress + Blocked; control-plane hold persists on failed tracker update until manual reconciliation. Retain authenticated authorization and permitted-transition checks. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md) for approved ownership and candidate failed-write handling. Do not trigger the next assignment from an incomplete or unauthenticated handoff.

| Situation | Status | Agent phase |
|---|---|---|
| Awaiting planning | Backlog | None |
| Active planning | In Progress | Investigating |
| Awaiting required founder design decision (including PLAN refinement thresholds) | In Progress | For approval |
| Planning or exhausted-correction blocker | In Progress | Blocked |
| Specification ready for delivery | Todo | None |
| Active delivery | In Progress | Appropriate existing phase |
| Corrections pending after REV or QA request | In Progress | Changes requested |
| Applicable REV/QA and required CI gates passed; awaiting merge approval | In Review | Reviewed |
| Founder rejection after sessions close | In Progress | Blocked |
| Approved integration/cleanup | In Progress | Clean-up for active cleanup |
| Verified completed delivery or completed approved planning-only work | Done | None |

Other approved active phases: Coding, Debugging, Testing, Verifying, CI, Idle, Reviewing, Changes requested, For approval and Clean-up as applicable. Preserve existing labels; no batch-specific Succeeded intermediate state. Planning-only completion requires design artifacts and applicable founder approval, not a delivery PR merge.

Apply `Planned` only when PLAN validates specification readiness. Preserve it through delivery and completion; remove on material changes requiring replanning and restore after validation. It does not imply execution authorization or resolved dependencies. M1 (Define MVP, #F9E79F), M2 (Build MVP, #F4D03F), M3 (Post-MVP improvements, #B7950B) are mutually exclusive milestone classification labels, independent of Agent phase and Planned. Use the actual milestone and leave milestone-less issues unclassified. M2 uses the separate founder-approved single-select Implementation Stage group: S0 — Validation (early feasibility), S1 — Foundation, S2 — Delivery, S3 — Observability, S4 — Validation (end-to-end acceptance). Apply one appropriate stage to each M2 issue and its applicable subissues; preserve milestone, Planned and Agent phase labels. Stage classification does not authorize execution. S0 validates critical feasibility before full implementation; otherwise stage classification is not a rigid all-to-all issue dependency barrier. Exact issue dependencies belong to PLAN after M1.

When QA or REV requests corrections, replace Reviewed (if present) with Changes requested and use In Progress while corrections are pending. Use the appropriate active phase when work resumes. Reviewed is reserved for the founder approval gate once all applicable verification passes; do not misrepresent it as evidence that REV inspected the final candidate. Final QA must distinguish actual REV-reviewed SHA from final candidate and verify required QA/CI on the final candidate. Founder approves exact head SHA, target branch and tested base SHA; head/base movement requires pause and revalidation of affected evidence before QA requests renewed approval. No automatic repeat REV after ordinary QA-driven DEV corrections; disclose actual reviewed revision.

REV and QA report evidence-backed outcomes: PASS (all applicable criteria satisfied, no remaining findings), PASS_WITH_NOTES (only advisory findings remain and all applicable criteria are satisfied), CHANGES_REQUESTED (blocking findings and correction available), or BLOCKED (required verification cannot be completed or blocking findings remain after exhaustion). These are handoff outcomes, not additional labels. Apply the existing approved status/phase procedure. Exact outcome-to-state mapping belongs to LLM-125.

### Q21 — Correction limit?

One generally configurable `correction_cycle_limit`, initially **1**, applies to every correction route. Maintain independent counters for each applicable route within the same authorized attempt (QA→PLAN, DEV→QA for QA-owned test defects, REV→DEV, QA→DEV); not a shared pool and not separate configuration values. One cycle = one request, recipient correction, and requesting role's reassessment. At the limit, the reviewer may comment but may not request another correction on that route. Reassessment is not an extra correction. Do not reset counters merely by revisiting a step/resuming a session. Remaining blocking findings: record evidence, stop automatic corrections, In Progress + Blocked, escalate to founder. Advisory findings do not prevent progression. Fresh counters only for a newly authorized attempt. Do not interrupt productive work due to an arbitrary time/credit threshold.

### Q22 — Who collects and analyses logs?

Continuously collect available operational evidence from Codex app-server events, control records and authenticated handoffs without extra reporting by DEV/REV/QA. Six categories: Session, Execution, Usage, Delivery, Authorization and Health. Use a common envelope with unique event ID, timestamp, category/type, correlation IDs, source, severity and JSONB payload. Daemon forwards sanitized events via REST to Railway/PostgreSQL; no direct file tailing or continuous LLM logger. Exclude credentials/secrets before transmission; preserve as much remaining evidence as possible. Connectivity loss may lose telemetry; no buffering/replay in MVP. LOG summarizes only the current issue, factually, after verified merge/cleanup or on demand. RETRO follows LOG. See [Observability Design](Observability%20Design.md); actual event coverage requires M2 validation.

### Q23 — Where are logs and reports stored?

PostgreSQL owns eight core entities: delivery teams, attempts, sessions, commands, approvals, events, reports and daemons. It owns raw session logs and structured telemetry. Linear and GitHub remain authoritative for issue specification/status and source/PRs; persist only required references and execution context rather than duplicate their data. Redact secrets before transmission. Correlate issue/project/DT/agent/role/session IDs. LOG queries by issue number/ID; no local filesystem dependency for reporting. Reports stored as versioned Markdown TEXT and structured metrics JSONB with IDs, author/time and evidence references. Binary/PDF storage unnecessary initially. Retain sanitized events and reports throughout MVP; automated retention/archival is M3 (LLM-135).

### Q24 — How are reports accessed?

PostgreSQL stores versioned reports; MCP provides authorized evidence and report access. LOG and RETRO attach their issue-scoped reports as comments without changing status or labels. Both can run directly in ChatGPT or via local Codex using scoped evidence-read/report-write operations separate from the eight founder-facing MCP tool names (concrete role-facing schemas for M2 PLAN). Automatic LOG then RETRO follows registered verified DEV cleanup, with delivery already Done. Track completion registration, report persistence and comment publication separately. RETRO depends on the exact persisted LOG ID/version; missing LOG persistence stops dependent RETRO, while failed LOG comment publication does not erase the stored report. Missing comment/registration remains incomplete or failed reporting, not failed delivery. No automatic retries or replay. Test reporting separately and optionally under Q32. Delivery evidence remains mandatory. Dashboard is read-only health: daemon connectivity/heartbeat, current DT/agent, session states/duration, command status, latest errors/blockers. No controls, report browser, historical analytics or configuration UI.

### Q25 — What does RETRO do?

RETRO is a report-only role that uses the exact persisted current factual LOG report version as its primary summary, relevant raw evidence and historical LOG/RETRO reports to analyze estimated versus actual time, resource use by role/model, recurring defects, corrections, bottlenecks and improvement opportunities. It may analyze multiple deliveries on demand. Distinguish findings, inferences, recommendations and limitations. Prioritize improvements; founder approval is required before recommendations become governance changes or implementation tasks. LOG is current-issue only and factual, not prescriptive. Both persist versioned Markdown/JSONB reports and publish issue-scoped reports as comments. Neither edits implementation, specifications, delivery labels or governance.

### Q26 — What is PLAN?

A reusable planning role independent of implementation and execution authorization. It supports individual issues and broader requirements decomposed into milestones and issues. It may also be invoked by the authorized workflow for bounded QA readiness corrections.

- Autonomous within approved scope: investigate, challenge, read technical evidence, create/refine issues and sub-issues, manage priorities, dependencies, estimates and acceptance criteria; routine planning does not require repeated owner approval.
- Owner reserves scope changes, material unresolved trade-offs, governance, implementation authorization, merges and deployments. PLAN does not initialize DTs, write application code or grant permissions.
- Simulated Planning Board: Product, Architect, Engineer, Quality, Risk; chaired by PLAN. For complex decisions, evaluate from these perspectives, challenge disagreements and consolidate alternatives/risks. No majority vote overrides a material objection. Founder decides unresolved trade-offs. Independent multi-agent Board is post-MVP; actual independent investigation only if approved.
- When material ambiguity remains, ask one question at a time with visible resolved/total and percentage. Integrate and record each answer. During automated correction, resolve permitted refinements autonomously; return an explicit approval-required outcome and use In Progress + For approval for owner-reserved questions; genuine blockers/exhausted correction use In Progress + Blocked.
- Workflow: gather context, identify uncertainties/existing work, challenge feasibility, resolve material decisions, decompose and sequence, specify and estimate, maintain and verify tracker records. Use sub-issues for interdependent decomposition of an existing parent. If any XYZ digit is 8, PLAN must continue planning by decomposing the issue into individually estimated sub-issues; founder approval of the decomposition is required before delivery proceeds. Parent completion requires mandatory children and parent acceptance.
- During a bounded QA→PLAN correction, PLAN assesses the revised specification, workflow, prerequisites and permission requirements, and recalculates time and XYZ estimates. PLAN compares each revised digit with its originally authorized value on the ordered scale 0, 1, 2, 3, 5, 8. An increase of at least two positions in any digit, any digit equal to 8, scope changes or permission increases requires founder approval before further execution; use In Progress + For approval and pause delivery at its current workflow step, resume on approval. Exhaustion/genuine blockers use In Progress + Blocked. Otherwise proceed within approved scope and correction limits. PLAN posts the appropriate outcome and evidence; the daemon routes it without substantively validating PLAN's work.
- A Planned issue includes objective, scope/exclusions, context/evidence, prerequisites, dependencies, required permissions, versioned machine-readable role flow and conditional outcomes, correction/session policy, approval gates, context requirements, testable acceptance criteria, expected REV/QA evidence, per-role model/reasoning/time and total estimate, XYZ score, blockers and the explicit founder-approved target branch where applicable. Actual runtime validation belongs to the authorized execution mechanism, not a mandatory SUP.
- Review [PLAN.md](../roles/PLAN.md) for the full reusable contract. Apply applicable labels, document decisions in the owning issue, and verify records.

### Q27 — PLAN runtime exception?

Interactive PLAN operates in ChatGPT through Linear. An authorized QA blocking finding may trigger a PLAN role session through the daemon. This amends the earlier ChatGPT-only invocation rule. Automated PLAN corrections use local Codex app-server under LLM-124. LOG and RETRO also support interactive ChatGPT and local Codex under LLM-126. Installed-runtime and tool availability require M2 verification; unauthorized cloud delivery is deferred.

### Q28 — How is project configuration supplied?

No separate project registration interface in MVP. Founder supplies issue identifier, GitHub repository, local path, authorized permissions and additional instructions for authorized execution. PLAN records the explicit founder-approved target in every applicable Planned issue; execution must use that target. PLAN records prerequisites and permission requirements in the issue; the daemon holds on-site needs and coordinates session invocation. Persist essential configuration in PostgreSQL for attribution and control-plane authorization. Configuration transport, runtime checks and daemon access boundaries remain for LLM-123/124; no mandatory SUP context relay.

### Q29 — How is agent context assembled?

At initialization supply a lightweight reference-based bootstrap prompt: role and contract location, project/repository/local working directory and target branch, Linear issue identifier, governance references, planned model/reasoning, authorized permissions, founder instructions, DT/attempt/session and unique assignment identifiers, current workflow version and relevant artifact references. The agent retrieves the issue description, comments, workflow and other referenced materials and assembles its own context. Each role knows responsibilities, expected outputs and allowed recipients. Agent gathers required artifacts using authorized tools. Persist bootstrap/context references and session correlation in PostgreSQL; ordinary resumption provides only new instructions, findings and relevant changes. Founder additions cannot silently override governance.

The daemon orchestrates sessions and passes prompts; it must not directly access codebase or local-machine files or perform merge/cleanup. It holds on-site needs. Approved access and reference-based context delivery are specified in LLM-124. Pass the working directory/configuration to Codex without inspecting repository contents. Agents retrieve their own materials; the daemon does not read or interpret them. Exact runtime checks, identity binding and protocol mappings require feasibility verification and reconciliation with LLM-123/125.

### Q30 — Who selects models?

PLAN chooses the most resource-efficient capable available model and reasoning level per applicable role, records these in the issue description, and estimates role execution time. The authorized deterministic execution mechanism consumes configuration and validates availability, reporting unsupported settings rather than silently substituting. No fixed model defaults approved.

### Q31 — Estimates and budgets?

PLAN assigns a three-digit story-point code `XYZ`: X technical complexity, Y execution effort, Z uncertainty. Independently choose each from 0, 1, 2, 3, 5, 8.

| Digit | Complexity | Effort | Uncertainty |
|---:|---|---|---|
| 0 | None | None | None |
| 1 | Trivial | Minimal | Negligible |
| 2 | Simple | Small | Low |
| 3 | Moderate | Moderate | Moderate |
| 5 | Complex | Substantial | High |
| 8 | Very complex | Extensive | Extreme |

Preserve leading zeros (e.g. 013). Use native tracker estimate only if it can faithfully represent the code; otherwise put the exact code in the issue description. Do not add these codes as conventional scalar story points. Assign XYZ, select model/reasoning per role, estimate time per role considering score and model, and calculate total estimated time. If any digit equals 8, PLAN must continue by decomposing the issue into sub-issues with their own XYZ codes, time estimates, model/reasoning configuration and explicit dependencies; obtain founder approval of the decomposition before delivery. An unsplit maximum-weight issue is not execution-ready. During QA→PLAN corrections, recalculate time and XYZ; a rise of at least two ordered scale positions in any digit relative to the originally authorized estimate requires founder approval (e.g. 2→5, 3→8). A single step to 8 also requires approval under the decomposition rule. Scope and permission changes remain reserved decisions. No additional approval is required for smaller in-scope adjustments within the correction limit. PLAN does not estimate credits. Historical data-based estimation calibration is deferred. Actual measurable usage is collected. Estimates are informational, not caps; no automatic mid-operation time/credit interruption.

### Q32 — MVP acceptance?

Demonstrate real planning and a Planned specification, founder-authorized DT initialization via ChatGPT/MCP, deterministic QA-first execution with bounded QA → PLAN correction where needed, authenticated Linear/GitHub handoffs, retained sessions, applicable review, QA and CI, founder-approved DEV merge, verified cleanup and Done. Demonstrate an accurate health-only dashboard and disclose gaps during disconnection.

**Delivery threshold.** Complete three consecutive eligible real development issues. Lock eligibility and order up front. Record every attempt, failure and intervention. Require at least one successful bounded correction that changes an artifact and passes reassessment. A delivery failure or routine manual assistance with prompts, handoffs or terminal commands resets the streak. Normal reserved founder decisions remain permitted.

**Controlled delivery failures.** Test blocking findings and correction exhaustion, unexpected session loss with a halt and visible failure, revocation preventing further execution, explicit authorization for continuation, online command authorization and context-based role restrictions. Cover head and base movement, offline merge refusal, rejected approval, QA test correction and stale assignments on a retained thread. Offline queueing and technical local permission isolation remain excluded.

**Separate optional reporting test.** Automatic LOG then RETRO after Done and interactive reporting remain S3 features. Test their execution, storage, publication and partial failures separately if desired. Skipping or failing this test, missing a report or report comment, or losing the post-Done registration leaves MVP acceptance, the streak, Done and labels unchanged. Authenticated delivery handoffs and their supporting evidence remain mandatory. See [MVP Acceptance and Roadmap](MVP%20Acceptance%20and%20Roadmap.md) for all 33 requirements and the optional test in §4.1. Runtime acceptance remains untested.

Early feasibility S0 (LLM-141–144) validates the actual integrated control path, installed Codex app-server capabilities, an authenticated QA → PLAN → same QA thread handoff with a fresh assignment ID on each activation and confirmed interruption/closure before full implementation. S4 remains final end-to-end acceptance. See the roadmap for the five stages and their distinct evidence.

### Q33 — What is excluded?

Concurrent DTs, worktrees/additional workspace isolation or technical local agent-permission enforcement, batches, offline command queueing (LLM-128), telemetry buffering/replay (LLM-134), automated retention/archival (LLM-135), automatic startup/crash recovery, separate Linear identities, unauthorized cloud execution, automatic merge authorization, and dashboard features beyond health. Automated PLAN invocation uses local Codex app-server; independent multi-agent Planning Board and historical estimate calibration are deferred. Revisit deferred scope after MVP acceptance.

## 3. Current workflow diagrams

Diagrams are conceptual governance, not executable schemas. PLAN specifies the issue-specific selected roles and allowed transitions; required gates cannot be skipped.

### 3.1 Components and ownership

```mermaid
flowchart TD
 F[Founder via ChatGPT] -->|OAuth| MCP[Railway application: FastMCP]
 F --> P[Interactive PLAN]
 P --> L[Linear: issues and comments]
 MCP --- REST[Same service: REST API]
 REST --- HAPI[Same service: read-only health API]
 MCP <--> DB[(Railway PostgreSQL)]
 REST <--> DB
 HAPI --> H[React health dashboard]
 DB --> HAPI
 D[Local daemon: session orchestration] <-->|Outbound REST polling| REST
 D --> C[Local Codex app-server]
 C --> A[Authorized role sessions]
 A <--> L
 A <--> G[GitHub: source and PR evidence]
 A --> W[One local repository checkout]
 C -->|Streamed session events| D
 D -->|Redacted event ingestion| REST
 D -->|Heartbeat and command state| REST
```

Linear owns specifications and operational messages. GitHub owns source/PR evidence. PostgreSQL owns commands, identities, sessions, logs and reports. The daemon has read-only issue/comment access to Linear, no direct repository or local project-file access, and broad Orchestrator Railway project access subject to founder-reserved actions. Telemetry flows through app-server and control-plane events; approved logical contracts are in [Observability Design](Observability%20Design.md); implementation coverage remains unverified.

### 3.2 Issue-specific delivery and correction flow

```mermaid
flowchart TD
 P[PLAN: Planned issue and workflow] --> A[Founder authorizes attempt]
 A --> S[Select issue-specific workflow]
 S -->|Development: QA mandatory| Q[QA: challenge readiness, prepare branch and tests]
 S -->|Non-development| N[Invoke needed roles per workflow]
 Q -->|Ready: implementation needed| D[DEV: implement on QA-prepared branch with QA findings]
 Q -->|Ready: no implementation needed| N
 N -->|Acceptance criteria and applicable approvals met| E[Done]
 N -->|Blocking finding| B
 Q -->|Blocking and counter available| PL[PLAN: refine within approved scope]
 PL -->|In-scope refinement within thresholds| Q
 PL -->|Approval required: estimates, decomposition, scope or permissions| PA[Pause: In Progress + For approval]
 PA -->|Founder approval| Q
 Q -->|Blocking and limit exhausted| B[Blocked: founder decision]
 D -->|Suspected QA-owned test defect; allowance available| TQ[QA corrects as needed and runs required CI]
 TQ -->|Evidence and corrected revision| D
 TQ -->|Unresolved blocking finding| B
 D -->|Required REV; PR ready| R[REV: technical review]
 D -->|No REV required by workflow| V[QA: final verification]
 R -->|PASS / PASS_WITH_NOTES| V
 R -->|Changes and counter available| RD[Resume DEV: REV corrections]
 RD --> R
 R -->|Blocking and limit exhausted| B
 V -->|Changes and counter available| QD[Resume DEV: QA corrections]
 QD -->|No repeated REV| V
 V -->|Blocking and limit exhausted| B
 V -->|PASS / PASS_WITH_NOTES| CI[Required CI evidence]
 CI -->|All required gates pass| C[Promote for approval; close DEV, REV, QA]
 CI -->|Unresolved blocking failure| B
 C --> F[In Review + Reviewed: founder merge approval]
 F -->|Approve exact head/base| M[New DEV session: live authorization, merge and cleanup]
 M -->|Head/base changed before merge| RE[Hold; revalidate affected evidence]
 RE --> C
 M -->|Verified integration and cleanup| E[Done]
 E -->|Successful DEV merge and cleanup only| LG[Separate LOG session: factual issue report]
 LG -->|Exact persisted LOG version| RT[Separate RETRO session: recommendations]
 LG -.->|Comment and persist| RP[Reporting artifacts only]
 RT -.->|Comment and persist| RP
 M -->|Blocked or uncertain effects| B
 F -->|Reject with feedback and new authorization| A
 F -->|Reject: founder or explicitly instructed ChatGPT updates tracker| B
```

QA readiness, DEV-requested QA-owned test defect investigation, REV and final QA use independent per-route counters with the same configured limit. A return to a previous step never resets a counter. The daemon validates outcomes and routes sessions; DEV performs code changes and integration. CI failure routing and final evidence follow [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md); concrete transition encoding is an M2 implementation-validation prerequisite. Optional SUP handles approved exceptions. Automatic LOG then RETRO follow successful merge/cleanup outside delivery completion; reporting does not change Done or labels. On-demand/interactive reporting remains available.

**Known residual risk:** After QA-driven DEV corrections, the final candidate may contain changes not covered by the earlier REV. Do not claim independent technical review of a revision that REV did not inspect. Final QA and required CI still apply. The founder receives the actual evidence; final QA evidence and exact head/target/tested-base approval follow [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md).

### 3.3 Session lifecycle and handoffs — QA-selected example

```mermaid
sequenceDiagram
 participant D as Daemon
 participant Q as QA
 participant P as PLAN
 participant V as DEV
 participant R as REV
 participant F as Founder
 D->>Q: Initialize role + issue context
 opt Blocking readiness findings; counter available
 Q->>D: QA to PLAN: changes requested
 D->>P: Initialize bounded correction
 P->>D: PLAN outcome: revised specification and estimates
 Note over P,D: If approval threshold or reserved decision is reached, pause and escalate; otherwise route to QA
 D->>Q: Resume QA with changes if permitted
 end
 Q->>D: Readiness outcome + branch, baseline/test revision, tests/findings
 alt Implementation required
 D->>V: Initialize DEV
 opt Suspected QA-owned test defect; allowance available
 V->>D: DEV requests QA investigation
 D->>Q: Resume QA to correct test and run required CI
 Q->>D: Corrected test revision and CI evidence, or blocker
 D->>V: Resume DEV on permitted passing outcome
 end
 V->>D: DEV to REV: implementation and ready PR
 opt REV required
 D->>R: Initialize REV
 opt REV correction permitted
 R->>D: REV to DEV: changes requested
 D->>V: Resume DEV
 V->>D: DEV to REV: corrected
 D->>R: Resume REV
 end
 R->>D: REV pass
 end
 D->>Q: Resume QA for verification
 opt QA correction permitted
 Q->>D: QA to DEV: changes requested
 D->>V: Resume DEV
 V->>D: DEV to QA: corrected
 D->>Q: Resume QA directly
 end
 Q->>D: QA pass and evidence
 Note over D,Q: Required CI and other gates must pass
 D->>D: Close DEV, REV, QA after agent promotes for approval
 D->>F: Request merge approval
 F->>D: Explicit approval for head, target and tested base
 D->>V: New DEV: fresh online authorization, verify head/base, merge and cleanup
 V->>D: Verified completion evidence, Done and authenticated completion registration
 D->>D: Close integration DEV session
 Note over D: Separate LOG then RETRO reporting; no delivery lifecycle changes
 else Non-implementation workflow
 D->>D: Trigger only needed roles; verify applicable acceptance and approvals
 end
```

Operational handoffs occur through validated Linear comments; the diagram abstracts transport. Each active role completes its own permitted status and phase updates before handing off. Retained sessions wait idle without lifecycle writes. If a blocking finding remains after its permitted correction, stop and escalate rather than following the success path.

### 3.4 Command and reporting lifecycle

Approved online command states: Pending → Running → Succeeded/Failed/Cancelled; Pending may instead become Expired/Cancelled. Pending is limited to online acceptance and expires after 45 seconds by default. Offline queueing is M3 (LLM-128); no replay in MVP. Cancellation of active work requires confirmed stop, not merely a request. See the candidate transition contract in [Control Plane Design](Control%20Plane%20Design.md). Logical session states: Working, Idle, Closed, Failed. Unexpected failure halts the DT; connection loss permits only the current turn to finish, with no further triggering until founder authorization.

```mermaid
flowchart LR
 S[Codex app-server events] --> T[Daemon capture and redaction]
 T --> API[Railway REST]
 D[Daemon heartbeat] --> API
 API --> DB[(PostgreSQL)]
 DB --> H[Health dashboard]
 F[Founder] --> M[MCP request]
 M --> O[Interactive or local on-demand LOG/RETRO]
 DB --> O
 X[Verified merge/cleanup and Done] --> CR[Authenticated completion registration]
 CR --> LG[Automatic LOG: current issue facts]
 LG -->|Exact persisted LOG version| RT[Automatic RETRO: current LOG and history]
 DB --> LG
 DB --> RT
 LG -->|Versioned report| DB
 RT -->|Versioned report| DB
 O -->|Versioned Markdown and JSONB| DB
 DB -->|Retrieve via MCP| F
 LG --> L[Linear issue report comments]
 RT --> L
 O -->|Issue-scoped report| L
```

## 4. Milestone 1 remaining design ownership

| Issue | Remaining design |
|---|---|
| [LLM-122](https://linear.app/ai-reference-library/issue/LLM-122) | Complete: reusable role contracts and DT governance approved and published; technical details remain in their assigned downstream issues. |
| [LLM-123](https://linear.app/ai-reference-library/issue/LLM-123) | Complete: founder-approved [Control Plane Design](Control%20Plane%20Design.md) covers service layout, API contracts, command states, auth, defaults and data model. Implementation feasibility and security checks remain M2 prerequisites. |
| [LLM-124](https://linear.app/ai-reference-library/issue/LLM-124) | Complete: founder-approved [Daemon Design](Daemon%20Design.md). HTTP/auth design aligned with LLM-123; reconcile handoff transition binding with LLM-125 and telemetry with LLM-126. Local feasibility is S0 Validation (LLM-141–144), before full implementation. No live validation or implementation authorized; automatic recovery remains M3. |
| [LLM-125](https://linear.app/ai-reference-library/issue/LLM-125) | Complete: founder-approved [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md) covers branch/PR, authenticated handoffs, CI, approval and cleanup. Wire encoding, Git/CI mechanics and runtime verification remain M2 planning and implementation prerequisites. |
| [LLM-126](https://linear.app/ai-reference-library/issue/LLM-126) | Complete: founder-approved [Observability Design](Observability%20Design.md) covers events, redaction/retention, LOG/RETRO and health UI. Event coverage, secure evidence access and UI validation remain required. S3 retains reporting with a separate optional test. |
| [LLM-127](https://linear.app/ai-reference-library/issue/LLM-127) | Five original decisions, stage classification amendment and all 11 independent Board improvements recorded; see [MVP Acceptance and Roadmap](MVP%20Acceptance%20and%20Roadmap.md). The roadmap includes 14 heading-only M2 placeholders, five stages including S0 early feasibility, and separate optional reporting validation under Q32. M1 accepted; separate PLAN chat initially specifies the four S0 feasibility issues and their dependencies before any full build planning. |

LLM-118 original discovery and LLM-121 initial planning role definition are closed. Their approved amendments remain applicable. Heartbeat/polling defaults and logical control-plane authentication are approved. Acceptance threshold and stage classification are approved. Concrete protocol implementation, security validation and installed-runtime feasibility remain M2 work. Final M1 artifact acceptance and subsequent PLAN roadmap approval are separate from implementation authorization.

## 5. Revision record

- 15 December 2026: Initial living design consolidated from the complete LLM-118 export, LLM-121 planning governance, LLM-122 approved delivery decisions and the founder's latest clarifications. Replaced mandatory SUP and manual per-role staffing with deterministic orchestration; added QA-first workflow and bounded PLAN correction; allowed QA-owned tests; retained sessions through corrections; set shared configurable correction limit with per-route counters; retained explicit founder merge approval with DEV integration; specified Planned prerequisites/permissions; recorded no automatic repeated REV after QA corrections. Detailed daemon access deferred to LLM-124. PLAN.md amended in commit [1687fa7](https://github.com/slavch3g/Orchestrator-Lab/commit/1687fa7bc45b2d9e9bd83f17f9bc4cb1a3d8f52f).

- 15 December 2026: Founder deferred offline command queueing to M3 ([LLM-128](https://linear.app/ai-reference-library/issue/LLM-128)); clarified on-demand role invocation and optional DEV, correction label transitions, session closure before founder decision, and context-based MVP role permissions. See approved decision comments in LLM-118, LLM-122 and LLM-125. QA-first was retained at that point; the subsequent Board review decision below clarifies its applicability. Technical access remains LLM-124 work.

- 15 December 2026: Board review Q1 (LLM-122) approved: QA-first readiness and test preparation are mandatory for development issues only. For other issues, PLAN determines whether QA or other independent verification is needed; the daemon follows the approved issue-specific workflow. This supersedes the earlier universal QA requirement.

- 15 December 2026: Board review Q2 (LLM-122) and XYZ decomposition amendment (LLM-121): PLAN owns specification assessment and re-estimation after QA corrections; an increase of two or more scale positions in any digit requires founder approval. Any digit 8 requires decomposition into separately estimated sub-issues and founder approval before execution. The daemon routes outcomes without evaluating agent work. Existing correction limits and reserved scope/permission approvals remain applicable.

- 15 December 2026: Board review Q3 (LLM-122) approved: QA prepares the development issue branch from the authorized target, writes its tests and hands the branch, baseline/test revision and readiness evidence to DEV. The daemon performs no repository operations. Details belong to LLM-125.

- 15 December 2026: Board review Q3b (LLM-122) approved self-managed agents for MVP. Each active role owns its permitted operational Linear updates before handoff; PLAN owns Planned readiness. The daemon orchestrates sessions without writing lifecycle fields. SUP remains optional. Transition/failure mechanics are assigned to LLM-124/125.

- 15 December 2026: Board review Q4 (LLM-122) approved four REV/QA handoff outcomes (PASS, PASS_WITH_NOTES, CHANGES_REQUESTED, BLOCKED) and exclusive QA ownership of changes to QA-owned tests. DEV must not modify them. Exact encoding and transition mapping are LLM-125 work.

- 15 December 2026: Board review Q5 (LLM-122) approved stopping and reporting unexpected session loss, stopping affected sessions and preventing further triggers upon authorization revocation, and requiring explicit founder authorization for recovery/continuation. No automatic recovery in MVP; daemon reports health/failure via the control plane without writing operational Linear statuses. Detailed mechanics: LLM-124; automated recovery: LLM-119. All five Board findings have approved dispositions; final role/DT artifact approval remains pending.

- 15 December 2026: Founder approved the final LLM-122 role contracts and DT governance after all five Planning Board findings were resolved. Approval is of design artifacts only; no implementation or live execution authorized.

- 15 December 2026: LLM-124 Q1 approved a minimal custom local daemon using Codex app-server for MVP, subject to local feasibility verification. OpenClaw is not selected. Exact interfaces, access and automated PLAN runtime remain open; no implementation authorized.

- 15 December 2026: LLM-124 Q2–Q8 approved daemon access boundaries (broad project-scoped Railway access, no direct local project-file/GitHub access, read-only Linear monitoring), outbound HTTP polling, reference-based bootstrap, four session states and Codex PLAN corrections, structured authenticated handoffs, app-server event telemetry, and fail-stop/revocation/connectivity-loss policy. Decisions recorded separately in Linear. See [Daemon Design](Daemon%20Design.md). Final interface consistency and local feasibility remain open.

- 15 December 2026: Founder accepted the LLM-124 planning artifact as complete and selected LLM-123 next. Downstream interface work and installed app-server feasibility remain outstanding; M2 placeholder LLM-129 is to be specified by PLAN after M1. No implementation authorized.

- 15 December 2026: LLM-123 Q1–Q7 approved two Railway services; FastMCP/REST/health interfaces; eight founder MCP tools; OAuth, daemon token and session credentials; six command states; 2s/15s/45s/45s configurable defaults; and eight core PostgreSQL entities. See [Control Plane Design](Control%20Plane%20Design.md). Exact implementation/security validation remains outstanding.

- 15 December 2026: Founder accepted the LLM-123 planning artifact and authorized closure. M2 infrastructure placeholder: LLM-130. Candidate API/schema/auth implementation and security validation remain to be specified by PLAN after M1. Proceed to LLM-125; no build or deployment authorized.

- 15 December 2026: LLM-125 Q1–Q6 approved explicit Planned target branch, QA-created llm-XXX branch and initial test commits, one DEV draft PR, PR evidence, session-authenticated comment ID/content-hash registration, DEV pre-REV CI and QA→DEV CI correction route, exact candidate/target founder approval, and fresh DEV squash-merge/cleanup. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md). No execution authorized; final artifact acceptance pending.

- 16 December 2026: Founder accepted the LLM-125 delivery lifecycle planning artifact as complete. Exact handoff serialization and atomic acceptance, Git/CI mechanics and runtime validation remain M2 work; PLAN will define implementation scope and dependencies after M1. No implementation authorized.

- 16 December 2026: LLM-126 Q1–Q7 and amendments approved six event categories/common envelope; no telemetry replay during disconnection; sanitized retention through MVP; factual current-issue LOG and history-aware RETRO; interactive ChatGPT or local invocation; automatic LOG then RETRO after verified DEV merge/cleanup and Done, both report comments with no delivery lifecycle changes; health-only dashboard. Deferred buffering/replay to LLM-134 and retention/archival to LLM-135 (M3). See [Observability Design](Observability%20Design.md). Final artifact acceptance and implementation validation remain outstanding.

- 16 December 2026: Founder accepted the LLM-126 observability and reporting planning artifact and authorized proceeding to LLM-127. Implementation validation remains M2 work; no build or deployment authorized.

- 16 December 2026: LLM-127 Q1–Q5 and stage-label amendment approved: three consecutive real development issues plus controlled negative tests; ten M2 placeholders and four implementation stages with basic telemetry beginning in S1; independently designed Orchestrator-Lab informed by Fiezy, previous Orchestrator and selected open-source references rather than direct copying; separate PLAN chat after M1 to investigate, specify, estimate and sequence M2 issues. Founder approval of roadmap and explicit delivery authorization remain separate. See [MVP Acceptance and Roadmap](MVP%20Acceptance%20and%20Roadmap.md). Final M1 artifact acceptance pending.

- 16 December 2026: Independent M1 Board improvement review (baseline score 6/10, not measured success probability): founder approved all 11 improvements. See separately recorded decisions on LLM-121, LLM-125, LLM-126 and LLM-127. The current sections above supersede prior descriptions of these details. S0 Validation added (LLM-141–144) before full implementation; four existing stages and ten existing title-only M2 issues preserved. All 14 await PLAN specifications, dependencies and XYZ estimates after M1. No runtime tests performed; final artifact acceptance and independent Board reevaluation pending.

- 16 December 2026 — [LLM-127 reporting amendment](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8edae7cb-21b0-441a-9007-4ec6c4fee1c7). Following the independent reassessment, the founder superseded the reporting requirement in the original acceptance threshold and Board improvement 10/11. LOG and RETRO remain in S3. Their optional test has no effect on MVP acceptance or the three-issue streak. The S0 wording follows the existing Q3 rule for a fresh assignment ID on every activation of the same QA thread.

- 16 December 2026: Independent Board reassessed the M1 design at commit f5a054d, raising its median forecast from 6/10 to 7/10; the optional reporting amendment followed that review. The founder accepted the final M1 artifact and authorized closure of LLM-127 ([decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-611c8451-b05f-4370-9059-74cc3229e759)). Begin separate PLAN board planning for S0 only (LLM-141–144), using the full PLAN readiness procedure and minimum practical implementation needed to prove the critical assumptions. No runtime tests conducted or authorized by this decision. Plan and authorize live S0 trials separately; require observed evidence and resolve material feasibility gaps before full implementation. No prior target-selection shorthand supersedes Q20/Q28/PLAN: obtain the founder-approved target before applying Planned where applicable.

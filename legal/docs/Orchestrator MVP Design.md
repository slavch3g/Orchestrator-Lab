# Orchestrator MVP Design

**Status:** Living, founder-approved design baseline as of 16 December 2026, incorporating all 11 independent M1 Board improvement approvals and the [later reporting amendment](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8edae7cb-21b0-441a-9007-4ec6c4fee1c7). M1 accepted by the founder on 16 December 2026 ([decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-611c8451-b05f-4370-9059-74cc3229e759)); planning only, not implementation authorization.

**Current development workflow.** [QA1 owns the independent tests and QA2 verifies the candidate](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-751bf9bd-7775-4f5d-9397-954add05fb1f). [DEV and QA1 share CI and PR responsibilities](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-24971ee4-8e88-43b4-b8a6-939551d96cfa). [Each correction direction has its own allowance](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-746d70d6-36de-4e8d-bb16-b5dbbc04a49b). The founder approved [private handling of delivery metadata](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-66a59d19-9c43-416e-b29b-231ef37b2a7b) and [pre-PR CI with verified revisions](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-10c3590f-c73b-4662-a241-9a725624eebc) on 16 December 2026. These decisions supersede earlier conflicting handoffs. They apply to delivery work under the authority granted for that attempt.

**Scope:** Orchestrator MVP only. This document consolidates the approved requirements and design decisions, not implementation authorization or proof of feasibility. Open decisions and proposed parameters are marked explicitly.

## 0. Governance and maintenance

- Original discovery: [LLM-118 — Q1–Q33](https://linear.app/ai-reference-library/document/orchestrator-mvp-initial-design-requirements-q1-q33-9bc7cb03f21c). The founder supplied its complete Markdown export for reconciliation.
- Approved planning governance: [LLM-121](https://linear.app/ai-reference-library/issue/LLM-121), [PLAN.md](../roles/PLAN.md), amended on 15 December 2026.
- Approved delivery-governance decisions and clarifications: [LLM-122](https://linear.app/ai-reference-library/issue/LLM-122), including QA-first delivery, deterministic orchestration, bounded correction cycles, agent session retention, QA1 test-writing permission, DEV-led integration, execution prerequisites and no repeated REV after QA corrections.
- Further design: [Orchestrator planning — Milestone 1](https://linear.app/ai-reference-library/project/orchestrator-planning-54f8b8bf7d39); LLM-123 through LLM-127.
- Record every new founder-approved design decision immediately as a separate comment on its responsible Linear issue. General MVP-wide decisions without a specific issue belong in LLM-118. Preserve the historical requirements and comment records; avoid duplicates.
- During Milestone 1, update this living document to reflect each newly agreed design decision, including any superseded requirement, relevant cross-references and remaining open questions. Reusable role contracts remain under `legal/roles/`; keep project-specific restrictions in the MVP design, rather than hardcoding them into generic roles.
- The latest explicit founder-approved decision supersedes contradictory earlier wording. Do not silently interpret an unresolved proposal as approved. Planned specifications and approvals are not interchangeable. No application implementation, deployment or new execution authorization follows from editing this document.

## 1. MVP definition

A founder-controlled system that eliminates manual prompt/handoff copying and terminal commands across planning, delivery and retrospective analysis. PLAN prepares issue-specific workflows. A deterministic local daemon orchestrates the required agent sessions, monitors addressed Linear comments and supplies instructions; no mandatory SUP agent is needed. QA1 prepares the independent tests. After review, a fresh QA2 session verifies the result. PLAN selects appropriate roles and verification for other issues. The selected roles execute within one issue-specific Delivery Team (DT), one selected repository and one checkout. Railway hosts FastMCP and PostgreSQL. GitHub PRs carry technical evidence, Linear issues and comments carry specifications and operational communications, and a read-only React dashboard shows health only. Founder retains control of execution authorization, scope, permissions, every merge and deployment. DEV performs authorized integration and cleanup. After registered verified DEV merge/cleanup, LOG and then RETRO automatically produce issue reports from centralized evidence; both also support interactive ChatGPT and on-demand local invocation.

## 2. Current requirements register (Q1–Q33)

The original numbering is preserved for traceability. The answers below incorporate the subsequent approved amendments; the original discovery remains historical evidence.

### Q1 — What minimum outcome is useful?

Cover issue definition, execution and retrospective analysis, including code quality. No manual copying of prompts, handoffs or normal-operation terminal commands. The founder remains responsible for reserved approvals rather than routine coordination.

### Q2 — Where and how do participants communicate?

Linear issue descriptions contain scope, requirements, acceptance criteria, execution prerequisites, permission requirements, role flow and execution configuration. Operational messages are comments with explicit sender/recipient and outcome, e.g. `[REV → DEV] CHANGES_REQUESTED`, with relevant PR/evidence and requested action. Sanitized technical findings belong in GitHub PRs. Keep real delivery and runtime identifiers in controlled private Linear handoffs and authorized sanitized PostgreSQL evidence, with private local evidence during bootstrap. Tracked files, including QA READMEs and examples, use synthetic identifiers only. Keep private metadata out of Git history, CI output and public artifacts. Issue numbers and intended public revision metadata remain available for traceability. Record approved design decisions as separate comments under the responsible issue. PLAN may refine specifications within approved scope, including a bounded QA1-requested correction; no execution agent may silently change scope. Scope changes require founder approval.

### Q3 — Must SUP mediate every handoff?

Only in founder-selected active supervision. Under [LLM-162](https://linear.app/ai-reference-library/issue/LLM-162), the choice is fixed for the attempt. Escalation-only is the default. In that mode the outgoing role prepares the handoff and next prompt for normal transitions. Consult SUP for corrections only when the allowance is exhausted and another correction is needed. In active mode assigned SUP reviews the original handoff independently and prepares the next prompt. See the [DT file and prompt rules](../governance/DT.md#prompt-assembly). Preserve all mandatory stops and founder gates.

PLAN defines the issue-specific flow, allowed recipients and conditional transitions. The daemon monitors the issue, authenticates and validates addressed outcomes against the current assignment and permitted transitions, then triggers/resumes the permitted recipient. It orchestrates and routes outcomes; it does not substantively evaluate another agent's work or write operational Linear statuses and labels. Each sequentially active role manages those fields within its assigned authority before posting its addressed handoff. Prevent duplicates and unauthorized scope expansion. Only the authorized assignment can trigger work. Maintain a versioned machine-readable workflow and current assignment. Structured outcomes include sender and recipient roles, workflow version, assessment, requested action and exact evidence links. Keep DT, attempt, session and assignment identifiers in authorized private registration, separate from the published files. Retain the required identity checks. Each invocation, including a resumed thread, gets a fresh assignment ID. Active agents post structured comments and register actual comment ID/content hash with Railway using session-scoped credentials bound to the assignment. Accept at most one valid outcome and workflow transition per assignment, beyond comment ID/hash deduplication. Retain sanitized stale/duplicate records for LOG; they never trigger work or reset counters. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md). Concrete wire encoding remains implementation work.

### Q4 — Who assigns agents?

After the founder authorizes an issue's delivery, the daemon selects and initializes the required roles according to the Planned workflow, without requesting repeated founder staffing approvals. Development requires QA1 readiness and test preparation, followed later by independent QA2 verification. For non-development issues, PLAN determines whether QA or other independent verification is needed. The daemon triggers only the roles needed during the DT cycle, not all roles at initialization; DEV is not universally required. Required verification gates remain applicable. Route SUP assignments according to Q3. No automatic global scheduling or unauthorized self-assignment. Scope, permission increases, execution authorization and reserved approvals remain with the founder.

### Q5 — How are sessions managed?

Keep one session per assigned delivery role within the attempt. QA1 and QA2 use the same QA contract in distinct sessions on different threads. Retain the authoring session for test maintenance. Start QA2 only when independent verification is due, after REV passes where required. Never resume or fork QA1 as QA2. Retain QA2 for its own reassessments. Each activation gets a fresh assignment. Only one role works at a time. Approved logical session states: Working (actively executing), Idle (retained context awaiting instruction), Closed (intentionally terminated) and Failed (unexpected interruption). Map these to the installed Codex app-server protocol; these are Orchestrator states, not native API enum values. Monitoring should not require LLM calls; durable messages and evidence remain available. When the issue is promoted for founder approval, QA1, DEV, REV and QA2 sessions close before the founder decides. After explicit approval, initialize a new DEV session when needed for authorized merge and cleanup. Unexpected session loss stops the affected workflow and is reported as a failure through the control plane. If the founder revokes authorization, stop affected sessions and prevent further role triggering. Recovery or continuation requires explicit founder authorization. Preserve available evidence; no automatic restart or crash recovery, and do not blindly repeat uncertain operations. The daemon reports health and failures without modifying operational Linear status/phase fields or evaluating agent work.

### Q6 — Which roles exist?

| Role | Responsibility and boundary |
|---|---|
| PLAN | Independent planning; issue specification, workflow, readiness, bounded readiness corrections. No implementation or execution authorization. |
| QA1 | Challenge readiness, prepare the branch, own and repair independent tests and the checklist. When responsible for the candidate, run CI and open or update the ready PR. |
| QA2 | Derive expectations before inspecting tests. Verify coverage, run acceptance, authorized live checks and final CI, reassess corrections and request founder approval. Read-only on tracked files. |
| DEV | Own application code and implementation tests. Run CI and open or update the ready PR when responsible for the candidate. Integrate and clean up only where explicitly authorized. |
| REV | Independent technical correctness, architecture, security, maintainability and test-quality review. Read-only with respect to tracked repository files. |
| SUP | Assigned escalation or active supervision under Q3. Preserve founder authority. |
| LOG | Factual metrics and evidence summary for the current issue only; automatic after successful merge/cleanup and available on demand. |
| RETRO | Evidence-backed improvement recommendations from exact persisted current LOG report version, raw evidence and relevant historical reports; automatic after LOG and available on demand. |

QA1 and QA2 identify separate delivery assignments under [QA.md](../roles/QA.md). Use distinct QA1 and QA2 values in Active role under Q20. REV and QA2 supply distinct technical review and acceptance evidence. Optional staffing never waives applicable verification gates. The reusable role contracts and DT governance are approved and published under LLM-122. Their approval does not authorize implementation.

### Q7 — Where are instructions stored?

Governance lives under `legal/`. Reusable Markdown role contracts live in `legal/roles/`: PLAN.md, DEV.md, REV.md, QA.md, SUP.md, LOG.md and RETRO.md. This project-specific living design lives in `legal/docs/Orchestrator MVP Design.md`. Retrieve approved project requirements, role contracts and later amendments when working on an issue.

### Q8 — Which agent runtime?

Local Codex for MVP delivery roles, using a minimal custom daemon with Codex app-server as the selected local execution substrate, subject to feasibility verification. PLAN supports owner-initiated conversational work in ChatGPT and authorized daemon-triggered specification refinement when QA1 identifies a blocker. Automated PLAN corrections also use local Codex app-server. LOG and RETRO support both local Codex sessions and interactive ChatGPT using the same role contracts and authorized centralized evidence interfaces. No new cloud-execution authorization follows. Keep the protocol independent of runtime. OpenClaw is not selected for MVP; reconsider only if a material capability gap emerges.

### Q9 — How does the founder control execution?

Railway hosts two services: a single application service (FastMCP for ChatGPT, REST for the daemon, read-only health API and React dashboard) and PostgreSQL. All interfaces share application logic and persistence. No separate worker, Redis or message broker in MVP. ChatGPT prepares founder-authorized commands through FastMCP. The daemon uses REST exclusively, with no direct database connection or MCP client. See [Control Plane Design](Control%20Plane%20Design.md). Founder-facing MCP tools: start_dt, stop_dt, resume_dt, approve, reject, get_status, request_report, get_report. The local daemon executes authorized orchestration commands, initializes/resumes/closes sessions and routes prompts. Linear remains the work/communication channel; MCP is the control plane. Secure authentication is required. The founder authorizes execution and reserved actions; normal delivery does not require additional approval of routine actions.

### Q10 — What happens when the daemon is offline?

The daemon polls Railway over outbound HTTP for authorized commands and sends heartbeats and execution status; no exposed local inbound ports or persistent Railway WebSocket connections required. Offline command queueing is excluded from MVP and deferred to M3 ([LLM-128](https://linear.app/ai-reference-library/issue/LLM-128)). Control commands require an available daemon; commands expire if the daemon becomes unavailable, with no automatic deferred delivery or replay. Preserve unique command IDs and online status/audit records. Approved online command states: Pending (awaiting online acknowledgment), Running (accepted and executing), Succeeded, Failed, Expired (unaccepted before expiry), Cancelled (withdrawn or stopped). Each command has a unique ID, timestamps, authorization reference and result. Pending requires online daemon; expired commands are never replayed. Command success is not issue completion. Detailed proposed API and deduplication contracts: [Control Plane Design](Control%20Plane%20Design.md). No automatic crash reconciliation in MVP.

### Q11 — Health and recovery?

Daemon heartbeats to Railway; PostgreSQL records last heartbeat and execution health. Basic sanitized diagnostics begin in S0/S1; the read-only React health dashboard arrives in S3. Approved configurable defaults: command polling 2 seconds, heartbeat 15 seconds, offline threshold 45 seconds, pending command expiry 45 seconds. Expiry applies only before acceptance, never to active execution. Automatic startup, reconnection/reconciliation and safe interrupted-session recovery are deferred to M3 ([LLM-119](https://linear.app/ai-reference-library/issue/LLM-119)). Offline queueing is also deferred to M3 (LLM-128), separately from startup/recovery. MVP must stop and report unexpected session loss. Founder stop/revocation interrupts active execution and prevents further role triggering. If Railway connectivity is lost, let the current agent turn finish but prohibit subsequent role triggering until explicit founder authorization. The current-turn allowance does not permit initiating a merge without a fresh live authorization check. Preserve available sessions and already persisted evidence. Missing communication/telemetry during disconnection is accepted for MVP; no telemetry buffering or replay (deferred to M3, LLM-134). Detailed detection, expiry and stop/report interfaces must be reconciled in LLM-123/124; automatic recovery is not MVP.

### Q12 — Dashboard permissions?

Read-only health indicators only. Commands through ChatGPT/MCP. Communication timelines, report display and additional dashboard controls are outside MVP.

### Q13 — What is a DT?

One issue-specific team, named by issue (e.g. DT-LLM-122), with one globally active DT. PLAN defines the workflow and required roles. Deterministic orchestration replaces the mandatory SUP. QA1 starts every development workflow; for other issues PLAN selects QA or other verification when needed. Agents join as needed during the cycle, without requiring every role at initialization. DEV is optional when no implementation is needed. Retain issue sessions for subsequent tasks as applicable. LOG and RETRO do not participate in delivery gates. After authenticated registration of successful DEV merge/cleanup and Done, run LOG then RETRO automatically in separate sequential reporting sessions; both are also available on demand. Reporting does not retain prior QA1/DEV/REV/QA2 sessions, alter delivery labels or reopen the issue. QA1, DEV, REV and QA2 sessions close upon promotion for founder approval, before the decision. If merge/cleanup is required, a new DEV session may be initialized after explicit approval. DT ends after verified completion or is held/stopped according to founder decision. Batches are deferred.

### Q14 — How are agents initialized and delegation introduced?

The daemon triggers required role sessions as needed on authorized demand according to the Planned workflow; QA1 readiness is mandatory for development, with QA or independent verification for other issues selected by PLAN. No requirement to initialize all roles upfront. PLAN defines model/role/configuration, and the daemon handles on-site needs and orchestration. Routine in-scope decisions and corrections do not require founder approval. Optional SUP defaults to advisory; any additional authority must be explicitly granted per DT. The earlier proposed delegation levels 0 advisory, 1 staffing, 2 coordination, 3 routine autonomy are not a finalized permission matrix and do not imply mandatory SUP or new authority. Agent role permissions are supplied in context for MVP; command authorization and exact daemon access: LLM-123/124. Never authorize merges automatically.

### Q15 — How are permissions scoped?

Per DT, with founder-controlled authority and advisory SUP default. PLAN records required execution prerequisites, permissions and restrictions in the Planned issue; recording requirements does not grant authority. The daemon holds on-site needs and coordinates actual runtime validation; no routine reapproval of already authorized work. For MVP, role-specific agent permissions are enforced behaviorally through each agent's supplied context/instructions, not additional local file/tool restrictions or workspace isolation. This is not a technical security boundary; monitor violations. Control-plane authentication, command authorization and permitted workflow transitions remain requirements. No agent self-escalation. Daemon access: read Linear issues/comments (no operational status/label writes); maximum feasible access within the Orchestrator Railway project, preserving founder-reserved deployment authority; Codex app-server initialize/resume/interrupt/close sessions and receive events; no direct GitHub or local project-file access. Founder OAuth, dedicated daemon service token and session-scoped agent credentials are approved in LLM-123. Broad Railway project access remains subject to founder-reserved authority; exact platform credential provisioning requires implementation validation.

### Q16 — How are identities authenticated?

One shared Linear integration identity for MVP. Founder via ChatGPT uses OAuth, daemon uses a dedicated service token, and each agent uses revocable session-scoped credentials bound to role, DT, issue, attempt and session. Agent credentials cannot authorize founder-only actions; exclude credentials from prompts and logs. Individually authenticate agent identities. Verify actual sender/assignment and permitted transition rather than trusting a role prefix; record privileged operations and prevent duplicate processing. Separate Linear identities deferred ([LLM-120](https://linear.app/ai-reference-library/issue/LLM-120)). Approved authentication model and candidate binding contract are in [Control Plane Design](Control%20Plane%20Design.md); exact implementation and transition binding require verification with LLM-125/M2.

### Q17 — Workspace isolation and concurrency?

One active DT globally, one selected repository and one checkout. Use separate sessions with sequential active work in that checkout. DEV alone changes application code and implementation tests. QA1 alone writes and maintains the independent acceptance suite and checklist. Both owners may read and run the suites. Document each repair and its evidence. REV and QA2 may inspect and run tests without changing tracked files. LOG and RETRO are read-only with respect to implementation and planning records. The founder accepts the residual risk of a shared workspace. State boundaries in agent context and monitor violations. MVP requires no extra worktrees or local permission enforcement.

### Q18 — Git and delivery workflow?

PLAN records the founder-approved target in every applicable issue before marking it Planned. Never assume develop. Target changes require founder approval. For non-development work, PLAN determines which verification, approvals and artifacts apply. A branch, a PR and DEV are only needed where the assignment requires them.

1. **Prepare.** QA1 checks the specification and target, routes bounded specification corrections to PLAN and reassesses them. QA1 prepares `llm-XXX` before tracked writes and commits the independent tests before DEV starts. Hand off the branch, baseline and test revisions, suite and findings.
2. **Build and check.** DEV implements on that branch. Before any push the active DEV or QA1 performs the [local publication review](Delivery%20Lifecycle%20Design.md#1-issue-branch-and-evidence) over every outgoing commit, including content removed at the tip. Hold on unresolved exposure or incomplete review. Rewriting history requires separate approval. Authorized `llm-*` pushes run pre-PR CI on the exact candidate against the approved target base. Investigate failures. Repair and rerun checks directly for defects within the owner's scope. Send a defect in the other domain to its owner under Q21. Never weaken a test to hide a failure. Hold if required checks cannot run or the cause remains unresolved.
3. **Publish once.** On green, that owner opens one ready-for-review PR or updates the same PR. No draft or duplicate. Verify required PR checks for the same head and tested base as pre-PR CI. Any change invalidates affected evidence. A QA1 test-only fix that passes these gates goes straight to review without a DEV round trip. Technical results go on the PR, concise handoffs and links in Linear.
4. **Review.** REV independently reviews the actual revision when required. For technical corrections, DEV supplies the updated PR and fresh checks to REV.
5. **Verify.** Start QA2 in a fresh session. Record expectations from the approved specification and amendments before inspecting the tests. Compare coverage, run acceptance checks, applicable authorized live validations and required final CI. Route code defects to DEV and test defects to QA1. After each correction, the owner updates the same PR with fresh CI evidence and returns to the retained QA2 session. Ordinary final corrections do not automatically repeat REV. Report the actual REV SHA, final head and tested base separately.
6. **Promote.** QA2 requests approval only when all required gates pass. See Q19 and the [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md). A ready PR alone grants no merge authority.

### Q19 — Merge authority?

Explicit founder approval for every PR merge. No pre-authorized merges. When required gates pass and work is promoted for founder approval, QA1, DEV, REV and QA2 sessions close before the founder decides. For a required merge, the QA2 handoff records PR ID, target branch, tested base SHA, final candidate (head) SHA, actual REV-reviewed SHA (or not applicable), QA/CI results and advisory findings. QA2 promotes to In Review + Reviewed after all applicable gates pass. Explicit approval binds exact head SHA, target branch and tested base SHA and permits a fresh DEV integration session. If either revision changes before merge, pause, revalidate affected review/QA/CI evidence, and QA2 requests renewed founder approval under authorized continuation. No reset of correction counters. DEV performs a fresh successful online control-plane authorization check immediately before initiating the merge; no initiation while offline, revoked, invalid or uncertain. A head-only constraint does not guarantee base freshness; validate concrete race controls. If a merge is already in flight, cancellation cannot be guaranteed; verify its actual effect, hold on uncertainty, and never blindly retry. DEV squash merges only the approved combination, switches to and synchronizes the target, deletes local/remote issue branches and verifies integration and cleanup before marking Done and clearing active phase. A cleanup failure after merge is reported without repeating the merge. Following successful merge and verified cleanup, DEV marks Done, clears its phase, authenticates completion registration and closes its session; automatic LOG then RETRO reporting follows registered completion independently of delivery status. Daemon does not execute repository operations. Rejection records a control-plane hold. If delivery sessions have closed, founder or ChatGPT acting on explicit founder instructions updates Linear to In Progress + Blocked; if write fails the hold persists pending manual reconciliation. Daemon remains read-only. No automatic restart; new attempt requires explicit founder authorization and only then fresh correction counters. Done requires verified integration and cleanup where applicable, or satisfaction of the specified non-implementation acceptance criteria and applicable approvals. Deployment also requires founder approval.

**S0 exception.** For LLM-141–144 the founder alone approves and performs the squash into `s0-validation` via GitHub. After confirmed integration, a fresh authorized DEV verifies integration and performs cleanup. See the [S0 setup decision](https://linear.app/ai-reference-library/issue/LLM-141/validate-installed-codex-app-server-model-selection-session-lifecycle#comment-2caa90e1-a495-4ab3-a7eb-45f3582b85e4).

### Q20 — Linear lifecycle and labels?

**22 December 2026 · [Active role](https://linear.app/ai-reference-library/issue/LLM-125#comment-d51ebd6a) and [immediate pickup](https://linear.app/ai-reference-library/issue/LLM-125#comment-3bf8d955).** In Linear, `Active role` identifies the authorized lifecycle owner. `Agent phase` describes the work or wait. Both groups are single-select. A label never grants authority.

| Owner | First phase on pickup |
|---|---|
| PLAN, DEV, QA1 | Investigating for intake. Use the actual activity on a direct assignment or resume. |
| REV | Reviewing |
| QA2 | Verifying |
| SUP | Supervising for an assigned review or escalation. Advisory chat leaves ownership unchanged. |
| LOG, RETRO | Investigating only on a separately owned reporting issue. Leave source delivery labels and status untouched. |

1. On every activation or resume, verify this procedure and amendments, the issue, current assignment, permission and exclusive ownership. Never replace a competing owner. Immediately set and read back the authorized status, role and phase **before** detailed context, code or CI review. Apply the same rule to a new issue when taking ownership at creation.
2. Keep the role while changing and verifying the phase as activity changes. Use `In progress` when the appropriate active phase is uncertain. Never guess the owner. Preserve milestone, stage, provenance, roadmap and applicable Planned labels.
3. Before release, verify required files. The current lifecycle owner clears its own Active role and reads back the applicable waiting or completion state below. All other roles leave the fields untouched. Then post and verify the addressed outcome as specified in the [assignment checklist](../governance/DT.md#assignment-checklist). Waiting, idle and completed issues have no active role. Idle sessions never write lifecycle fields.
4. If a tracker operation fails, re-read the issue before retrying. Retry a transient failure only when still authorized and the original change demonstrably did not land. Stop routing and escalate unresolved failures or conflicts. Never erase a later owner’s work.

MVP uses self-managed agents. The active assigned role updates permitted issue status and phase, verifies its updates and posts its addressed outcome/handoff before becoming idle. Idle roles do not write lifecycle fields. The next role takes ownership on activation. PLAN owns specification and Planned readiness changes, including during bounded specification corrections. Automatic and on-demand LOG/RETRO do not modify the source issue's delivery status or labels. Both attach issue reports as comments; report failure never reopens completed delivery. The daemon monitors comments and triggers, resumes or closes sessions; operational tracker updates belong to agents, not the daemon. Narrow exception: after sessions close and founder rejects, founder or explicitly instructed ChatGPT applies In Progress + Blocked; control-plane hold persists on failed tracker update until manual reconciliation. Retain authenticated authorization and permitted-transition checks. See [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md) for approved ownership and candidate failed-write handling. Do not trigger the next assignment from an incomplete or unauthenticated handoff.

**[Handoff and activation](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-e1a2b15b-c202-4bdd-a2d8-483983ac740d).** Before a pause or handoff, the outgoing role sets and verifies the applicable waiting phase, posts the required outcome, then goes idle. On activation the next role immediately sets and verifies its actual phase. DEV uses Investigating at intake, then Coding for implementation. Use Testing for test work, CI for CI, Reviewing for technical review and Verifying for verification. Specific correction, blocked, CI, final approval and completion rules take precedence over a general wait. Every issue-related delegation must explicitly require retrieval, verification and compliance with current Q20, approved amendments and [PLAN §9](../roles/PLAN.md).

| Situation | Status | Agent phase |
|---|---|---|
| Awaiting planning | Backlog | None |
| Active planning | In Progress | Investigating |
| Awaiting a required founder decision, including scope, permission or PLAN refinement | In Progress | For approval |
| Authorized work awaiting an agent | In Progress | Idle |
| Planning or exhausted-correction blocker | In Progress | Blocked |
| Specification ready for delivery | Todo | None |
| Active delivery | In Progress | Appropriate existing phase |
| Cross-role correction pending | In Progress | Changes requested |
| Applicable REV/QA2 and required CI gates passed; awaiting merge approval | In Review | Reviewed |
| Founder rejection after sessions close | In Progress | Blocked |
| Approved integration/cleanup | In Progress | Clean-up for active cleanup |
| Verified completed delivery or completed approved planning-only work | Done | None |

Other approved active phases: Supervising, Coding, Debugging, Testing, Verifying, CI, Idle, Reviewing, Changes requested, For approval and Clean-up as applicable. Preserve existing labels; no batch-specific Succeeded intermediate state. Planning-only completion requires design artifacts and applicable founder approval, not a delivery PR merge.

Apply `Planned` only when PLAN validates specification readiness. Preserve it through delivery and completion; remove on material changes requiring replanning and restore after validation. It does not imply execution authorization or resolved dependencies. M1 (Define MVP, #F9E79F), M2 (Build MVP, #F4D03F), M3 (Post-MVP improvements, #B7950B) are mutually exclusive milestone classification labels, independent of Agent phase and Planned. Use the actual milestone and leave milestone-less issues unclassified. M2 uses the separate founder-approved single-select Implementation Stage group: S0 — Validation (early feasibility), S1 — Foundation, S2 — Delivery, S3 — Observability, S4 — Validation (end-to-end acceptance) and [S5 — Post-MVP](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8ca77f35-01ad-4512-b970-485d4c97f882) for explicitly deferred work. Keep new deferrals in M2 Backlog without Planned or Agent phase until separately planned. S5 never blocks MVP or S0–S4. Existing M3 work is unchanged. Apply one appropriate stage to each M2 issue and its applicable subissues; preserve milestone, Planned and Agent phase labels. Stage classification does not authorize execution. S0 validates critical feasibility before full implementation; otherwise stage classification is not a rigid all-to-all issue dependency barrier. Exact issue dependencies belong to PLAN after M1.

When an authorized role requests a correction, replace Reviewed (if present) with Changes requested and use In Progress while corrections are pending. Use the appropriate active phase when work resumes. Reviewed is reserved for the founder approval gate once all applicable verification passes; do not misrepresent it as evidence that REV inspected the final candidate. QA2 must distinguish actual REV-reviewed SHA from final candidate and verify required QA/CI on the final candidate. Founder approves exact head SHA, target branch and tested base SHA; head/base movement requires pause and revalidation of affected evidence before QA2 requests renewed approval. No automatic repeat REV after ordinary QA2-driven corrections; disclose actual reviewed revision.

Every assigned role (PLAN, DEV, REV, QA1, QA2, SUP, LOG and RETRO) reports one [assignment assessment](https://linear.app/ai-reference-library/issue/LLM-122#comment-43913d89) on the first line of both the final response and its addressed outcome. Use the same verdict for that scope in both places. The four outcomes are PASS (all applicable criteria satisfied, no remaining findings), PASS_WITH_NOTES (only advisory findings remain and all applicable criteria are satisfied), CHANGES_REQUESTED (blocking findings and correction available), or BLOCKED (required verification cannot be completed or blocking findings remain after exhaustion). These are handoff outcomes, not additional labels. Apply the existing approved status/phase procedure. Exact outcome-to-state mapping belongs to LLM-125.

### Q21 — Correction limit?

One configurable `correction_cycle_limit` defaults to **1 per direction per authorized attempt**. Each route has an independent count.

| Request | Owner and next step |
|---|---|
| QA1 → PLAN | Refine the specification and return to the same QA1 for readiness reassessment. |
| DEV → QA1 | Investigate the independent tests. After a test-only fix, QA1 completes the CI and PR gates and hands off directly to the applicable review. |
| QA1 → DEV | Correct the application or implementation tests. DEV completes the candidate gates. |
| REV → DEV | Resolve the technical findings and return the checked revision to REV. |
| QA2 → DEV | Correct the code or implementation tests and return to retained QA2 with current CI. |
| QA2 → QA1 | Correct the independent suite or checklist and return to retained QA2 with current CI. |

Charge once when a new cross-role correction request is accepted. Own-domain repairs, reruns, returns, reassessments, session resumptions and workflow amendments do not spend a cycle or reset a counter. Preserve the active review stage if ownership changes. Address one owner at a time. No separate CI counter. Do not route around exhaustion. A remaining blocker on an exhausted route requires evidence, In Progress + Blocked and founder escalation. Advisory findings travel with the candidate. Only a newly authorized attempt resets the counters. Never interrupt productive work solely because an estimate elapsed.

### Q22 — Who collects and analyses logs?

Continuously collect available operational evidence from Codex app-server events, control records and authenticated handoffs without extra reporting by DEV/REV/QA. Six categories: Session, Execution, Usage, Delivery, Authorization and Health. Use a common envelope with unique event ID, timestamp, category/type, correlation IDs, source, severity and JSONB payload. Daemon forwards sanitized events via REST to Railway/PostgreSQL; no direct file tailing or continuous LLM logger. Exclude credentials/secrets before transmission; preserve as much remaining evidence as possible. Connectivity loss may lose telemetry; no buffering/replay in MVP. LOG summarizes only the current issue, factually, after verified merge/cleanup or on demand. RETRO follows LOG. See [Observability Design](Observability%20Design.md); actual event coverage requires M2 validation.

### Q23 — Where are logs and reports stored?

PostgreSQL owns eight core entities: delivery teams, attempts, sessions, commands, approvals, events, reports and daemons. It owns raw session logs and structured telemetry. Linear and GitHub remain authoritative for issue specification/status and source/PRs; persist only required references and execution context rather than duplicate their data. Redact secrets before transmission. Correlate issue/project/DT/agent/role/session IDs. LOG queries by issue number/ID; no local filesystem dependency for reporting. Reports stored as versioned Markdown TEXT and structured metrics JSONB with IDs, author/time and evidence references. Binary/PDF storage unnecessary initially. Retain sanitized events and reports throughout MVP; automated retention/archival is M3 (LLM-135).

### Q24 — How are reports accessed?

PostgreSQL stores versioned reports; MCP provides authorized evidence and report access. LOG and RETRO attach their issue-scoped reports as comments without changing status or labels. Both can run directly in ChatGPT or via local Codex using scoped evidence-read/report-write operations separate from the eight founder-facing MCP tool names (concrete role-facing schemas for M2 PLAN). Automatic LOG then RETRO follows registered verified DEV cleanup, with delivery already Done. Track completion registration, report persistence and comment publication separately. RETRO depends on the exact persisted LOG ID/version; missing LOG persistence stops dependent RETRO, while failed LOG comment publication does not erase the stored report. Missing comment/registration remains incomplete or failed reporting, not failed delivery. No automatic retries or replay. Test reporting separately and optionally under Q32. Delivery evidence remains mandatory. Dashboard is read-only health: daemon connectivity/heartbeat, current DT/agent, session states/duration, command status, latest errors/blockers. No controls, report browser, historical analytics or configuration UI.

### Q25 — What does RETRO do?

RETRO is a report-only role that uses the exact persisted current factual LOG report version as its primary summary, relevant raw evidence and historical LOG/RETRO reports to analyze estimated versus actual time, resource use by role/model, recurring defects, corrections, bottlenecks and improvement opportunities. It may analyze multiple deliveries on demand. Distinguish findings, inferences, recommendations and limitations. Prioritize improvements; founder approval is required before recommendations become governance changes or implementation tasks. LOG is current-issue only and factual, not prescriptive. Both persist versioned Markdown/JSONB reports and publish issue-scoped reports as comments. Neither edits implementation, specifications, delivery labels or governance.

### Q26 — What is PLAN?

A reusable planning role independent of implementation and execution authorization. It supports individual issues and broader requirements decomposed into milestones and issues. It may also be invoked by the authorized workflow for bounded QA1 readiness corrections.

- Autonomous within approved scope: investigate, challenge, read technical evidence, create/refine issues and sub-issues, manage priorities, dependencies, estimates and acceptance criteria; routine planning does not require repeated owner approval.
- Owner reserves scope changes, material unresolved trade-offs, governance, implementation authorization, merges and deployments. PLAN does not initialize DTs, write application code or grant permissions.
- Simulated Planning Board: Product, Architect, Engineer, Quality, Risk; chaired by PLAN. For complex decisions, evaluate from these perspectives, challenge disagreements and consolidate alternatives/risks. No majority vote overrides a material objection. Founder decides unresolved trade-offs. Independent multi-agent Board is post-MVP; actual independent investigation only if approved.
- When material ambiguity remains, ask one question at a time with visible resolved/total and percentage. Integrate and record each answer. During automated correction, resolve permitted refinements autonomously; return an explicit approval-required outcome and use In Progress + For approval for owner-reserved questions; genuine blockers/exhausted correction use In Progress + Blocked.
- Workflow: gather context, identify uncertainties/existing work, challenge feasibility, resolve material decisions, decompose and sequence, specify and estimate, maintain and verify tracker records. Use sub-issues for interdependent decomposition of an existing parent. If any XYZ digit is 8, PLAN must continue planning by decomposing the issue into individually estimated sub-issues; founder approval of the decomposition is required before delivery proceeds. Parent completion requires mandatory children and parent acceptance.
- During a bounded QA1→PLAN correction, PLAN assesses the revised specification, workflow, prerequisites and permission requirements, and recalculates time and XYZ estimates. PLAN compares each revised digit with its originally authorized value on the ordered scale 0, 1, 2, 3, 5, 8. An increase of at least two positions in any digit, any digit equal to 8, scope changes or permission increases requires founder approval before further execution; use In Progress + For approval and pause delivery at its current workflow step, resume on approval. Exhaustion/genuine blockers use In Progress + Blocked. Otherwise proceed within approved scope and correction limits. PLAN posts the appropriate outcome and evidence; the daemon routes it without substantively validating PLAN's work.
- A Planned issue includes objective, scope/exclusions, context/evidence, prerequisites, dependencies, required permissions, versioned machine-readable role flow and conditional outcomes, correction/session policy, approval gates, context requirements, testable acceptance criteria, separate QA1 and QA2 assignments for development, expected REV/QA2 evidence, per-role model/reasoning/time and total estimate, XYZ score, blockers and the explicit founder-approved target branch where applicable. Actual runtime validation belongs to the authorized execution mechanism, not a mandatory SUP.
- Review [PLAN.md](../roles/PLAN.md) for the full reusable contract. Apply applicable labels, document decisions in the owning issue, and verify records.

### Q27 — PLAN runtime exception?

Interactive PLAN operates in ChatGPT through Linear. An authorized QA1 readiness finding may trigger a PLAN role session through the daemon. This amends the earlier ChatGPT-only invocation rule. Automated PLAN corrections use local Codex app-server under LLM-124. LOG and RETRO also support interactive ChatGPT and local Codex under LLM-126. Installed-runtime and tool availability require M2 verification; unauthorized cloud delivery is deferred.

### Q28 — How is project configuration supplied?

No separate project registration interface in MVP. Founder supplies issue identifier, GitHub repository, local path, authorized permissions and additional instructions for authorized execution. PLAN records the explicit founder-approved target in every applicable Planned issue; execution must use that target. PLAN records prerequisites and permission requirements in the issue; the daemon holds on-site needs and coordinates session invocation. Persist essential configuration in PostgreSQL for attribution and control-plane authorization. Configuration transport, runtime checks and daemon access boundaries remain for LLM-123/124; no mandatory SUP context relay.

### Q29 — How is agent context assembled?

For delivery assignments, use the [persistent handoff decision](https://linear.app/ai-reference-library/issue/LLM-162#comment-73c64382) and [prompt assembly rules](../governance/DT.md#prompt-assembly). The assigned sender attaches a versioned `HANDOFF.md` to the issue. The designated prompt author attaches `PROMPT.md` when required. Preserve originals, verify retrieval and link exact versions. Keep runtime identifiers in the authorized private context. Stage QA2 access to preserve independent expectations.

At initialization supply a lightweight reference-based bootstrap prompt: role and contract location, project/repository/local working directory and target branch, Linear issue identifier, governance references, planned model/reasoning, authorized permissions, founder instructions, DT/attempt/session and unique assignment identifiers, current workflow version and relevant artifact references. The agent assembles its own context from the issue, comments, workflow and other references. For QA2, stage this retrieval as described below. Each role knows responsibilities, expected outputs and allowed recipients. Agent gathers required artifacts using authorized tools. Persist bootstrap/context references and session correlation in PostgreSQL; ordinary resumption provides only new instructions, findings and relevant changes. Founder additions cannot silently override governance.

QA2 first retrieves governing criteria and approved amendments and records expected behavior, including negative cases. Only then inspect the candidate, QA1 suite, checklist and result evidence. Never seed QA2 with the test author’s conversation or expected answers. Bind assignments and evidence separately to QA1 and QA2. A shared role contract or tracker identity does not authorize either to act for the other.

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

Preserve leading zeros (e.g. 013). Use native tracker estimate only if it can faithfully represent the code; otherwise put the exact code in the issue description. Do not add these codes as conventional scalar story points. Assign XYZ, select model/reasoning per role, estimate time per role considering score and model, and calculate total estimated time. If any digit equals 8, PLAN must continue by decomposing the issue into sub-issues with their own XYZ codes, time estimates, model/reasoning configuration and explicit dependencies; obtain founder approval of the decomposition before delivery. An unsplit maximum-weight issue is not execution-ready. During QA1→PLAN corrections, recalculate time and XYZ; a rise of at least two ordered scale positions in any digit relative to the originally authorized estimate requires founder approval (e.g. 2→5, 3→8). A single step to 8 also requires approval under the decomposition rule. Scope and permission changes remain reserved decisions. No additional approval is required for smaller in-scope adjustments within the correction limit. PLAN does not estimate credits. Historical data-based estimation calibration is deferred. Actual measurable usage is collected. Estimates are informational, not caps; no automatic mid-operation time/credit interruption.

### Q32 — MVP acceptance?

Demonstrate real planning and a Planned specification, founder-authorized DT initialization via ChatGPT/MCP, QA1 readiness with bounded QA1 → PLAN correction where needed, authenticated handoffs, CI before one ready PR, required PR checks, applicable review, fresh QA2 acceptance and final CI, founder-approved DEV merge, verified cleanup and Done. Demonstrate an accurate health-only dashboard and disclose gaps during disconnection.

**Delivery threshold.** Complete three consecutive eligible real development issues. Lock eligibility and order up front. Record every attempt, failure and intervention. Require at least one successful bounded correction that changes an artifact and passes reassessment. A delivery failure or routine manual assistance with prompts, handoffs or terminal commands resets the streak. Normal reserved founder decisions remain permitted.

**Controlled delivery failures.** Test blocking findings and correction exhaustion, unexpected session loss with a halt and visible failure, revocation preventing further execution, explicit authorization for continuation, online command authorization and context-based role restrictions. Cover head and base movement, offline merge refusal, rejected approval, QA1 test corrections, CI ownership by both authors, independent limits for all six routes and stale assignments on a retained thread. Demonstrate a direct QA1-to-review handoff, separate QA2 expectations recorded before test inspection and same-QA2 reassessment after each type of final correction. Offline queueing and technical local permission isolation remain excluded.

**Separate optional reporting test.** Automatic LOG then RETRO after Done and interactive reporting remain S3 features. Test their execution, storage, publication and partial failures separately if desired. Skipping or failing this test, missing a report or report comment, or losing the post-Done registration leaves MVP acceptance, the streak, Done and labels unchanged. Authenticated delivery handoffs and their supporting evidence remain mandatory. See [MVP Acceptance and Roadmap](MVP%20Acceptance%20and%20Roadmap.md) for all 33 requirements and the optional test in §4.1. Runtime acceptance remains untested.

Early feasibility S0 (LLM-141–144) validates the actual integrated control path, installed Codex app-server capabilities, an authenticated QA → PLAN → same QA thread handoff with a fresh assignment ID on each activation and confirmed interruption/closure before full implementation. S4 remains final end-to-end acceptance. Trial actors are independent of QA1 and QA2. Keep the same QA probe thread in LLM-143. Under the [founder waiver](https://linear.app/ai-reference-library/issue/LLM-141/validate-installed-codex-app-server-model-selection-session-lifecycle#comment-9566268f-93ee-481e-a1f6-fb1577d26b13), missing per-turn runtime model or reasoning telemetry alone is unknown and nonblocking. Verify explicit requests, supported pairs, reported settings and reroutes. Missing required request evidence, contradictions or unresolved reroutes still hold. LLM-145 tracks deferred proof in S5.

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

### 3.2 Development delivery and correction flow

```mermaid
flowchart TD
 A["Authorized development issue"] --> Q["QA1 prepares the branch and independent tests"]
 Q -->|Specification gap| P["PLAN refines within scope"]
 P -->|Revalidated| Q
 Q -->|Ready| D["DEV implements and runs CI"]
 D -->|Test defect| T["QA1 corrects tests and runs CI"]
 T -->|Code defect| D
 D -->|Green| PR["Owner opens or updates one ready PR"]
 T -->|Green| PR
 PR -->|Required PR checks pass| R["REV reviews the candidate"]
 R -->|Technical correction| D
 R -->|Pass| V["Fresh QA2 records expectations and checks the candidate"]
 V -->|Code defect| C["DEV corrects code"]
 V -->|Test defect| X["QA1 corrects tests"]
 C --> U["Owner updates same PR with fresh CI and checks"]
 X --> U
 U --> W["Same QA2 reassesses"]
 W -->|Further allowed finding| C2["Route by owner under Q21"]
 C2 -->|Code| C
 C2 -->|Tests| X
 V -->|All gates pass| G["QA2 promotes and delivery sessions close"]
 W -->|All gates pass| G
 G --> F["Founder decides on exact head, base and target"]
```

The example shows development with REV. Apply Q18 for other workflows. The active owner investigates CI failures and repairs defects in its own work directly. A cross-role request must have a remaining allowance. Missing required evidence blocks progression. Await owner decisions under Q20. See the [lifecycle](Delivery%20Lifecycle%20Design.md) for holds, integration, cleanup and completion. LOG and RETRO run separately after registered completion.

**Review coverage.** Corrections after REV can change the final head. QA2 discloses the gap and verifies the actual candidate. A previous review cannot establish inspection of a later revision.

### 3.3 Session lifecycle and handoffs

```mermaid
sequenceDiagram
 participant A as QA1
 participant D as DEV
 participant R as REV
 participant V as QA2
 A->>D: Branch, base, test revision and findings
 alt Independent test defect
 D->>A: Request a bounded correction
 A->>R: Test repair, successful CI and checked ready PR
 else DEV candidate passes
 D->>R: Successful CI and checked ready PR
 end
 opt Technical correction
 R->>D: Return technical findings
 D->>R: Revised PR and fresh checks
 end
 R->>V: Start independent verification after review
 V->>V: Record expectations before reading tests
 V->>V: Inspect coverage, run acceptance and final CI
 opt Test correction
 V->>A: Request independent suite repair
 A->>V: Return updated PR and CI to retained QA2
 end
 opt Code correction
 V->>D: Request implementation repair
 D->>V: Return updated PR and CI to retained QA2
 end
 V->>V: Reassess, disclose review coverage and apply approval gate
```

Each arrow represents an authorized addressed handoff via the routing mechanism. The daemon validates one outcome per assignment. Every activation needs a fresh assignment. In active supervision each applicable delivery arrow goes through assigned SUP. The next role takes ownership after verified release, handoff and sender settlement. No delivery session runs concurrently with another. The founder gate closes QA1, DEV, REV and QA2. A separate integration assignment follows only where authorized.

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
| [LLM-127](https://linear.app/ai-reference-library/issue/LLM-127) | Five original decisions, stage classification amendment and all 11 independent Board improvements recorded; see [MVP Acceptance and Roadmap](MVP%20Acceptance%20and%20Roadmap.md). M1 established 14 M2 placeholders. PLAN subsequently specified the four S0 trials. Keep the remaining ten placeholders for later planning, reporting validation optional under Q32 and S5 deferrals outside the acceptance path. |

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

- 16 December 2026 — Applied the [Q20 handoff rule](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-e1a2b15b-c202-4bdd-a2d8-483983ac740d) and [S5 classification](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8ca77f35-01ad-4512-b970-485d4c97f882). The [QA role split](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-751bf9bd-7775-4f5d-9397-954add05fb1f), [shared CI and ready PR](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-24971ee4-8e88-43b4-b8a6-939551d96cfa) and [directed correction allowances](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-746d70d6-36de-4e8d-bb16-b5dbbc04a49b) supersede the earlier shared QA session, draft-first PR and mandatory DEV return for a green QA1 repair. Preserve accepted history and used counters. No execution, publication or merge authority is inferred.

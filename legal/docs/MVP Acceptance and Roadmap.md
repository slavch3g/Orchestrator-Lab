# MVP acceptance and implementation roadmap

**Status:** Five original founder-approved design decisions, stage classification amendment and all 11 independent M1 Board improvement approvals, 16 December 2026. The [subsequent reporting amendment](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8edae7cb-21b0-441a-9007-4ec6c4fee1c7) applies. M1 accepted by the founder on 16 December 2026 ([decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-611c8451-b05f-4370-9059-74cc3229e759)). Planning only: no implementation, deployment or live execution authorized.

**Authority:** [LLM-127](https://linear.app/ai-reference-library/issue/LLM-127), [living MVP design](Orchestrator%20MVP%20Design.md), [PLAN](../roles/PLAN.md), [DT](../governance/DT.md), [Control Plane Design](Control%20Plane%20Design.md), [Daemon Design](Daemon%20Design.md), [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md), [Observability Design](Observability%20Design.md). Read the latest decision comments and amendments. This matrix is a planning-level traceability and test-oracle proposal, not proof of implementation or a frozen detailed test plan.

## 1. Approved acceptance threshold

Complete three consecutive eligible real development issues through verified integration, cleanup and Done. Fix eligibility and order up front. Record every attempt, failure and intervention. A delivery failure or routine manual assistance resets the streak. A new attempt cannot erase a failed delivery. Reserved founder decisions and approvals remain permitted.

Across the three deliveries, demonstrate autonomous authenticated role transitions, at least one bounded correction that changes an artifact and passes reassessment, applicable review, QA and CI evidence, explicit founder merge approval, verified integration and cleanup. No routine manual prompt copying, handoff copying or terminal intervention.

**Reporting is a separate optional test (§4.1).** Automatic and interactive LOG/RETRO remain in S3. Skipping the test or encountering a failure in post-Done registration, report storage or comment publication has no effect on the streak, MVP acceptance, Done or labels. Missing reports and comments have the same treatment. Required delivery records and authenticated handoff comments remain mandatory.

Founder retains authorization, reserved decisions and approvals. Demonstrate the negative paths separately through controlled tests, including malformed/stale/duplicate handoffs, authentication/authorization failures, correction exhaustion, candidate/target changes, command expiry, connectivity loss, unexpected session failure and revocation. No offline command or telemetry replay, technical role sandboxing, automatic recovery or other M3 requirement is a pass criterion.

The acceptance demonstration uses the approved issue-specific workflow, one active DT, one checkout and sequential role execution. A successful command, heartbeat, model output or agent assertion alone is not proof of completed delivery. Do not select or execute acceptance issues before explicit founder authorization.

## 2. M2 placeholders and stages

All fourteen issues are heading-only Backlog records in M2 (Build minimal viable product); no descriptions, estimates, readiness claims or exact implementation dependencies added in M1. The founder-approved **Implementation Stage** group is mutually exclusive and independent of M2 milestone classification, Planned and Agent phase.

| Stage | Issue | Heading |
|---|---|---|
| S0 — Validation | [LLM-141](https://linear.app/ai-reference-library/issue/LLM-141) | Validate installed Codex app-server model selection, session lifecycle and sanitized event capture |
| S0 — Validation | [LLM-142](https://linear.app/ai-reference-library/issue/LLM-142) | Validate live ChatGPT–Railway–local daemon–Codex control path |
| S0 — Validation | [LLM-143](https://linear.app/ai-reference-library/issue/LLM-143) | Validate authenticated QA–PLAN–same QA handoff and single accepted transition per assignment |
| S0 — Validation | [LLM-144](https://linear.app/ai-reference-library/issue/LLM-144) | Validate confirmed interruption, logical closure and safe handling of uncertain execution |
| S1 — Foundation | [LLM-130](https://linear.app/ai-reference-library/issue/LLM-130) | Set up Railway infrastructure |
| S1 — Foundation | [LLM-136](https://linear.app/ai-reference-library/issue/LLM-136) | Implement hosted control-plane application |
| S1 — Foundation | [LLM-129](https://linear.app/ai-reference-library/issue/LLM-129) | Implement the local Orchestrator daemon |
| S2 — Delivery | [LLM-132](https://linear.app/ai-reference-library/issue/LLM-132) | Implement authenticated handoffs and approval gates |
| S2 — Delivery | [LLM-131](https://linear.app/ai-reference-library/issue/LLM-131) | Implement delivery workflow routing |
| S2 — Delivery | [LLM-133](https://linear.app/ai-reference-library/issue/LLM-133) | Implement agent-managed delivery operations |
| S3 — Observability | [LLM-137](https://linear.app/ai-reference-library/issue/LLM-137) | Implement telemetry collection and persistence |
| S3 — Observability | [LLM-138](https://linear.app/ai-reference-library/issue/LLM-138) | Implement LOG and RETRO reporting |
| S3 — Observability | [LLM-139](https://linear.app/ai-reference-library/issue/LLM-139) | Implement read-only health dashboard |
| S4 — Validation | [LLM-140](https://linear.app/ai-reference-library/issue/LLM-140) | Validate MVP end-to-end acceptance |

```mermaid
flowchart LR
 S0[S0 Early feasibility validation] --> S1[S1 Foundation]
 S1 --> S2[S2 Delivery]
 S2 --> S3[S3 Observability]
 S3 --> S4[S4 Validation]
 S0 -.->|Basic diagnostics| S1
 S1 -.->|Basic telemetry; React UI in S3| S3
```

S0 is a feasibility gate before full implementation, not a second end-to-end acceptance stage. Under separately authorized limited trials, prove the actual ChatGPT OAuth/MCP → Railway application → outbound local daemon → installed Codex app-server path, model/reasoning and session creation/resumption, basic sanitized diagnostics, an authenticated QA → PLAN → same QA thread handoff with a fresh assignment ID on each activation and at most one accepted transition per assignment, confirmed interruption/logical closure and safe uncertain-launch handling. Record actual observed evidence and escalate unresolved material gaps before proceeding to full implementation. S1 then establishes production-intended minimum foundation and basic telemetry. S2 validates delivery routes/gates, branch/PR, QA-owned test repair and CI, rejected approval, head/base movement, final versus reviewed revisions and one merge/cleanup. S3 implements full telemetry, automatic and interactive reporting and the React health UI. S4 assesses the three-issue streak and controlled delivery failures. Keep optional reporting results separate. These are approved stages, not strict all-to-all issue dependencies beyond the S0 feasibility gate. PLAN determines precise sequencing, independently verifiable subissues and prerequisites, including minimal test infrastructure needed in S0; avoid duplicate work. No concurrent DTs, execution or new infrastructure automatically authorized.

## 3. Requirements-to-evidence traceability

M2 references identify **candidate ownership** for PLAN to validate/decompose. LLM-140 assembles delivery evidence independently of the optional reporting test. Keep all 33 requirements traceable. Apply §4.1 to reporting alone, including the reporting parts of mixed rows. Telemetry, health, access controls and delivery evidence stay mandatory. Q numbering follows the living MVP design, including later approved amendments.

| Requirement | Candidate M2 ownership | Expected observable evidence / pass oracle |
|---|---|---|
| Q1 — Useful minimum outcome | 129, 131–133, 140 | Three real development deliveries through verified cleanup and Done without routine manual intervention. |
| Q2 — Communication | 132, 133 | Issue specification and structured addressed Linear outcomes, PR technical evidence and links; decisions in owning issue comments; no unauthorized scope edit. |
| Q3 — Deterministic orchestration | 143, 129, 131, 132 | Versioned machine-readable workflow. QA → PLAN → same QA thread with a fresh assignment ID on each activation. Accept at most one valid transition per assignment. Altered, stale or duplicate registrations never trigger work. No mandatory SUP or daemon status writes. |
| Q4 — Role assignment | 129, 131 | Founder-authorized issue-specific flow starts QA for development, triggers only needed roles; non-development selects appropriate verification. |
| Q5 — Sessions and recovery | 141, 143, 144, 129, 131, 136 | Persistent role threads, idle/resume behavior, closure at approval, fresh DEV integration; lost session halts workflow, explicit reauthorization only. |
| Q6 — Role boundaries | 131, 133, 138 | Verify role responsibilities, test ownership and independent REV/QA evidence. SUP remains optional. Assess LOG and RETRO separately under §4.1. |
| Q7 — Instruction sources | 129, 133 | Bootstrap references resolve approved role contracts, DT and project profile; missing source blocks rather than bypasses governance. |
| Q8 — Runtime | 141, 142, 144, 129, 138 | Verify the installed Codex app-server and local automated PLAN corrections. Reject unsupported runtime or model substitution. Interactive and local reporting checks belong to §4.1. |
| Q9 — Control plane | 142, 130, 136 | Two Railway services; authenticated founder MCP operations, REST-only daemon connection, shared PostgreSQL, no additional workers/broker. |
| Q10 — Online commands | 136, 129 | Six states, durable audit and idempotent acceptance; unavailable/expired commands never replay; command completion distinct from issue completion. |
| Q11 — Health and fail-stop | 141, 142, 144, 129, 136, 137, 139 | 2s/15s/45s/45s configurable defaults; stop/revocation, loss of connection, stale heartbeat and explicit resume verified; no telemetry replay. |
| Q12 — Dashboard | 139 | Read-only health UI; no controls, report browser, history or configuration; stale state clearly marked. |
| Q13 — DT scope | 129, 131, 138 | One globally active DT and sequential role execution. Delivery ends before post-cleanup reporting. |
| Q14 — Initialization/delegation | 129, 131 | On-demand role initialization, planned configuration, bounded authority; no redundant founder staffing approvals or automatic reserved action. |
| Q15 — Permissions | 129, 132, 133, 136 | Context-based role restrictions and explicit grants; daemon no direct repository operations or lifecycle writes; authenticated control authority remains distinct from local isolation. |
| Q16 — Identity | 132, 136 | Founder OAuth, daemon service token, session-scoped credentials; role/session/attempt binding rejects forged claims and unauthorized founder action. |
| Q17 — Workspace/concurrency | 129, 133 | One checkout, no worktree requirement; sequential active roles; DEV cannot modify QA tests by contract, REV read-only; disclose behavioral-control limits. |
| Q18 — Git and CI | 131, 133 | Explicit approved Planned target; QA creates llm-XXX/commits tests; one DEV draft PR marked ready before REV; DEV-requested QA-owned test correction with QA running required CI before DEV resumes; revision-specific review/QA/CI; QA-driven implementation corrections return directly to QA. |
| Q19 — Merge and cleanup | 132, 133 | Exact head/target/tested-base approval; changed head/base requires pause, affected gates revalidated and renewed QA-requested approval; fresh online check before merge; in-flight uncertainty verified, never blindly retried; founder rejection hold and tracker ownership; fresh DEV squash merges, syncs target, deletes issue branches and verifies before Done; failed cleanup never repeats merge. |
| Q20 — Linear labels | 131, 133, 138 | Self-managed active role updates with one Agent phase; correct milestone/stage/Planned preservation; For approval when PLAN needs founder decision, Blocked for exhaustion; rejected approval reconciled by founder/explicitly instructed ChatGPT, not daemon; no invented labels. Check reporting side effects separately under §4.1. |
| Q21 — Corrections | 131, 132 | Default limit 1, independent per-route counters (including DEV→QA), no reset by revisit; bounded successful correction and exhausted blocker escalation; new attempt only after explicit authorization. |
| Q22 — Events | 129, 136, 137, 138 | Six-category event capture, source attribution, correlation and deduplication; supported metrics only, sanitized transport, no file tailing or continuous LOG agent. |
| Q23 — Persistence | 136, 137, 138 | Verify authorized evidence access, unique events, retention and missing-data disclosure. Of the eight core entities, check versioned Markdown/JSONB reports separately under §4.1. |
| Q24 — Report access (optional test, §4.1) | 136, 138, 139 | Interactive and local LOG/RETRO scoped evidence/report operations; track completion registration, persistence and publication separately; central storage and both automatic comments, no automatic retry. Dashboard checks stay under Q12. |
| Q25 — Retrospective (optional test, §4.1) | 138 | LOG current-issue facts only; RETRO references exact persisted current LOG version, relevant raw/historical reports, prioritized recommendations with evidence and limitations; no autonomous policy/task changes. |
| Q26 — PLAN governance | 129, 131, 133 | Validated issue specification, readiness/labels, dependencies, approved target and re-estimation/decomposition; founder-reserved decisions escalated. |
| Q27 — PLAN runtime | 129, 131 | Interactive ChatGPT PLAN and bounded automated Codex PLAN correction use approved contract; return updated specification/outcome without implementation. |
| Q28 — Project configuration | 129, 136 | Founder-authorized repo/path/target/permissions supplied and correlated; no project-registration UI or silent target changes. |
| Q29 — Context | 129, 133 | Reference-based bootstrap and session correlation; agent retrieves own artifacts, resume delta only; daemon no direct file/code operations. |
| Q30 — Model configuration | 129, 131 | PLAN-selected model/reasoning per applicable role; validate support and report unsupported settings without silent substitution. |
| Q31 — Estimates/budgets | 131, 137, 138 | Exact three-digit XYZ including zeros, independent dimensions, per-role time/model/reasoning; any 8 decomposed and approved; ≥2 scale-position rise requires approval. No credit estimate or mid-work time/credit cap. |
| Q32 — Acceptance | 140 and delivery prerequisites | Three consecutive eligible issues in fixed order. Record all attempts and interventions. Reset on failed delivery or routine manual assistance. Require a changed artifact and passing reassessment within a bounded correction. Grade controlled delivery failures separately. Link mandatory evidence for founder acceptance. Reporting has no effect on the result. |
| Q33 — Exclusions | All M2 issues, 140 | Confirm no M3 features treated as required: no concurrent DTs/worktrees, offline queue/telemetry replay, automatic recovery, separate Linear identities, expanded dashboard, unauthorized cloud delivery or unapproved technical isolation. |

## 4. Controlled delivery tests and optional reporting

The table contains the required controlled delivery tests. Use safe fixtures or approved development demonstrations. PLAN refines the exact cases, inputs, checks and evidence. Record the optional reporting result separately.

| Scenario | Expected pass oracle |
|---|---|
| Unauthorized founder operation / revoked credential | Refusal and audit evidence; no launch, merge or other reserved operation. |
| Forged, changed, stale or duplicate handoff | No unauthorized or duplicate recipient activation; at most one valid transition per unique assignment including a stale prior QA turn on same thread; no counter reset. |
| Online command expiry or unavailable daemon | Pending expires or request refused; never replayed; active work not interrupted by time/credit estimate. |
| Railway disconnection or unexpected session loss | Follow distinct approved behavior; no further role trigger without explicit authorization, no automatic recovery; missing telemetry disclosed; refuse merge initiation offline/revoked/uncertain; verify actual in-flight effect, no blind retry. |
| QA→PLAN / DEV→QA / REV→DEV / QA→DEV correction | Independent per-route limit enforced; QA alone repairs QA-owned test and itself reruns required CI; successful correction returns to authorized role; exhausted blocking finding escalates; no automatic repeat REV after ordinary QA-driven DEV correction. |
| PLAN refinement requires reserved decision | In Progress + For approval, control-plane pause, resume only on explicit approval; genuine blockers/exhaustion use Blocked. |
| Founder rejects after sessions closed | Held control plane; founder or explicitly instructed ChatGPT sets In Progress + Blocked; failed write retains hold until manual reconciliation; no automatic reattempt. |
| Changed head or target base (test separately), incomplete CI, draft PR | Do not merge; verify actual ready PR, required reviews and fresh affected evidence, QA requests renewed exact head/base approval. Demonstrate base movement under unchanged target name; head-only constraint is insufficient. |
| Cleanup failure after successful merge | Report partial outcome/blocker, do not repeat merge or falsely mark Done. |
| Telemetry with secrets, missing usage, stale health | Credentials excluded, no fabricated metrics, correct freshness and coverage disclosure. |
| Planning readiness/unsupported configuration | Incomplete issue not Planned, unsupported runtime settings reported; no permission grant or execution implied by Planned. |

### 4.1 Optional reporting test

[LLM-138](https://linear.app/ai-reference-library/issue/LLM-138) retains automatic and interactive reporting in S3. If this test runs, record its result separately from [LLM-140](https://linear.app/ai-reference-library/issue/LLM-140). A skipped or failed test cannot block acceptance or reset the delivery streak.

- After verified cleanup and Done, observe completion registration, automatic LOG followed by RETRO in separate sessions, the exact saved LOG version used by RETRO, both stored reports and both Linear report comments.
- Exercise lost registration, failed storage and failed comment publication separately. Surface gaps, preserve Done and labels, and avoid automatic retries or replay. Missing LOG storage stops RETRO. A missing LOG comment still allows RETRO to use the saved version.
- Check scoped interactive and local on-demand access separately. An on-demand report cannot establish that automatic reporting ran.

## 5. Separate PLAN handoff for M2

After M1 artifact acceptance and closure, activate PLAN in a separate ChatGPT conversation. Read latest authoritative role/governance files and Linear decision records. Build Orchestrator-Lab independently. Fiezy, previous Orchestrator and previously identified open-source repositories are research references, not implementation templates. Inspect relevant evidence, compare alternatives, verify licenses where reuse is contemplated, and avoid direct copying/migration or automatic adoption. Escalate material unresolved decisions; no assumption that a prior fork preference still applies.

PLAN first defines the four S0 issues (LLM-141–144) with minimum practical validation scope, exact boundaries, prerequisites and dependencies, issue-specific role flows, acceptance evidence, model/reasoning/time and XYZ estimates, approved targets and necessary subissues. Remaining ten issues retain title-only placeholders until subsequent planning; use actual S0 evidence to inform that work. Apply latest labeling procedure and preserve stage/milestone classification. Validate each issue before Planned; an unsplit issue with any digit 8 is not ready. Present verified implementation roadmap and requirements coverage for founder approval. The M1 design approval and later roadmap approval are not delivery authorization. No installation, app code changes, infrastructure deployment, merges or live feasibility trials without separate authorization.

## 6. Status and remaining validation

The design decisions and placeholder classification are approved, including all 11 independent Board improvement dispositions. The founder subsequently separated reporting validation from MVP acceptance. The independent Board reassessment preceded this change. Exact issue specs, dependencies, target branches and estimates are deliberately deferred to PLAN after M1. Candidate API/hash/schema/credential and app-server interfaces remain untested. All runtime demonstrations remain M2 work. The independent Board's median forecast was 7/10 (previously 6/10), not a measured success probability; its reassessment preceded the reporting amendment. The founder accepted M1 and authorized LLM-127 closure ([decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-611c8451-b05f-4370-9059-74cc3229e759)). The next action is S0 planning only. Separate founder authorization is required to run live trials, and observed S0 results determine whether the full build may proceed.

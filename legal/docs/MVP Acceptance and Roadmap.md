# MVP acceptance and implementation roadmap

**Status:** Five founder-approved design decisions and stage classification amendment, 16 December 2026. Artifact pending final M1 acceptance. Planning only: no implementation, deployment or live execution authorized.

**Authority:** [LLM-127](https://linear.app/ai-reference-library/issue/LLM-127), [living MVP design](Orchestrator%20MVP%20Design.md), [PLAN](../roles/PLAN.md), [DT](../governance/DT.md), [Control Plane Design](Control%20Plane%20Design.md), [Daemon Design](Daemon%20Design.md), [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md), [Observability Design](Observability%20Design.md). Read the latest decision comments and amendments. This matrix is a planning-level traceability and test-oracle proposal, not proof of implementation or a frozen detailed test plan.

## 1. Approved acceptance threshold

Complete three consecutive real development issues through the finished Orchestrator MVP. Collectively demonstrate autonomous authenticated role transitions, at least one successful bounded correction cycle, explicit founder merge approval, verified integration and cleanup, automatic LOG followed by RETRO with central persistence and both issue comments, and no manual prompt copying, routine handoff copying or normal-operation terminal intervention.

Founder retains authorization, reserved decisions and approvals. Demonstrate the negative paths separately through controlled tests, including malformed/stale/duplicate handoffs, authentication/authorization failures, correction exhaustion, candidate/target changes, command expiry, connectivity loss, unexpected session failure, revocation and reporting failure. Reports do not change Done or delivery labels. No offline command or telemetry replay, technical role sandboxing, automatic recovery or other M3 requirement is a pass criterion.

The acceptance demonstration uses the approved issue-specific workflow, one active DT, one checkout and sequential role execution. A successful command, heartbeat, model output or agent assertion alone is not proof of completed delivery. Do not select or execute acceptance issues before explicit founder authorization.

## 2. M2 placeholders and stages

All ten issues are heading-only Backlog records in M2 (Build minimal viable product); no descriptions, estimates, readiness claims or exact implementation dependencies added in M1. The founder-approved **Implementation Stage** group is mutually exclusive and independent of M2 milestone classification, Planned and Agent phase.

| Stage | Issue | Heading |
|---|---|---|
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
 S1[S1 Foundation] --> S2[S2 Delivery]
 S2 --> S3[S3 Observability]
 S3 --> S4[S4 Validation]
 S1 -.->|Basic telemetry begins in foundation| S3
```

This diagram represents approved implementation stages, not strict all-to-all issue dependencies. PLAN will determine exact sequencing and independently verifiable subissues, resolve cross-stage prerequisites and avoid duplicate work. Independent planning does not authorize concurrent DTs, execution or new infrastructure.

## 3. Requirements-to-evidence traceability

M2 references identify **candidate ownership** for PLAN to validate/decompose. LLM-140 assembles final acceptance evidence across the implementation issues. Q numbering follows the living MVP design, including later approved amendments.

| Requirement | Candidate M2 ownership | Expected observable evidence / pass oracle |
|---|---|---|
| Q1 — Useful minimum outcome | 129, 131–133, 138, 140 | Three real development deliveries, full authorized lifecycle and automatic reports; no routine manual prompt/handoff/terminal steps. |
| Q2 — Communication | 132, 133 | Issue specification and structured addressed Linear outcomes, PR technical evidence and links; decisions in owning issue comments; no unauthorized scope edit. |
| Q3 — Deterministic orchestration | 129, 131, 132 | Matching authenticated comment registration triggers only permitted recipient once; altered, stale and duplicate comments do not trigger work; no mandatory SUP or daemon status writes. |
| Q4 — Role assignment | 129, 131 | Founder-authorized issue-specific flow starts QA for development, triggers only needed roles; non-development selects appropriate verification. |
| Q5 — Sessions and recovery | 129, 131, 136 | Persistent role threads, idle/resume behavior, closure at approval, fresh DEV integration; lost session halts workflow, explicit reauthorization only. |
| Q6 — Role boundaries | 131, 133, 138 | Role-specific responsibilities and test ownership verified; independent REV/QA evidence, optional SUP, factual LOG and history-aware RETRO. |
| Q7 — Instruction sources | 129, 133 | Bootstrap references resolve approved role contracts, DT and project profile; missing source blocks rather than bypasses governance. |
| Q8 — Runtime | 129, 138 | Installed Codex app-server capability verification, local automated PLAN corrections and interactive/local reporting; no unsupported runtime/model substitution. |
| Q9 — Control plane | 130, 136 | Two Railway services; authenticated founder MCP operations, REST-only daemon connection, shared PostgreSQL, no additional workers/broker. |
| Q10 — Online commands | 136, 129 | Six states, durable audit and idempotent acceptance; unavailable/expired commands never replay; command completion distinct from issue completion. |
| Q11 — Health and fail-stop | 129, 136, 137, 139 | 2s/15s/45s/45s configurable defaults; stop/revocation, loss of connection, stale heartbeat and explicit resume verified; no telemetry replay. |
| Q12 — Dashboard | 139 | Read-only health UI; no controls, report browser, history or configuration; stale state clearly marked. |
| Q13 — DT scope | 129, 131, 138 | One globally active DT, sequential role work; post-cleanup reports separate from completed delivery and delivery sessions. |
| Q14 — Initialization/delegation | 129, 131 | On-demand role initialization, planned configuration, bounded authority; no redundant founder staffing approvals or automatic reserved action. |
| Q15 — Permissions | 129, 132, 133, 136 | Context-based role restrictions and explicit grants; daemon no direct repository operations or lifecycle writes; authenticated control authority remains distinct from local isolation. |
| Q16 — Identity | 132, 136 | Founder OAuth, daemon service token, session-scoped credentials; role/session/attempt binding rejects forged claims and unauthorized founder action. |
| Q17 — Workspace/concurrency | 129, 133 | One checkout, no worktree requirement; sequential active roles; DEV cannot modify QA tests by contract, REV read-only; disclose behavioral-control limits. |
| Q18 — Git and CI | 131, 133 | Explicit approved Planned target; QA creates llm-XXX/commits tests; one DEV draft PR, revision-specific review/QA/CI; QA corrections return directly to QA. |
| Q19 — Merge and cleanup | 132, 133, 138 | Exact candidate/target approval; renewed approval if changed; fresh DEV squash merges, syncs target, deletes issue branches and verifies before Done; failed cleanup never repeats merge; separate reports. |
| Q20 — Linear labels | 131, 133, 138 | Self-managed active role updates with one Agent phase; correct milestone/stage/Planned preservation; no invented labels; reporting leaves delivery labels unchanged. |
| Q21 — Corrections | 131, 132 | Default limit 1, independent per-route counters, no reset by revisit; bounded successful correction and exhausted blocker escalation; new attempt only after explicit authorization. |
| Q22 — Events | 129, 136, 137, 138 | Six-category event capture, source attribution, correlation and deduplication; supported metrics only, sanitized transport, no file tailing or continuous LOG agent. |
| Q23 — Persistence | 136, 137, 138 | Eight core entities, authorized evidence access, unique events, versioned Markdown/JSONB reports; retention throughout MVP; missing data disclosed. |
| Q24 — Report access | 136, 138, 139 | Interactive and local LOG/RETRO, central storage and issue comments; report retrieval via MCP, dashboard health only. |
| Q25 — Retrospective | 138 | LOG current-issue facts only; RETRO uses current LOG, relevant raw/historical reports, prioritized recommendations with evidence and limitations; no autonomous policy/task changes. |
| Q26 — PLAN governance | 129, 131, 133 | Validated issue specification, readiness/labels, dependencies, approved target and re-estimation/decomposition; founder-reserved decisions escalated. |
| Q27 — PLAN runtime | 129, 131 | Interactive ChatGPT PLAN and bounded automated Codex PLAN correction use approved contract; return updated specification/outcome without implementation. |
| Q28 — Project configuration | 129, 136 | Founder-authorized repo/path/target/permissions supplied and correlated; no project-registration UI or silent target changes. |
| Q29 — Context | 129, 133 | Reference-based bootstrap and session correlation; agent retrieves own artifacts, resume delta only; daemon no direct file/code operations. |
| Q30 — Model configuration | 129, 131 | PLAN-selected model/reasoning per applicable role; validate support and report unsupported settings without silent substitution. |
| Q31 — Estimates/budgets | 131, 137, 138 | Exact three-digit XYZ including zeros, independent dimensions, per-role time/model/reasoning; any 8 decomposed and approved; ≥2 scale-position rise requires approval. No credit estimate or mid-work time/credit cap. |
| Q32 — Acceptance | 140, all preceding issues | Three consecutive real development issues plus controlled failure tests, evidence linked to requirements and founder acceptance; no unresolved mandatory gate claimed passed. |
| Q33 — Exclusions | All M2 issues, 140 | Confirm no M3 features treated as required: no concurrent DTs/worktrees, offline queue/telemetry replay, automatic recovery, separate Linear identities, expanded dashboard, unauthorized cloud delivery or unapproved technical isolation. |

## 4. Controlled negative demonstrations

Use safe controlled test fixtures or approved development demonstrations, not destructive production actions. PLAN refines exact test cases, inputs, checks and evidence requirements.

| Scenario | Expected pass oracle |
|---|---|
| Unauthorized founder operation / revoked credential | Refusal and audit evidence; no launch, merge or other reserved operation. |
| Forged, changed, stale or duplicate handoff | No unauthorized or duplicate recipient activation; no counter reset. |
| Online command expiry or unavailable daemon | Pending expires or request refused; never replayed; active work not interrupted by time/credit estimate. |
| Railway disconnection or unexpected session loss | Follow distinct approved behavior; no further role trigger without explicit authorization, no automatic recovery; missing telemetry disclosed. |
| QA→PLAN / REV→DEV / QA→DEV correction | Per-route limit enforced; successful correction returns to authorized role; exhausted blocking finding escalates; no automatic repeat REV after QA correction. |
| Changed candidate/target and incomplete CI | Do not merge; require fresh applicable evidence and exact approval as appropriate. |
| Cleanup failure after successful merge | Report partial outcome/blocker, do not repeat merge or falsely mark Done. |
| Reporting failure after Done | Existing delivery status/labels unchanged; missing report visibly incomplete/failed; no unapproved replay. |
| Telemetry with secrets, missing usage, stale health | Credentials excluded, no fabricated metrics, correct freshness and coverage disclosure. |
| Planning readiness/unsupported configuration | Incomplete issue not Planned, unsupported runtime settings reported; no permission grant or execution implied by Planned. |

## 5. Separate PLAN handoff for M2

After M1 artifact acceptance and closure, activate PLAN in a separate ChatGPT conversation. Read latest authoritative role/governance files and Linear decision records. Build Orchestrator-Lab independently. Fiezy, previous Orchestrator and previously identified open-source repositories are research references, not implementation templates. Inspect relevant evidence, compare alternatives, verify licenses where reuse is contemplated, and avoid direct copying/migration or automatic adoption. Escalate material unresolved decisions; no assumption that a prior fork preference still applies.

PLAN defines all ten issues, exact boundaries, prerequisites and dependencies, issue-specific role flows, acceptance evidence, model/reasoning/time and XYZ estimates, approved targets and necessary subissues. Apply latest labeling procedure and preserve stage/milestone classification. Validate each issue before Planned; an unsplit issue with any digit 8 is not ready. Present verified implementation roadmap and requirements coverage for founder approval. The M1 design approval and later roadmap approval are not delivery authorization. No installation, app code changes, infrastructure deployment, merges or live feasibility trials without separate authorization.

## 6. Status and remaining validation

The design decisions and placeholder classification are approved. Exact issue specs, dependencies, target branches and estimates are deliberately deferred to PLAN after M1. Candidate API/hash/schema/credential and app-server interfaces remain untested. All runtime demonstrations remain M2 work. The founder must accept this final M1 artifact before LLM-127 is marked Done.

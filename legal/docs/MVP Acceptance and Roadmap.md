# MVP acceptance and implementation roadmap

**Status:** Five original founder-approved design decisions, stage classification amendment and all 11 independent M1 Board improvement approvals, 16 December 2026. The [subsequent reporting amendment](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8edae7cb-21b0-441a-9007-4ec6c4fee1c7) applies. M1 accepted by the founder on 16 December 2026 ([decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-611c8451-b05f-4370-9059-74cc3229e759)). Planning only: no implementation, deployment or live execution authorized.

**Delivery amendments, 16 December 2026.** [CI and ready PR ownership](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-24971ee4-8e88-43b4-b8a6-939551d96cfa), [QA1 and QA2](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-751bf9bd-7775-4f5d-9397-954add05fb1f) and [directed correction allowances](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-746d70d6-36de-4e8d-bb16-b5dbbc04a49b). Apply the [handoff amendment](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-e1a2b15b-c202-4bdd-a2d8-483983ac740d) and [M2 stage amendment](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8ca77f35-01ad-4512-b970-485d4c97f882). These changes grant no execution, publication or spending authority.

**Authority:** [LLM-127](https://linear.app/ai-reference-library/issue/LLM-127), [living MVP design](Orchestrator%20MVP%20Design.md), [PLAN](../roles/PLAN.md), [DT](../governance/DT.md), [Control Plane Design](Control%20Plane%20Design.md), [Daemon Design](Daemon%20Design.md), [Delivery Lifecycle Design](Delivery%20Lifecycle%20Design.md), [Observability Design](Observability%20Design.md). Read the latest decision comments and amendments. This matrix is a planning-level traceability and test-oracle proposal, not proof of implementation or a frozen detailed test plan.

## 1. Approved acceptance threshold

Complete three consecutive eligible real development issues through verified integration, cleanup and Done. Fix eligibility and order up front. Record every attempt, failure and intervention. A delivery failure or routine manual assistance resets the streak. A new attempt cannot erase a failed delivery. Reserved founder decisions and approvals remain permitted.

Across the three deliveries, demonstrate autonomous authenticated role transitions, at least one bounded correction that changes an artifact and passes reassessment, applicable review, QA1 test authorship, independent QA2 verification and revision-specific CI evidence, explicit founder merge approval, verified integration and cleanup. No routine manual prompt copying, handoff copying or terminal intervention.

**Reporting is a separate optional test (§4.1).** Automatic and interactive LOG/RETRO remain in S3. Skipping the test or encountering a failure in post-Done registration, report storage or comment publication has no effect on the streak, MVP acceptance, Done or labels. Missing reports and comments have the same treatment. Required delivery records and authenticated handoff comments remain mandatory.

Founder retains authorization, reserved decisions and approvals. Demonstrate the negative paths separately through controlled tests, including malformed/stale/duplicate handoffs, authentication/authorization failures, correction exhaustion, candidate/target changes, command expiry, connectivity loss, unexpected session failure and revocation. No offline command or telemetry replay, technical role sandboxing, automatic recovery or other M3 requirement is a pass criterion.

The acceptance demonstration uses the approved issue-specific workflow, one active DT, one checkout and sequential role execution. A successful command, heartbeat, model output or agent assertion alone is not proof of completed delivery. Do not select or execute acceptance issues before explicit founder authorization.

## 2. M2 placeholders and stages

M1 created fourteen heading-only Backlog records in M2 (Build minimal viable product). The table includes the later S5 deferral. Read each current issue for its specification and readiness. The founder-approved **Implementation Stage** group is mutually exclusive and independent of M2 milestone classification, Planned and Agent phase.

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
| S5 — Post-MVP | [LLM-145](https://linear.app/ai-reference-library/issue/LLM-145) | Verify the runtime model and reasoning effort for each Codex turn |

S5 stays in M2. A deferred issue may link to its source but cannot block S0–S4 or MVP acceptance. Keep new deferrals in Backlog without Planned or Agent phase until separately planned. M3 remains distinct.

```mermaid
flowchart LR
 S0[S0 Early feasibility validation] --> S1[S1 Foundation]
 S1 --> S2[S2 Delivery]
 S2 --> S3[S3 Observability]
 S3 --> S4[S4 Validation]
 S0 -.->|Basic diagnostics| S1
 S1 -.->|Basic telemetry; React UI in S3| S3
```

S0 is the early feasibility gate. In separately authorized limited trials, demonstrate the ChatGPT OAuth/MCP → Railway application → outbound local daemon → installed Codex app-server path. Verify supported model and effort requests, thread creation and resumption, sanitized diagnostics, authenticated handoff, interruption, logical closure and safe handling of uncertain launches. In LLM-143 the measured QA → PLAN → same QA thread exchange uses fresh assignment IDs and accepts at most one transition per assignment. Keep those probe actors separate from delivery QA1 and QA2. S0 results do not count toward the three-issue streak.

Under the [founder waiver](https://linear.app/ai-reference-library/issue/LLM-141/validate-installed-codex-app-server-model-selection-session-lifecycle#comment-9566268f-93ee-481e-a1f6-fb1577d26b13), LLM-145 defers proof of each turn’s runtime-resolved model and effort. Report unavailable values as unknown. Missing per-turn telemetry for those fields alone cannot block acceptance. Hold on unsupported selections, missing explicit request evidence, reported mismatches, contradictory evidence or unresolved reroutes. Retain all other required checks and escalate unresolved material gaps.

S1 establishes the production foundation and basic telemetry. S2 validates delivery routes, ownership of CI and the single ready PR, independent QA1 test repair and QA2 verification, rejected approval, head/base movement, final versus reviewed revisions and one merge/cleanup. S3 implements full telemetry, automatic and interactive reporting and the React health UI. S4 assesses the three-issue streak and controlled delivery failures. Keep optional reporting results separate. PLAN determines precise dependencies, independently verifiable subissues and minimum test infrastructure. Beyond the S0 gate, stage order alone does not impose all-to-all issue dependencies. No concurrent DTs, execution or new infrastructure are authorized by classification.

## 3. Requirements-to-evidence traceability

M2 references identify **candidate ownership** for PLAN to validate/decompose. LLM-140 assembles delivery evidence independently of the optional reporting test. Keep all 33 requirements traceable. Apply §4.1 to reporting alone, including the reporting parts of mixed rows. Telemetry, health, access controls and delivery evidence stay mandatory. Q numbering follows the living MVP design, including later approved amendments.

| Requirement | Candidate M2 ownership | Expected observable evidence / pass oracle |
|---|---|---|
| Q1 — Useful minimum outcome | 129, 131–133, 140 | Three real development deliveries through verified cleanup and Done without routine manual intervention. |
| Q2 — Communication | 132, 133 | Every assigned role supplies matching first-line verdicts in the final reply and addressed outcome. Verify exact versioned HANDOFF.md and any required PROMPT.md on the issue, prior versions, access, PR evidence links and decision comments. Reject a missing or altered file. Preserve scope. |
| Q3 — Deterministic orchestration | 143, 129, 131, 132 | Versioned machine-readable workflow. LLM-143 uses QA → PLAN → same QA probe thread with fresh assignments. Accept at most one valid transition per assignment. Reject altered, stale or duplicate registrations. On delivery transitions verify sender-authored prompts in escalation-only and independent SUP review, unchanged original and SUP-authored prompt in active mode. No daemon status writes. |
| Q4 — Role assignment | 129, 131 | Founder-authorized development starts with QA1. After required REV, use a fresh, separate QA2 session for final verification. Trigger only required roles. Non-development selects appropriate verification. |
| Q5 — Sessions and recovery | 141, 143, 144, 129, 131, 136 | Retain QA1 for test corrections and QA2 for its own reassessments with fresh assignments. Verify idle/resume behavior, closure at approval and fresh DEV integration. Lost session halts workflow until explicit reauthorization. |
| Q6 — Role boundaries | 131, 133, 138 | QA1 owns independent tests and checklist. DEV owns application and implementation tests. REV and QA2 make no tracked edits. QA2 records independent expectations from approved requirements and amendments before inspecting the suite. Apply the selected supervision mode. Keep answers and detailed handoffs away from fresh QA2 until independent expectations are recorded. Assess LOG and RETRO separately under §4.1. |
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
| Q17 — Workspace/concurrency | 129, 133 | One checkout with sequential active roles. Check that QA1 and DEV edit only their own domains and that REV and QA2 remain read-only on tracked files. Disclose behavioral-control limits. |
| Q18 — Git and CI | 131, 133 | Explicit approved target. QA1 creates llm-XXX and commits tests. Active DEV or QA1 runs CI on candidate and base before opening one ready PR or updating that PR. Verify required PR checks before REV. Green QA1 test-only fixes go directly to REV. QA2 runs acceptance checks, applicable live validations and required final CI. |
| Q19 — Merge and cleanup | 132, 133 | Approve exact head, target and tested base. Revalidate affected gates on movement and require renewed QA2-requested approval. Verify fresh online authorization before merge, check in-flight uncertainty without retry, and hold on rejection. Fresh DEV squash merges, syncs target, deletes issue branches and verifies before Done. Never repeat a merge after failed cleanup. |
| Q20 — Linear labels | 131, 133, 138 | Outgoing role verifies In Progress + Idle for an authorized agent wait or For approval for a founder decision. Verify exclusive Active role and actual phase immediately on pickup and resume before detailed work. Test assigned SUP with Supervising, verified changes, failures and release without clearing someone else’s ownership. Preserve specific correction, blocked, CI, review and completion gates, one phase at most, milestone, stage and valid Planned. Founder or explicitly instructed ChatGPT handles rejection after closure. Use existing labels. Test reporting separately under §4.1. |
| Q21 — Corrections | 131, 132 | One independent allowance per direction per attempt for QA1→PLAN, DEV→QA1, QA1→DEV, REV→DEV, QA2→DEV and QA2→QA1. Only a new accepted cross-role request charges its route. Retain counters across workflow changes. Escalate unresolved exhaustion. |
| Q22 — Events | 129, 136, 137, 138 | Six-category event capture, source attribution, correlation and deduplication; supported metrics only, sanitized transport, no file tailing or continuous LOG agent. |
| Q23 — Persistence | 136, 137, 138 | Verify authorized evidence access, unique events, retention and missing-data disclosure. Of the eight core entities, check versioned Markdown/JSONB reports separately under §4.1. |
| Q24 — Report access (optional test, §4.1) | 136, 138, 139 | Interactive and local LOG/RETRO scoped evidence/report operations; track completion registration, persistence and publication separately; central storage and both automatic comments, no automatic retry. Dashboard checks stay under Q12. |
| Q25 — Retrospective (optional test, §4.1) | 138 | LOG current-issue facts only; RETRO references exact persisted current LOG version, relevant raw/historical reports, prioritized recommendations with evidence and limitations; no autonomous policy/task changes. |
| Q26 — PLAN governance | 129, 131, 133 | Validated issue specification, readiness/labels, dependencies, approved target and re-estimation/decomposition; founder-reserved decisions escalated. |
| Q27 — PLAN runtime | 129, 131 | Interactive ChatGPT PLAN and bounded automated Codex PLAN correction use approved contract; return updated specification/outcome without implementation. |
| Q28 — Project configuration | 129, 136 | Founder-authorized repo/path/target/permissions supplied and correlated; no project-registration UI or silent target changes. |
| Q29 — Context | 129, 133 | Reference-based bootstrap and session correlation; agent retrieves own artifacts, resume delta only; daemon no direct file/code operations. |
| Q30 — Model configuration | 141, 129, 131 | Validate each PLAN-selected pair and explicit request. Inspect reported reroutes and settings. Apply §2 to missing per-turn model and effort telemetry. Runtime proof deferred to LLM-145 remains outside MVP acceptance. |
| Q31 — Estimates/budgets | 131, 137, 138 | Exact three-digit XYZ including zeros, independent dimensions, per-role time/model/reasoning; any 8 decomposed and approved; ≥2 scale-position rise requires approval. No credit estimate or mid-work time/credit cap. |
| Q32 — Acceptance | 140 and delivery prerequisites | Three consecutive eligible issues in fixed order. Record all attempts and interventions. Reset on failed delivery or routine manual assistance. Require a changed artifact and passing reassessment within a bounded correction. Grade controlled delivery failures separately. Link mandatory evidence for founder acceptance. Reporting has no effect on the result. |
| Q33 — Exclusions | All M2 issues, 140 | Exclude S5 deferrals and M3 features from acceptance. No concurrent DTs/worktrees, offline queue/telemetry replay, automatic recovery, separate Linear identities, expanded dashboard, unauthorized cloud delivery or unapproved technical isolation. |

## 4. Controlled delivery tests and optional reporting

The table contains the required controlled delivery tests. Use safe fixtures or approved development demonstrations. PLAN refines the exact cases, inputs, checks and evidence. Record the optional reporting result separately.

| Scenario | Expected pass oracle |
|---|---|
| Unauthorized founder operation / revoked credential | Refusal and audit evidence; no launch, merge or other reserved operation. |
| Forged, changed, stale or duplicate handoff | No unauthorized or duplicate recipient activation; at most one valid transition per unique assignment including a stale prior QA turn on same thread; no counter reset. |
| Online command expiry or unavailable daemon | Pending expires or request refused; never replayed; active work not interrupted by time/credit estimate. |
| Railway disconnection or unexpected session loss | Follow distinct approved behavior; no further role trigger without explicit authorization, no automatic recovery; missing telemetry disclosed; refuse merge initiation offline/revoked/uncertain; verify actual in-flight effect, no blind retry. |
| QA1 → PLAN and REV → DEV | PLAN revalidates and returns to retained QA1. DEV returns reviewed corrections to REV with fresh evidence. Check each direction independently. |
| Candidate CI and first PR | Exercise DEV and QA1 as active owner separately. A red or unverified candidate never opens a PR. Green evidence binds head and tested base. Open one ready PR, update that same PR after changes and verify required PR checks before REV. |
| Own-domain CI failure | Active owner fixes its own work and reruns CI on each changed candidate. No cross-role charge for own fixes or reruns. |
| DEV → QA1 and QA1 → DEV | Only QA1 changes independent tests and their checklist. QA1 runs CI and sends a green test-only fix straight to REV after verifying PR checks. A code defect found by QA1 goes to DEV on its own allowance. |
| Independent QA2 intake | Start fresh after REV. Record expectations from approved requirements and amendments before inspecting QA1’s suite. Demonstrate detection of a coverage gap, no tracked edits, applicable live checks and required final CI. |
| QA2 → DEV and QA2 → QA1 | Exercise code and test corrections separately. Both return with current CI to the same QA2 session on fresh assignments. No routine repeat REV. Record actual REV SHA separately from final head. |
| Directed correction limits | Use each of the six routes independently. A new accepted cross-role request charges its route once. A duplicate, return, rerun, reassessment or resumption consumes no extra cycle. A workflow change never resets counts. Block and escalate an unresolved exhausted route. |
| Waiting and resumption | Verify outgoing role sets Idle or For approval before handoff as applicable. Verify incoming role immediately sets its phase, including Investigating for DEV intake, Coding for implementation and Testing during tests. Preserve Changes requested, Blocked, CI, In Review + Reviewed and Done when applicable. |
| PLAN refinement requires reserved decision | In Progress + For approval, control-plane pause, resume only on explicit approval; genuine blockers/exhaustion use Blocked. |
| Founder rejects after sessions closed | Held control plane; founder or explicitly instructed ChatGPT sets In Progress + Blocked; failed write retains hold until manual reconciliation; no automatic reattempt. |
| Changed head or target base (test separately), incomplete CI, draft PR | Do not merge; verify actual ready PR, required reviews and fresh affected evidence, QA2 requests renewed exact head/base approval. Demonstrate base movement under unchanged target name; head-only constraint is insufficient. |
| Cleanup failure after successful merge | Report partial outcome/blocker, do not repeat merge or falsely mark Done. |
| Telemetry with secrets, missing usage, stale health | Credentials excluded, no fabricated metrics, correct freshness and coverage disclosure. |
| Planning readiness/unsupported configuration | Incomplete issue not Planned, unsupported runtime settings reported; no permission grant or execution implied by Planned. |

### 4.1 Optional reporting test

[LLM-138](https://linear.app/ai-reference-library/issue/LLM-138) retains automatic and interactive reporting in S3. If this test runs, record its result separately from [LLM-140](https://linear.app/ai-reference-library/issue/LLM-140). A skipped or failed test cannot block acceptance or reset the delivery streak.

- After verified cleanup and Done, observe completion registration, automatic LOG followed by RETRO in separate sessions, the exact saved LOG version used by RETRO, both stored reports and both Linear report comments.
- Exercise lost registration, failed storage and failed comment publication separately. Surface gaps, preserve Done and labels, and avoid automatic retries or replay. Missing LOG storage stops RETRO. A missing LOG comment still allows RETRO to use the saved version.
- Check scoped interactive and local on-demand access separately. An on-demand report cannot establish that automatic reporting ran.

## 5. Separate PLAN handoff for M2

After M1 artifact acceptance and closure, activate PLAN in a separate ChatGPT conversation. Retrieve and verify the current MVP Q20 labeling procedure, approved amendments, PLAN §9, authoritative role and governance files and Linear decision records. Follow them throughout. Every issue-related delegation must explicitly require the same procedure and decision-logging rules. Build Orchestrator-Lab independently. Fiezy, previous Orchestrator and previously identified open-source repositories are research references, not implementation templates. Inspect relevant evidence, compare alternatives, verify licenses where reuse is contemplated, and avoid direct copying/migration or automatic adoption. Escalate material unresolved decisions; no assumption that a prior fork preference still applies.

PLAN first defines the four S0 issues (LLM-141–144) with minimum practical validation scope, exact boundaries, prerequisites and dependencies, issue-specific role flows, acceptance evidence, model/reasoning/time and XYZ estimates, approved targets and necessary subissues. Use actual S0 evidence to inform later planning of the ten S1–S4 placeholders. Keep S5 deferrals separate. Apply latest labeling procedure and preserve stage/milestone classification. Validate each issue before Planned; an unsplit issue with any digit 8 is not ready. Present verified implementation roadmap and requirements coverage for founder approval. The M1 design approval and later roadmap approval are not delivery authorization. No installation, app code changes, infrastructure deployment, merges or live feasibility trials without separate authorization.

## 6. Status and remaining validation

The design decisions and placeholder classification are approved, including all 11 independent Board improvement dispositions. The founder subsequently separated reporting validation from MVP acceptance. The independent Board reassessment preceded this change. PLAN owns the issue specifications, dependencies, target branches and estimates after M1. Candidate API/hash/schema/credential and app-server interfaces remain untested. All runtime demonstrations remain M2 work. The independent Board's median forecast was 7/10 (previously 6/10), not a measured success probability; its reassessment preceded the reporting amendment. The founder accepted M1 and authorized LLM-127 closure ([decision](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-611c8451-b05f-4370-9059-74cc3229e759)). Separate founder authorization is required to run live trials, and observed S0 results determine whether the full build may proceed.

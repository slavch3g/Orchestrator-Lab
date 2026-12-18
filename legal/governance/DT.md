# DT — Delivery governance

**Status:** Approved by the project owner on 15 December 2026 (LLM-122). This contract grants no execution authorization.

**Amendment:** 16 December 2026, founder-approved independent M1 Board improvements; see the living project design and owning Linear decision records.

**Basis:** Approved delivery-design decisions and subsequent amendments, 15 December 2026. This is a reusable contract; the applicable project profile supplies mandatory stages, authorization policy, tooling, limits and enforcement mechanism. It grants no execution permissions. The current Orchestrator project profile is [Orchestrator MVP Design](../docs/Orchestrator%20MVP%20Design.md); it is maintained separately rather than duplicated here.

## 1. Purpose and authority

Deliver a planned, authorized issue against its acceptance criteria using explicitly selected roles and a predefined workflow. [PLAN](../roles/PLAN.md) specifies the issue, required roles, routing, execution prerequisites, permission requirements, models/reasoning and estimates. The owner authorizes execution and retains reserved scope, merge and deployment decisions. Do not request redundant approval for routine work already authorized. Planned is specification readiness, not authorization or proof that dependencies are complete.

Use deterministic orchestration, not a mandatory supervisory LLM. Trigger roles only as needed for the issue's workflow; do not assume a mandatory DEV or integration stage for non-implementation work. SUP is optional exception support. DEV implements; REV independently reviews; QA independently challenges and verifies outcomes. The project profile defines mandatory stages and verification gates. For a QA-first development flow, the project assigns repository preparation to an authorized agent before tracked test writes; where assigned to QA, QA prepares the issue branch from the approved target and hands off the branch, baseline/test revision, tests and readiness findings to DEV. LOG and RETRO are report-only roles outside delivery gates; the project profile determines automatic post-delivery and on-demand invocation. PLAN may participate as a bounded specification-correction role where the workflow allows, without becoming an implementation agent.

## 2. Initialization contract

Before starting, the authorized execution mechanism checks issue identity, recorded Planned readiness, dependencies, authorization, versioned machine-readable workflow where required by project, execution prerequisites, role assignments, execution configuration and applicable project constraints. PLAN assesses specification quality and subsequent amendments. The orchestrator routes authenticated outcomes and context; it does not substantively judge agent work. No work outside the authorized issue. On-site configuration and checks belong to the execution mechanism, with required operations delegated to authorized agents where direct access is prohibited.

Each first role invocation receives its role contract, common/project governance, issue specification and relevant comments, workflow diagram and permitted recipients, repository and approved target branch (where applicable), planned model/reasoning, permissions, and relevant evidence. Use versioned references and retrieve only through authorized mechanisms; verify source availability. Do not substitute unsupported models or assume permissions from a comment. A resumed session receives new instructions, findings and relevant context changes rather than an unnecessary repetition of all initial context; where required, each invocation gets a fresh unique assignment ID independent of retained session identity.

Where the project adopts self-managed agents, the sequentially active assigned role owns its permitted operational status and phase updates. The orchestrator routes the addressed handoff and manages sessions; it does not manage those tracker fields. PLAN owns specification readiness and the Planned label. On-demand analysis does not confer ownership over a source issue's delivery lifecycle.

A role session is scoped to the issue and attempt. Retain sessions idle after a handoff while further work may be needed. Resume the intended existing session when available. Preserve independence between roles. An idle session has no authority to continue acting. Apply assignment-bound single-outcome and transition acceptance when required by the project, even in a reused session. No unapproved automatic recovery or concurrent execution. On unexpected session loss, follow the project policy for stopping and reporting. On owner authorization revocation, stop affected sessions and prevent further role triggering. Continuation or recovery requires authorization as defined by the project. Preserve available evidence; never blindly repeat an operation with uncertain effects. The orchestration mechanism reports session health/failure through the designated control channel without judging agent work or taking over self-managed tracker fields. When all applicable gates pass and the issue is promoted for owner approval, close or retain sessions according to the project profile; closure is permitted before the decision. A subsequent integration invocation may use a new DEV session with bounded authorization and prior evidence.

### Prompt assembly

When preparing a prompt, minimize time and token use by cutting repeated background and unnecessary tool calls. Keep the task, acceptance criteria and safeguards clear. Link authoritative sources instead of pasting the conversation.

- **Fresh session.** Make the assignment understandable without prior chat. Supply the initialization references above, the goal, scope and exclusions, acceptance criteria, authorized actions, expected evidence, recipient and stopping point. Respect independent review boundaries when selecting sources.
- **Verified resume.** Confirm the same issue, attempt, role and retained session. Lead with what changed since the last handoff, the exact next action and its authorization limits. Identify the relevant revision or finding, required checks, expected evidence and where to stop. Reuse verified, unchanged context. Avoid asking the recipient to repeat completed work solely to reconstruct the history.
- **Uncertain context.** If retained facts are missing or stale, refresh the affected references before acting. Stop and report unresolved gaps, session loss or conflicting authority. After session loss, provide a fresh briefing only when recovery is authorized.

Supply required runtime fields, including a fresh assignment ID for each activation, separately from the task text. Verify current permissions and live state, including head and base where applicable. Preserve mandatory reads, checks, correction limits and authenticated handoffs. A prompt grants no authority to launch a role or expand scope.

Every Orchestrator issue delegation, including a resume, must explicitly carry this instruction or its equivalent.

> Retrieve, verify and follow the latest founder-approved [MVP labeling procedure (Q20)](../docs/Orchestrator%20MVP%20Design.md#q20--linear-lifecycle-and-labels) and [PLAN §9](../roles/PLAN.md#9-communication-and-decision-records) on `main`, plus all later approved amendments. Include the same instruction in every further delegation. When responsible for labels, use the general `In progress` label if the active phase is uncertain. Never invent labels.

#### Preparing the next role’s prompt

For development, [PLAN writes the initial QA1 prompt](../roles/PLAN.md#initial-qa1-comment) before an attempt exists. Only a founder-authorized start can dispatch it. Bind the exact comment and its content to the approved issue and workflow version at start. Hold on a missing, changed or ambiguous reference. Posting the comment cannot trigger execution or consume a correction.

During delivery, the outgoing role writes the next prompt in its addressed Linear handoff. The daemon monitors Linear and validates the registered handoff under §4 before dispatch. Idle sessions do not poll Linear. The recipient retrieves the prompt directly. Use a fixed instruction with the exact comment link for both automated dispatch and manual relay. The daemon never generates task text.

> Retrieve, verify and follow current founder-approved MVP Q20 on `main`, all approved amendments and PLAN §9. Require the same in further delegations. Read `{comment_url}` and execute only the authorized assignment.

- **Outgoing role.** Name the recipient, fresh or retained session, task, exact candidate and base where relevant, evidence to return and stop condition. Link each applicable approval, amendment or waiver directly in the private handoff. State the affected criterion, the limits of each exception and what still must pass. Carry these references into the prompt, including on reassessment.
- **Incoming role.** On every activation, verify the current specification and decision comments against the handoff before judging results. Check whether later decisions replace all or part of an earlier one. Apply verified waivers even if the handoff omitted them. Keep every unaffected check mandatory. Stop and report unresolved conflicts.
- **Linear ownership.** Include the instruction above and name the recipient’s starting phase and the required state for each applicable outcome. On takeover, the active lifecycle owner immediately sets and reads back the permitted status and phase. Repeat on activity changes and before the final addressed comment. Report the verified state in the handoff. If a write or readback fails, report it and do not advance. Preserve milestone, stage and Planned as applicable. Report-only roles never take over delivery labels.

## 3. Responsibilities and permission boundaries

Permissions are explicitly assigned, issue-scoped and revocable under owner authority. The table defines permitted role behavior, not a claim that a runtime security boundary is implemented.

| Actor | Planning/specification | Application code | Tests | Review and evidence | Integration |
|---|---|---|---|---|---|
| Owner | Approves material scope/governance decisions | As owner, outside agent contract | As owner | Accepts or rejects delivery | Authorizes merge/deploy |
| PLAN | Refine within scope; maintain planning records | No | Specify expectations, not implementation | Assess readiness | No |
| DEV | Raise ambiguity; do not change approved scope or acceptance to bypass gates | Write within assignment | Write own implementation tests; read/run but never modify QA-owned tests | Supply evidence | Merge and clean up only with explicit authorization |
| REV | Read | Read only | Read/run only | Technical review and addressed findings | No |
| QA | Challenge readiness, propose corrections | Read only; prepare issue branch where assigned | Own corrections to assigned QA tests if authorized; run tests and reverify | Independent functional verification and branch/test handoff | No |
| SUP | Advisory exception analysis | No by default | No by default | Inspect evidence within permission | No independent authorization |
| LOG | Read | Read only if permitted and necessary | Read evidence | Persist factual reports; publish under the approved project reporting policy | No |
| RETRO | Read | Read only if permitted and necessary | Read evidence | Persist reports, publish under approved project policy and recommend changes | No |
| Orchestrator | Route predefined work and context | No direct code changes or repository operations | No direct test operations | Consume authorized outcome evidence | Trigger authorized agent; no direct integration |

Do not change approved acceptance criteria to make a failing result pass. DEV must not modify QA-owned tests. QA owns modifications to its independent tests, records the reason and revision for corrections and itself performs applicable re-verification/required CI before handing back control where specified. Never weaken the test oracle to conceal a failure. The project determines whether role boundaries are behavioral context instructions or additional technical restrictions. Do not claim prompt-based permissions create isolation or guarantee compliance. Distinguish role instructions from authenticated control-plane authorization. No role grants itself permissions.

## 4. Handoffs and transitions

PLAN defines ordered and conditional transitions for each issue. Agents know their incoming assignment, expected output and allowed recipients. Handoff comments carry explicit sender/recipient and outcome, with supporting evidence. The following is an illustrative human-readable format, not a finalized wire schema:

```text
[REV → DEV] CHANGES_REQUESTED
Issue: <issue identifier>
Attempt: <attempt identifier>
Revision: <reviewed revision>
Findings: <blocking/advisory findings and evidence links>
Requested action: <bounded correction>
```

The orchestrator checks the author/session identity, assigned role, issue/attempt, expected current step, permitted recipient, outcome and relevant revision before accepting a transition. This is a routing and authorization check, not an assessment of the substance or quality of another agent's work. A free-text comment, label or apparent sender name alone cannot authorize an action. Invalid, stale or duplicate handoffs must not start another agent or reset counters. Persist correlation and accepted transition state. Where the project requires assignment-bound handoffs, accept at most one valid outcome/transition per unique current assignment even if multiple comment IDs/hashes or stale prior turn results arrive. Exact schema, authentication and idempotency mechanisms are project execution-design decisions.

Delivery agents post evidence and addressed outcomes, not arbitrary instructions to other roles. Under self-managed delivery, the active role completes and verifies permitted issue status/phase updates before posting its final handoff, then stops lifecycle writes while idle. The next assigned role takes ownership when activated. Exact transition and failed-write handling belong to the project execution design. Where authenticated comment registration is required, the active role posts the final structured comment and registers its ID and content digest with the control plane using its session credential. Route only matching, authorized, nonduplicate handoffs. Detailed technical findings belong in the designated review artifact; link them from the issue handoff. No claim of independent verification without evidence.

REV and QA use four outcomes. These describe handoffs, not new tracker labels:

| Outcome | Meaning |
|---|---|
| PASS | All applicable criteria for this review or verification are satisfied; no remaining findings. |
| PASS_WITH_NOTES | All applicable criteria are satisfied; only advisory findings remain. |
| CHANGES_REQUESTED | Blocking findings remain and a correction cycle is available. |
| BLOCKED | Required verification cannot be completed, or blocking findings remain after the applicable correction limit is exhausted. |

Both passing outcomes may advance to the next permitted gate with evidence. A blocked outcome must not trigger another automatic correction at exhaustion. Exact protocol encoding and outcome-to-state mapping are project execution-design decisions.

### Illustrative role flow

This example illustrates a software implementation workflow. Required roles, gates and correction routes are specified by PLAN and the applicable project profile; it is not an executable schema or a mandatory sequence for every issue.

```mermaid
flowchart TD
 A[Authorized Planned issue] --> S[Select required role flow]
 S -->|Development workflow with readiness stage| Q[QA: readiness, assigned branch preparation and tests]
 S -->|Other authorized workflow| N[Invoke needed roles]
 Q -->|Blocking; allowance remains| P[PLAN: refine specification]
 P -->|PLAN to QA: in-scope refinement within thresholds| Q
 P -->|PLAN: approval required| F2[Pause for owner decision]
 Q -->|Blocking; allowance exhausted| B[Blocked: owner decision]
 Q -->|QA to DEV: ready / advisory| D[DEV: implement]
 Q -->|No implementation needed| N
 D -->|If permitted: QA test defect| TQ[QA corrects its test, runs required checks]
 TQ -->|Evidence and corrected revision| D
 TQ -->|Blocking finding unresolved| B
 D -->|DEV to REV: review required| R[REV: technical review]
 D -->|No REV required| V[QA: verification if required]
 R -->|REV to DEV: correction allowed| RD[Resume DEV]
 RD -->|DEV to REV: corrected| R
 R -->|Blocking; limit reached| B
 R -->|PASS / PASS_WITH_NOTES| V
 V -->|QA to DEV: correction allowed| QD[Resume DEV for QA correction]
 QD -->|Return according to project re-review policy| V
 V -->|Blocking; limit reached| B
 V -->|PASS / PASS_WITH_NOTES| G[Applicable gates and CI]
 N -->|Acceptance criteria met| G
 N -->|Blocking finding| B
 G -->|Merge required and gates passed| F[Owner approval gate]
 G -->|No merge: required acceptance and approvals verified| E[Done]
 G -->|Unresolved blocking finding| B
 F -->|Explicit candidate approval| I[DEV: authorized integration and cleanup]
 F -->|Reject with feedback and new authorization| A
 F -->|Hold or reject| B
 I -->|Verified integration and cleanup| E
 I -->|Blocked or uncertain effects| B
```

The example shows the direct QA correction return; projects requiring re-review insert their approved REV gate before verification. Optional SUP advises on approved exceptions. The workflow engine mediates every transition, not the agents directly invoking one another.

## 5. Corrections, blockers and approval

Use the project's common correction-cycle limit with a separate counter for each applicable requesting-role → correcting-role cycle per authorized attempt. One cycle consists of one requested correction and one follow-up assessment. Revisiting a step, resuming a session or running another verification must not reset its counter. A reviewer may always report remaining findings, but cannot request further automatic correction once its cycle is exhausted. Advisory findings do not block unless applicable criteria require it. If blocking findings remain, halt automatic corrections, record evidence, apply the approved blocked state and escalate to the owner. Scope or authorization problems may require immediate escalation before a correction cycle is consumed.

During authorized specification correction, PLAN assesses the revised specification, workflow, prerequisites and permission requirements and re-estimates time and XYZ against the originally authorized baseline. Apply the approval and maximum-weight decomposition rules in PLAN.md and the project profile. Route PLAN's approved-scope refinement back to the requesting role; route approval-required outcomes to the owner and pause further delivery; use the approved awaiting-approval phase rather than blocked when merely awaiting a reserved decision. A deterministic orchestrator must not judge the substantive result itself. The correction limit still applies.

Verification evidence applies to the actual candidate revision and specification inspected. Changes may invalidate affected evidence; apply the project's explicit re-review policy and reverify required gates before requesting owner approval. If the workflow permits no repeated REV after QA-driven corrections, preserve the actual reviewed and final candidate revisions separately and disclose the residual risk. Never imply that unreviewed changes were independently reviewed. A pass cannot be inferred from an exhausted retry counter. Reassessment without a new correction request does not consume another correction cycle.

When required gates pass and the work is promoted for owner approval, apply the project's session closure policy. For integration, obtain explicit owner authorization bound to the exact candidate and target, including tested base revision where required by the project. Trigger the authorized DEV integration session to merge and clean up. Recheck that the approved candidate and target are still valid; where required, obtain a fresh online authorization check immediately before initiating merge, pause on head/base movement and revalidate affected evidence before renewed approval. Stop rather than integrate a different revision; verify uncertain in-flight effects and never blindly retry. Verify merge and required cleanup evidence before completion. If the owner rejects with feedback, only start a new authorized attempt with the feedback and relevant prior evidence; fresh counters belong to that new attempt. If rejected, retain the control-plane hold/blocked state; follow the project's explicitly designated tracker reconciliation writer after closure without automatically restarting agents. A failed cleanup must not cause another merge.

## 6. Status, records and completion

Follow the latest owner-approved tracker lifecycle, milestone and provenance labels, and decision-record routing. Never invent labels. Maintain at most one active phase where the project uses that scheme. Distinguish specification readiness from execution authorization, integration and cleanup. Use the applicable correction-pending phase when changes are requested; do not retain an approval-phase label through correction work. Record every new approved design decision separately on its owning issue; general decisions belong to the designated general register. Issue descriptions remain specifications. Evidence-backed operational communication belongs in comments, not description history. Report material blockers, current state, role and next action.

The work is complete only when project-specific acceptance criteria and applicable integration/cleanup obligations and owner approvals are verified. Reporting is not authorization. Where the project requires post-delivery reporting, run it in separate sessions after verified completion; reporting failure must not change completed delivery status or labels. Follow project policy for report publication and invocation, separately tracking completion registration, persistence, comment publication and exact report-version dependencies where required. LOG and RETRO outputs cannot autonomously change specifications, implementation or governance.

## 7. Project specialization

Retrieve the current project profile before execution. For Orchestrator, the living design defines mandatory QA-first development (QA selected by PLAN for other issues as needed), QA branch preparation, on-demand role invocation, self-managed agent lifecycle updates, estimate-based approval and decomposition, the common correction limit, fail-stop on unexpected session loss or authorization revocation with explicitly authorized recovery, no automatic repeat REV after QA corrections, session closure on promotion for founder approval, authorized DEV integration, context-based role restrictions, one checkout and other MVP boundaries. It also distinguishes open technical details from approved requirements. For Orchestrator's approved Git/PR conventions, explicit target branch, authenticated handoffs, CI, revision gates and cleanup, read [Delivery Lifecycle Design](../docs/Delivery%20Lifecycle%20Design.md). For Orchestrator's approved factual LOG, historical-context RETRO, automatic post-cleanup sequence, interactive reporting and telemetry/health, read [Observability Design](../docs/Observability%20Design.md). Do not duplicate project-specific settings in this reusable contract. Exact runtime schemas and implementation verification remain downstream work.

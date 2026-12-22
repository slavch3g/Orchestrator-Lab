# DT — Delivery governance

**Status:** Approved by the project owner on 15 December 2026 (LLM-122). This contract grants no execution authorization.

**Amendments · 16 December 2026.** The owner approved the M1 Board improvements and subsequent decisions on [candidate CI and one ready PR](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-24971ee4-8e88-43b4-b8a6-939551d96cfa), [independent QA assignments](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-751bf9bd-7775-4f5d-9397-954add05fb1f) and [directional correction allowances](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-746d70d6-36de-4e8d-bb16-b5dbbc04a49b). The founder approved [private handling of delivery metadata](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-66a59d19-9c43-416e-b29b-231ef37b2a7b) and [pre-PR CI with verified revisions](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-10c3590f-c73b-4662-a241-9a725624eebc) on 16 December 2026. Changes to delivery procedure grant no execution, publication or spending authority.

**Basis:** Approved delivery-design decisions and subsequent amendments, 15 December 2026. This is a reusable contract; the applicable project profile supplies mandatory stages, authorization policy, tooling, limits and enforcement mechanism. It grants no execution permissions. The current Orchestrator project profile is [Orchestrator MVP Design](../docs/Orchestrator%20MVP%20Design.md); it is maintained separately rather than duplicated here.

## 1. Purpose and authority

Deliver a planned, authorized issue against its acceptance criteria using explicitly selected roles and a predefined workflow. [PLAN](../roles/PLAN.md) specifies the issue, required roles, routing, execution prerequisites, permission requirements, models/reasoning and estimates. The owner authorizes execution and retains reserved scope, merge and deployment decisions. Do not request redundant approval for routine work already authorized. Planned is specification readiness, not authorization or proof that dependencies are complete.

The project profile defines mandatory roles, stages and verification gates. The deterministic workflow engine routes authorized assignments. SUP handles authorized escalations or independently reviews transitions in active supervision. For development, QA1 challenges readiness, prepares the issue branch from the approved target before tracked test writes and hands off the baseline, test revision, suite and findings to DEV. DEV implements. REV reviews the actual candidate. QA2 independently determines expected behavior and verifies the final result. Other work uses the roles and gates selected by PLAN. LOG and RETRO remain outside delivery gates. PLAN may refine a specification within a bounded correction assignment without becoming an implementation agent.

## 2. Initialization contract

Before starting, the authorized execution mechanism checks issue identity, recorded Planned readiness, dependencies, authorization, versioned machine-readable workflow where required by project, execution prerequisites, role assignments, execution configuration and applicable project constraints. PLAN assesses specification quality and subsequent amendments. The orchestrator routes authenticated outcomes and context; it does not substantively judge agent work. No work outside the authorized issue. On-site configuration and checks belong to the execution mechanism, with required operations delegated to authorized agents where direct access is prohibited.

### Assignment checklist

For Orchestrator, follow [MVP Q20](../docs/Orchestrator%20MVP%20Design.md#q20--linear-lifecycle-and-labels) and all founder-approved amendments. This checklist applies to new and retained assignments, including corrections and reporting.

1. **Take ownership first.** Verify authority, current issue, assignment, role, procedure and exclusive ownership. Immediately set and read back `Active role`, `Agent phase` and status before detailed reads, checkout work or CI. Preserve unrelated labels. Verify phase changes as they happen. Advisory SUP and source-issue reporting never take over delivery labels.
2. **Read the assigned files.** For a routed assignment, use the exact authorized comment and file versions. Compare issue, scope, revision, sender, intended recipient, workflow and applicable decisions. Never choose by filename or timestamp. Retrieve the applicable files before substantive work. For a fresh QA2, open only the safe assignment, specification, decisions and clean prompt until expectations are recorded. Then retrieve the detailed handoff and evidence before verification.
3. **Assess this assignment.** Use one §4 verdict on the first line of both the final response and Linear outcome, with the addressed prefix where applicable. Give the reason, evidence, outstanding findings and next action. Preserve separate workflow events, correction counts, approval gates and overall issue state.
4. **Attach and check.** For an issue assignment use the [file templates](Assignment%20templates.md). Attach a complete, sanitized `HANDOFF.md` to the corresponding Linear issue for every completed assignment, including blocked outcomes. Attach `PROMPT.md` only when responsible for the next prompt. Upload each version separately, retain prior versions and verify the issue association, intended access and retrieved content against the originals. Keep credentials, raw session data and private paths out. Read-only reviewers may publish these issue artifacts without editing the checkout.
5. **Release and report.** Only the current lifecycle owner clears its Active role, sets the applicable Q20 wait or completion state and verifies both while still authorized. If ownership has changed, stop and reconcile. Source-issue reporting leaves these fields untouched. Post one addressed outcome with links to the exact attachments, verify the saved comment and complete required authenticated registration. Stop lifecycle writes. The next role requires sender settlement and a separate authorized activation.
6. **Reconcile failures.** Missing, changed, inaccessible or conflicting inputs stop the affected transition. Read back uncertain uploads, updates and comments before any retry. Retry a transient failure only after confirming no effect and continued ownership, subject to the applicable retry policy. Escalate unresolved errors with the observed state. If publication itself fails, report `BLOCKED` through the authorized private channel and preserve the evidence. Never claim a successful transfer or blindly post a second outcome.

Each first role invocation receives its role contract, common/project governance, issue specification and relevant comments, workflow diagram and permitted recipients, repository and approved target branch (where applicable), planned model/reasoning, permissions, and relevant evidence. On first QA2 activation, supply the approved specification and amendments before exposing the suite or QA1’s expected answers. Use versioned references and retrieve only through authorized mechanisms; verify source availability. Do not substitute unsupported models or assume permissions from a comment. A resumed session receives new instructions, findings and relevant context changes rather than an unnecessary repetition of all initial context; each activation receives a fresh assignment ID independent of the retained session identity.

Where the project adopts self-managed agents, the sequentially active assigned role owns its permitted operational status and phase updates. The orchestrator routes the addressed handoff and manages sessions; it does not manage those tracker fields. PLAN owns specification readiness and the Planned label. On-demand analysis does not confer ownership over a source issue's delivery lifecycle.

A role session is scoped to the issue and attempt. Activate only one role at a time. QA1 and QA2 use the same [QA contract](../roles/QA.md) with separate authority and context. Retain the authoring session as QA1. Start QA2 fresh only after REV passes and retain that QA2 session for each reassessment. Keep trial actors separate from both delivery sessions. Retain sessions idle after a handoff while further work may be needed. Resume the intended existing session when available. Preserve independence between roles. An idle session has no authority to continue acting. Apply assignment-bound single-outcome and transition acceptance when required by the project, even in a reused session. No unapproved automatic recovery or concurrent execution. On unexpected session loss, follow the project policy for stopping and reporting. On owner authorization revocation, stop affected sessions and prevent further role triggering. Continuation or recovery requires authorization as defined by the project. Preserve available evidence; never blindly repeat an operation with uncertain effects. The orchestration mechanism reports session health/failure through the designated control channel without judging agent work or taking over self-managed tracker fields. When all applicable gates pass and the issue is promoted for owner approval, close or retain sessions according to the project profile; closure is permitted before the decision. A subsequent integration invocation may use a new DEV session with bounded authorization and prior evidence.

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

The founder-approved [supervision mode](https://linear.app/ai-reference-library/issue/LLM-162) determines who supplies the files for a delivery transition.

- **Escalation-only.** For a normal transition the outgoing role attaches both files. Involve SUP only when the correction allowance is exhausted and another correction is needed. Retain the original prompt when an extension is approved. Preserve mandatory stops and founder decisions.
- **Active supervision.** DEV, REV and QA attach the handoff alone. After settlement, assigned SUP reviews it independently and attaches its own assessment in `HANDOFF.md` and the next scoped `PROMPT.md` when a transition is permitted. Link the original handoff intact alongside SUP’s files. No direct bypass.
- **Terminal or waiting result.** Omit a next prompt when none is assigned. A file never creates an assignment. The applicable route and authority still govern manual S0 coordination.

The designated author follows the instructions below. Keep one authoritative prompt file. The daemon transports the exact reference without writing prompts, inspecting project files or editing Linear. Use this relay for automated or manual delivery. For a fresh QA2, first supply a safe reference to the specification, approved decisions and clean prompt only. Defer the full outcome and evidence links until independent expectations are recorded.

> Retrieve, verify and follow the latest founder-approved MVP Q20 on `main`, all later amendments and PLAN §9. Require the same in further delegations. Verify the assignment and ownership, then immediately set and read back the permitted role and phase. Follow the DT assignment checklist and retrieve the exact files from `{authorized_reference}`. Fresh QA2 must record independent expectations before opening the detailed outcome, tests or result evidence. Execute only the authorized assignment.

- **Prompt author.** Name the recipient, fresh or retained session, task, exact candidate and base where relevant, evidence to return and stop condition. Link each applicable approval, amendment or waiver directly in the private handoff. State the affected criterion, the limits of each exception and what still must pass. Carry these references into the prompt, including on reassessment.
- **Incoming role.** After pickup and the applicable QA2 staging step, verify the current specification and decision comments against the handoff before judging results. Check whether later decisions replace all or part of an earlier one. Apply verified waivers even if the handoff omitted them. Keep every unaffected check mandatory. Stop and report unresolved conflicts.
- **Linear ownership.** Include the instruction above and name the recipient’s starting phase and the required state for each applicable outcome. On takeover, the active lifecycle owner immediately sets and reads back the permitted status and phase. Repeat on activity changes and before the final addressed comment. Report the verified state in the addressed comment. If a write or readback fails, report it and do not advance. Preserve milestone, stage and Planned as applicable. Report-only roles never take over delivery labels.

## 3. Responsibilities and permission boundaries

Permissions are explicitly assigned, issue-scoped and revocable under owner authority. The table defines permitted role behavior, not a claim that a runtime security boundary is implemented.

| Actor | Planning/specification | Application code | Tests | Review and evidence | Integration |
|---|---|---|---|---|---|
| Owner | Approves material scope/governance decisions | As owner, outside agent contract | As owner | Accepts or rejects delivery | Authorizes merge/deploy |
| PLAN | Refine within scope; maintain planning records | No | Specify expectations, not implementation | Assess readiness | No |
| DEV | Raise ambiguity | Own application changes | Own implementation tests, read and run independent tests | Candidate CI and PR when active | Only when separately authorized |
| REV | Read | Read only | Read/run only | Technical review and addressed findings | No |
| QA1 | Challenge readiness | Read only, prepare branch where assigned | Own independent tests and checklist | Branch and test handoff, candidate CI and PR when active | No |
| QA2 | Derive expectations before reading tests | Read only | Read and run, no checkout edits | Independent acceptance, applicable live validations, required final CI and approval request | No |
| SUP | Assigned review or escalation | No by default | No by default | Inspect evidence within permission | No independent authorization |
| LOG | Read | Read only if permitted and necessary | Read evidence | Persist factual reports; publish under the approved project reporting policy | No |
| RETRO | Read | Read only if permitted and necessary | Read evidence | Persist reports, publish under approved project policy and recommend changes | No |
| Orchestrator | Route predefined work and context | No direct code changes or repository operations | No direct test operations | Consume authorized outcome evidence | Trigger authorized agent; no direct integration |

Do not change approved acceptance criteria to make a failing result pass. Each author changes only files within its assigned scope and records the reason and revision for corrections. QA2 may report defects but must never edit the checkout. Never weaken the test oracle to conceal a failure. The project determines whether role boundaries are behavioral context instructions or additional technical restrictions. Do not claim prompt-based permissions create isolation or guarantee compliance. Distinguish role instructions from authenticated control-plane authorization. No role grants itself permissions.

## 4. Handoffs and transitions

PLAN defines ordered and conditional transitions for each issue. Agents know their incoming assignment, expected output and allowed recipients. Handoff comments carry explicit sender/recipient and outcome, with supporting evidence. The following is an illustrative human-readable format, not a finalized wire schema:

```text
[REV → DEV] CHANGES_REQUESTED
Issue: <issue identifier>
Files: <exact HANDOFF.md link> · <exact PROMPT.md link when assigned>
Revision: <reviewed revision>
Findings: <blocking/advisory findings and evidence links>
Requested action: <bounded correction>
Governance: Retrieve, verify and follow the latest founder-approved MVP Q20, approved amendments and PLAN §9. Require the same in every further delegation.
```

The orchestrator checks the author/session identity, assigned role, issue/attempt, expected current step, permitted recipient, outcome and relevant revision before accepting a transition. This is a routing and authorization check, not an assessment of the substance or quality of another agent's work. A free-text comment, label or apparent sender name alone cannot authorize an action. Invalid, stale or duplicate handoffs must not start another agent or reset counters. Persist correlation and accepted transition state. Where the project requires assignment-bound handoffs, accept at most one valid outcome/transition per unique current assignment even if multiple comment IDs/hashes or stale prior turn results arrive. Exact schema, authentication and idempotency mechanisms are project execution-design decisions.

Delivery agents post evidence and addressed outcomes, not arbitrary instructions to other roles. Under self-managed delivery, the active role completes and verifies permitted issue status/phase updates before posting its final handoff, then stops lifecycle writes while idle. The next assigned role takes ownership when activated. Exact transition and failed-write handling belong to the project execution design. Where authenticated comment registration is required, the active role posts the final structured comment and registers its ID and content digest with the control plane using its session credential. Route only matching, authorized, nonduplicate handoffs. Detailed technical findings belong in the designated review artifact; link them from the issue handoff. No claim of independent verification without evidence.

Every assigned role uses these four outcomes for its own scope, including PLAN, DEV, QA1, REV, QA2, SUP, LOG and RETRO. Keep assessments separate from tracker labels and protocol events. A DEV pass leaves technical review and acceptance pending. A reporting verdict concerns the report alone.

| Outcome | Meaning |
|---|---|
| PASS | All applicable assignment objectives are met with no remaining findings. |
| PASS_WITH_NOTES | All applicable criteria are satisfied; only advisory findings remain. |
| CHANGES_REQUESTED | Blocking findings remain and a correction cycle is available. |
| BLOCKED | Required work cannot be completed or advanced, or blocking findings remain after the applicable correction limit is exhausted. |

Both passing outcomes may advance to the next permitted gate with evidence. A blocked outcome must not trigger another automatic correction at exhaustion. Exact protocol encoding and outcome-to-state mapping are project execution-design decisions.

### Publication privacy

Keep real attempt, assignment, session, thread, turn and command identifiers, private paths, raw prompts, personal details and credentials out of tracked content, Git history, CI output, artifacts and PRs. Use synthetic values in documentation, tests, fixtures and examples. Issue numbers, approved public Git identities, revision SHAs, branch names and sanitized technical results may appear where needed. Keep required correlation fields in authorized private handoffs and sanitized evidence stores. Never record credentials.

Before every push, including one that starts CI, the active owner reviews all outgoing commits locally. Inspect each snapshot and diff, filenames, commit messages, author and committer names and emails. A deletion at the tip leaves earlier commits exposed. Use the project’s local checker alongside this review. Inspect proposed PR text, attachments and CI output paths before publication. Record the reviewed range and result privately. Recheck after changes.

Stop on any exposure, unknown publication scope or incomplete inspection. Report only the category and safe location privately. Obtain separate authority before rewriting history. A clean scan, a CI result or a local correction grants no publication authority.

### Development candidate and review

The authorized active candidate owner, DEV or QA1, runs required pre-PR CI on the exact candidate against the tested target base. On green, that owner opens one ready-for-review PR if none exists or updates that same PR. No drafts. Verify required PR checks on the exact candidate before handing off to REV. Record evidence with the candidate SHA, target and tested base SHA. Every pre-review change must pass the candidate gate again.

When CI fails, the active owner investigates, fixes defects in its own domain and reruns the checks. Request a correction from the other owner only for a defect in that domain. A green pre-REV QA1 test-only fix proceeds directly to REV after the applicable checks. DEV need not return to publish or reassess that fix.

The development example below shows authorized routes with allowance remaining. The engine mediates each transition. Other issue types use their approved flow.

```mermaid
flowchart TD
 A["Authorized development"] --> Q["QA1 readiness and tests"]
 Q -->|Specification defect| P["PLAN refinement"]
 P -->|Revalidated| Q
 Q -->|Ready| D["DEV implementation"]
 D -->|Test defect| T["QA1 test repair"]
 T -->|Code defect| D
 D --> C["Active owner runs candidate CI"]
 C -->|Own defect| O["Owner corrects and reruns CI"]
 O --> C
 C -->|DEV finds test defect| T
 C -->|QA1 finds code defect| D
 T --> C
 C -->|Green| J["Open or update one ready PR"]
 J -->|Required checks pass| R["REV review"]
 R -->|Correction| D
 R -->|Pass| V["Fresh QA2 verification"]
 V -->|Code defect| DC["DEV fixes and checks same PR"]
 V -->|Test defect| TC["QA1 fixes and checks same PR"]
 DC -->|Current CI| W["Retained QA2 reassessment"]
 TC -->|Current CI| W
 V -->|All gates pass| G["Owner approval gate"]
 W -->|Other route available| X["Next owner fixes and checks same PR"]
 X -->|Current CI| W
 W -->|All gates pass| G
 G -->|Exact approval| I["Authorized integration and cleanup"]
 I -->|Verified| E["Done"]
```

At reassessment, QA2 may use an unspent direction for a distinct blocking finding. A required owner decision pauses the flow. Unresolved blockers at exhaustion stop it. Integration remains subject to project-specific authority.

## 5. Corrections, blockers and approval

For the development flow, allow one correction per direction per authorized attempt. Count only a **new accepted cross-role correction request**. Initial handoffs, own-domain CI repairs, reruns, returns, reassessments and resumptions do not spend a cycle. Preserve counts across session resumptions and workflow changes. Only a new authorized attempt starts fresh counters.

| Direction | Responsibility and return |
|---|---|
| QA1 → PLAN | Refine the specification and return to retained QA1 for readiness reassessment. |
| DEV → QA1 | Correct the independent suite or checklist. For a test-only fix before review, send the checked candidate directly to REV. |
| QA1 → DEV | Correct application code or implementation tests when QA1 identifies a defect while owning the candidate. |
| REV → DEV | Correct technical findings and return the checked revision to REV. |
| QA2 → DEV | Correct the application or implementation tests and return the checked candidate to retained QA2. |
| QA2 → QA1 | Correct the independent tests or checklist and return the checked candidate to retained QA2. |

Address one owner at a time. Preserve the active review stage when ownership changes. Final corrections always return to retained QA2 with current CI evidence on the same PR, without routine repeat REV. If the applicable direction is exhausted and a blocking finding remains, halt, record evidence, apply the blocked state and escalate. Never switch routes to bypass a limit. Escalate scope or authorization problems when the owner must decide.

During authorized specification correction, PLAN assesses the revised specification, workflow, prerequisites and permission requirements and re-estimates time and XYZ against the originally authorized baseline. Apply the approval and maximum-weight decomposition rules in PLAN.md and the project profile. Route PLAN's approved-scope refinement back to the requesting role; route approval-required outcomes to the owner and pause further delivery; use the approved awaiting-approval phase rather than blocked when merely awaiting a reserved decision. A deterministic orchestrator must not judge the substantive result itself. The correction limit still applies.

Verification evidence applies to the actual candidate revision and specification inspected. Changes may invalidate affected evidence; apply the project's explicit re-review policy and reverify required gates before requesting owner approval. QA2 records independent expectations from the approved specification and amendments before inspecting the tests for coverage gaps. QA2 runs acceptance checks, applicable authorized live validations and required final CI on the actual candidate. Preserve the actual REV-reviewed SHA and final candidate SHA separately and disclose any review gap. Never imply that unreviewed changes were independently reviewed. A pass cannot be inferred from an exhausted retry counter. Reassessment without a new correction request does not consume another correction cycle.

When required gates pass and the work is promoted for owner approval, apply the project's session closure policy. For integration, obtain explicit owner authorization bound to the exact candidate and target, including tested base revision where required by the project. Use only the authorized integration actor and cleanup procedure for the target. Where the founder reserves the merge, DEV may perform separately authorized cleanup only. Recheck that the approved candidate and target are still valid; where required, obtain a fresh online authorization check immediately before initiating merge, pause on head/base movement and revalidate affected evidence before renewed approval. Stop rather than integrate a different revision; verify uncertain in-flight effects and never blindly retry. Verify merge and required cleanup evidence before completion. If the owner rejects with feedback, only start a new authorized attempt with the feedback and relevant prior evidence; fresh counters belong to that new attempt. If rejected, retain the control-plane hold/blocked state; follow the project's explicitly designated tracker reconciliation writer after closure without automatically restarting agents. A failed cleanup must not cause another merge.

## 6. Status, records and completion

Retrieve and verify the latest owner-approved lifecycle and amendments before tracker work. Every issue-related delegation must explicitly require compliance with that procedure and [PLAN §9](../roles/PLAN.md) decision recording. Never invent labels. Follow the [assignment checklist](#assignment-checklist) for pickup, attachments and release. Preserve correction, blocker, CI, final approval and completion gates. An idle role makes no lifecycle writes. Keep valid milestone, stage, readiness and provenance labels.

Record each new approved design decision separately on its owning issue and verify it. General decisions belong in the designated register. Keep specifications in descriptions and operational evidence in comments. Report material blockers, current state, role and next action.

The work is complete only when project-specific acceptance criteria and applicable integration/cleanup obligations and owner approvals are verified. Reporting is not authorization. Where the project requires post-delivery reporting, run it in separate sessions after verified completion; reporting failure must not change completed delivery status or labels. Follow project policy for report publication and invocation, separately tracking completion registration, persistence, comment publication and exact report-version dependencies where required. LOG and RETRO outputs cannot autonomously change specifications, implementation or governance.

## 7. Project specialization

Retrieve the current project profile before execution. For Orchestrator, use the QA1-first development flow and separate QA2 verification. S0 probe actors remain distinct, including the same-thread QA probe in LLM-143. The living design defines on-demand invocation, self-managed lifecycle updates, estimation, explicit recovery after session loss or revocation, session closure at founder approval, integration authority, one checkout and other MVP boundaries. It also distinguishes open technical details from approved requirements. For Orchestrator's approved Git/PR conventions, explicit target branch, authenticated handoffs, CI, revision gates and cleanup, read [Delivery Lifecycle Design](../docs/Delivery%20Lifecycle%20Design.md). For Orchestrator's approved factual LOG, historical-context RETRO, automatic post-cleanup sequence, interactive reporting and telemetry/health, read [Observability Design](../docs/Observability%20Design.md). The project profile governs any further specialization. Exact runtime schemas and implementation verification remain downstream work.

Apply MVP Q20 and the [handoff amendment](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-e1a2b15b-c202-4bdd-a2d8-483983ac740d). Use one Agent phase at most and general `In progress` when uncertain. Use In Progress + Idle for authorized work awaiting an agent, or In Progress + For approval for a founder decision. Changes requested, Blocked, CI, In Review + Reviewed and verified completion retain their specific rules. Keep [S5 — Post-MVP](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8ca77f35-01ad-4512-b970-485d4c97f882) deferrals under M2 and outside MVP acceptance.

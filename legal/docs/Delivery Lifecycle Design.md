# Delivery lifecycle — MVP design

**Status:** Design approved and accepted by the founder, 16 December 2026 (LLM-125 complete). Planning only; no implementation, merge or deployment authorized.

**Amendment:** 16 December 2026, founder-approved independent M1 Board improvements; see the living project design and owning Linear decision records.

**Delivery amendments, 16 December 2026.** [CI and ready PR ownership](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-24971ee4-8e88-43b4-b8a6-939551d96cfa), [QA1 and QA2](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-751bf9bd-7775-4f5d-9397-954add05fb1f) and [directed correction allowances](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-746d70d6-36de-4e8d-bb16-b5dbbc04a49b). Apply the [handoff amendment](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-e1a2b15b-c202-4bdd-a2d8-483983ac740d) and [M2 stage amendment](https://linear.app/ai-reference-library/issue/LLM-127/d6-define-acceptance-evidence-and-sequence-incremental-mvp#comment-8ca77f35-01ad-4512-b970-485d4c97f882). The founder approved [private handling of delivery metadata](https://linear.app/ai-reference-library/issue/LLM-122/d1-define-dt-roles-authority-permissions-and-escalation#comment-66a59d19-9c43-416e-b29b-231ef37b2a7b) and [pre-PR CI with verified revisions](https://linear.app/ai-reference-library/issue/LLM-125/d4-specify-single-issue-delivery-lifecycle-linear-and-github-gates#comment-10c3590f-c73b-4662-a241-9a725624eebc) on 16 December 2026. These changes grant no execution, publication or spending authority.

**Authority:** [LLM-125](https://linear.app/ai-reference-library/issue/LLM-125), [living MVP design](Orchestrator%20MVP%20Design.md), [DT](../governance/DT.md), [PLAN](../roles/PLAN.md), [Daemon Design](Daemon%20Design.md), [Control Plane Design](Control%20Plane%20Design.md). Approved decisions govern; implementation-specific examples below are proposals unless already approved.

## 1. Issue, branch and evidence

Before Planned, PLAN records the explicit founder-approved target branch in each applicable issue. Any target change requires founder approval. For development, QA1 checks readiness and creates `llm-XXX` from the verified target before tracked test writes. The issue identifier supplies XXX (for example, LLM-125 → llm-125). QA1 commits the independent tests before DEV starts and hands over the branch, target, tested base, test revision, suite and findings. Request bounded PLAN refinement for a blocking specification defect. Report a blocker if safe branch preparation or required verification is impossible.

**Ownership.** Retain QA1 as the sole author of the independent suite and its checklist. QA1 and QA2 share the QA contract with distinct authority and context. DEV owns application code and implementation tests. Each corrects only its own files. REV and QA2 may inspect and run checks without tracked edits. After required REV passes, start QA2 in a fresh session distinct from QA1. If REV is expressly omitted, start QA2 at the corresponding verification gate. QA2 records expected behavior, failure cases and acceptance evidence from the approved specification and amendments before inspecting QA1’s suite. QA2 then checks the suite for coverage gaps and runs acceptance checks, applicable live validations and required final CI on the actual candidate. Retain the same QA2 session for every reassessment with a fresh assignment each time. Keep any S0 probe actor separate from both delivery sessions.

**S0 setup.** DEV incorporates the reviewed [workflow and local checker](https://github.com/slavch3g/Orchestrator-Lab/tree/64f047155202e42dc140800ef634b3986d72c1a2) into the candidate under an authorized assignment. Follow the [operating instructions](https://github.com/slavch3g/Orchestrator-Lab/blob/64f047155202e42dc140800ef634b3986d72c1a2/tools/PUBLICATION.md). The workflow must be present in the issue branch before its push can start CI. For a branch that does not yet include the checker, run a trusted copy from outside the checkout with the issue checkout as the working directory. Keep the approved target unchanged.

**Before any push.** The active DEV or QA1 applies [DT §4](../governance/DT.md#publication-privacy) locally. Verify the approved target and resolve its current base SHA and the candidate SHA. Run `python3 -B tools/check_publication.py --base "$TESTED_BASE" --head "$CANDIDATE"` with those exact SHAs. Also inspect every outgoing snapshot, diff, filename, message and Git author and committer identity. A clean tip cannot clear an earlier disclosure. If the check or manual review is incomplete, a finding remains unresolved or the revisions change, hold publication. Record safe evidence privately and repeat the review on the corrected pair. Rewriting history requires separate authority.

**Candidate and PR checks.** An authorized push on an `llm-*` issue branch triggers reusable pre-PR CI. Verify the event head and approved target base against the expected revisions. Record the event, tested head, tested base, run link and outcome. Require the same pair on PR checks. A branch filter or a default merge checkout alone cannot establish that pair. Hold on any discrepancy.

**Publication.** The active owner, DEV or QA1, runs required pre-PR CI on the exact candidate against the tested target base. After green, that owner opens one ready PR or updates the existing PR. Never create a draft or a replacement PR. Verify required PR checks against the actual revision before REV or the next applicable verification gate. Keep sanitized implementation, test, CI, review and final verification evidence together on that PR. Use private Linear handoffs for operational correlation and authorized PostgreSQL storage for sanitized runtime evidence. During manual bootstrap, retain that evidence privately on the operator machine. Linear holds concise operational outcomes and links. Non-development issues need a branch, PR or DEV only when the approved workflow requires them.

## 2. Logical delivery flow

```mermaid
flowchart TD
 P["Planned with approved target when applicable"] --> A["Founder authorizes attempt"]
 A --> T{"Development?"}
 T -->|Yes| Q["QA1 verifies readiness, creates branch and commits tests"]
 T -->|No| N["PLAN-selected roles"]
 Q -->|Specification correction| PL["PLAN refines and re-estimates"]
 PL -->|Revalidated| Q
 PL -->|Decision required| HOLD["In Progress + For approval"]
 HOLD -->|Approved continuation| Q
 Q -->|Blocked or exhausted| B
 Q -->|Ready| D["DEV implements"]
 D -->|Suspected independent test defect| TQ
 D --> C["Active owner runs candidate CI against tested base"]
 C -->|Own defect| O["Owner corrects own work"]
 O --> C
 C -->|DEV requests test repair| TQ["QA1 corrects independent tests"]
 TQ --> C
 C -->|QA1 requests implementation repair| D
 C -->|Green| PR["Owner opens or updates one ready PR and verifies checks"]
 PR -->|Checks pass, review required| R["REV reviews exact candidate"]
 PR -->|Checks pass, review omitted by plan| V["Fresh QA2 records expectations before inspecting tests"]
 R -->|Blocked| B
 R -->|Pass| V
 R -->|Correction| RC["DEV corrects and updates same PR with green CI"]
 RC -->|PR checks pass| R
 V --> VQ["QA2 runs acceptance checks, applicable live tests and final CI"]
 VQ -->|Implementation correction| VC["DEV corrects and reruns CI"]
 VQ -->|Test correction| VT["QA1 corrects and reruns CI"]
 VC --> VR["Owner updates same PR and verifies checks"]
 VT --> VR
 VR -->|PR checks pass, same QA2 session| VQ
 VQ -->|Blocked| B
 VQ -->|All gates passed| F["QA2 promotes to In Review + Reviewed"]
 F --> CLOSE["Close QA1, DEV, REV and QA2 sessions"]
 CLOSE --> G{"Founder decision"}
 G -->|Approve exact head, target and tested base| I["Fresh DEV checks online authority and integrates"]
 I -->|Head or base moved| RE["Pause and revalidate affected review, QA2 and CI"]
 RE --> F
 G -->|Reject| B["Blocked"]
 B -->|Explicit new attempt authorization| A
 I -->|Verified integration and cleanup| E["Done"]
 E -->|After verified DEV merge and cleanup| LG["Separate LOG report"]
 LG -->|Exact persisted LOG version| RT["Separate RETRO report"]
 I -->|Failure or uncertainty| B
 N -->|Specified gates and approvals passed| E
 N -->|Blocking finding| B
```

All stages stop on a genuine blocker, unavailable required evidence or an unresolved finding with no correction allowance left. The owner who brings the candidate to green proceeds to the applicable review gate. A test-only pre-REV correction by QA1 goes directly to REV without another DEV activation. PR check failures follow the same ownership rules as pre-PR failures.

PLAN supplies the actual issue-specific flow, required roles, allowed transitions and acceptance criteria. The diagram is an example of development with QA1 readiness and independent QA2 verification, REV when required. For non-development, respect any applicable approvals/integration; no automatic completion from merely a role exit. The diagram shows ordinary escalation-only routing. In active supervision each applicable delivery handoff passes through assigned SUP. The S0 probe actors remain separate. LLM-126 adds automatic post-merge/cleanup LOG then RETRO in separate sequential sessions, after Done. Both remain available on demand. Reporting failures do not change delivery state or labels.

## 3. Authenticated handoff

Before issue work, retrieve and verify current MVP Q20 and approved amendments. Every issue-related delegation must explicitly require this procedure and PLAN §9 decision recording. The active agent updates and verifies permitted Linear status and phase before handing off or pausing. Set In Progress + Idle when authorized work awaits an agent, or In Progress + For approval when a founder decision is needed. Specific correction, blocked, CI, final review and completion rules take precedence. On activation the incoming or resumed role immediately sets and verifies its actual phase. DEV uses Investigating for intake and Coding for implementation. Testing applies while writing or running tests.

Follow the [assignment checklist](../governance/DT.md#assignment-checklist). On activation, lifecycle owners verify Active role and Agent phase before detailed work. At release, verify the versioned `HANDOFF.md` and any required `PROMPT.md` on the issue, clear only your own role if assigned lifecycle ownership, verify the applicable state and post the addressed outcome. The same scope-specific verdict starts the agent’s final response and appears on the first line of the comment. The designated author follows the [supervision mode](../governance/DT.md#prompt-assembly).

The sender verifies the saved comment and registers the actual comment ID and content hash with Railway using its session-scoped credential. The daemon monitors Linear, checks the matching registration, authenticated current assignment, permitted outcome and recipient, and accepts at most one transition. Only after sender settlement may it trigger the authorized recipient. The daemon performs no technical evaluation or operational Linear writes. After handoff, the role stays idle without further lifecycle writes.

Keep correlation identifiers in the authorized registration context. Example of an escalation-only comment for a permitted correction follows.

```text
[REV → DEV] CHANGES_REQUESTED
Issue: LLM-XXX
Files: <exact HANDOFF.md link> · <exact PROMPT.md link when required>
Workflow: <version>
Candidate: <actual reviewed SHA>
Action: <bounded correction>
Governance: Retrieve, verify and follow the current MVP Q20 procedure and amendments. Apply PLAN §9 to decision records and further delegations.
Evidence: <PR review and findings links>
```

Approved assignment boundary: maintain a versioned machine-readable workflow and current assignment; assign a unique ID to each activation, including a resumed thread. Registration carries issue/comment ID, content digest, session/attempt and assignment correlation. Validate the registered outcome against authenticated current assignment and permitted workflow version and verify observed comment content. Accept at most one valid outcome and workflow transition per assignment, irrespective of comment ID or hash. Reject stale, altered, unauthorized or duplicate outcomes (retain sanitized audit evidence for LOG). Define canonical encoding/hash and atomic claim behavior in M2; a role prefix, shared Linear identity or claimed session ID alone is insufficient. Do not publish credentials in comments, prompts or logs. If a tracker write or registration fails, do not advance from an incomplete handoff; report failure and preserve evidence. On uncertain acceptance, do not blindly repeat side effects. These are implementation safeguards consistent with approved fail-stop/no-replay rules.

## 4. Transition and label contract

Use the latest owner-approved Q20 and PLAN lifecycle rules. Use at most one Active role and one Agent phase. Preserve applicable milestone, roadmap, provenance and Planned. Keep deferred S5 work under M2 and outside MVP acceptance. Use existing approved labels only, general In progress fallback when uncertain. The table shows normal status and phase mappings. In active supervision route each applicable transition through assigned SUP first. The owner column identifies who performs the update. Clear Active role at every release, including waits.

| Stage/outcome | Current role owns update | Linear status + active phase | Next |
|---|---|---|---|
| Planning not started | PLAN | Backlog; none | PLAN when assigned |
| Active planning / refinement | PLAN | In Progress + Investigating | Complete specification / QA1 |
| Required founder design decision | PLAN | In Progress + For approval | Founder |
| Specification validated for delivery | PLAN | Todo; none; Planned applied | Founder authorization |
| Readiness and independent tests | QA1 | In Progress + Investigating / Testing | DEV on pass, PLAN on bounded refinement |
| Implementation | DEV | In Progress + Investigating / Coding / Debugging / Testing | Candidate CI |
| CI and PR checks | active QA1 or DEV | In Progress + CI | Correct under §5 or proceed to the applicable review |
| Authorized work awaiting an agent | outgoing role | In Progress + Idle | Incoming role sets and verifies actual phase |
| Required founder decision outside final review | outgoing role | In Progress + For approval | Founder |
| Assigned supervision | SUP | In Progress + Supervising | Authorized recipient or founder decision |
| Technical review | REV | In Progress + Reviewing | QA2 on pass, DEV on correction |
| Independent final verification | QA2 | In Progress + Verifying / Testing / CI as applicable | Founder on all gates passed |
| CHANGES_REQUESTED | requesting role | In Progress + Changes requested | Allowed correcting role |
| Resumed correction | assigned correcting role | In Progress + actual active phase | Next gate under §5 |
| BLOCKED | active role | In Progress + Blocked | Founder decision |
| Final promotion | QA2 | In Review + Reviewed | Founder, close QA1/DEV/REV/QA2 |
| Founder rejects after closure | Founder or ChatGPT explicitly instructed by founder | In Progress + Blocked | Held until founder decision, no automatic restart |
| Authorized integration/cleanup | fresh DEV | In Progress + Clean-up when cleaning | Done after verified completion |
| Completed approved work | active assigned role | Done, no active phase | None |

For every assigned role, PASS = all applicable criteria met without outstanding findings; PASS_WITH_NOTES = only advisory findings; CHANGES_REQUESTED = blocking findings with correction allowance; BLOCKED = required verification unavailable or blockers at exhaustion. These are handoff outcomes, not labels. Individual passing outcomes do not imply merge authorization. Planning-only completion requires artifacts and applicable founder approval, not a merge. Non-development completion uses specified acceptance and applicable approval gates. A session loss or connectivity failure is reported through control plane: daemon does not edit Linear labels. Recovery or continuation requires founder authorization.

## 5. Corrections and CI

The shared configurable `correction_cycle_limit` defaults to 1 **per direction per authorized attempt**. Only a newly accepted cross-role request charges its direction. Reruns, return, reassessment and resumption consume no extra cycle. Retain all six independent counters across visits, pauses, resumptions and workflow changes. Only an explicitly authorized new attempt resets them.

| Request | Responsibility and return |
|---|---|
| QA1 → PLAN | PLAN refines and revalidates the specification. The same QA1 session reassesses it. |
| DEV → QA1 | QA1 investigates the independent test defect and documents any change. After a test-only fix, QA1 runs CI, handles the ready PR and proceeds directly to REV when required. |
| QA1 → DEV | DEV corrects implementation or its tests, runs CI and advances the candidate to the applicable gate. |
| REV → DEV | DEV corrects the finding, reruns affected checks and returns the revised PR to REV. |
| QA2 → DEV | DEV corrects the implementation or its tests, runs CI and returns the revised PR to the retained QA2 session. |
| QA2 → QA1 | QA1 corrects its independent tests, records the reason, runs CI and returns the revised PR to the retained QA2 session. |

A failure in the active owner’s own work is corrected and retested directly without charging a cross-role counter. There is no separate CI counter. Never modify another owner’s files or weaken a test to conceal an implementation defect. A cross-owner defect uses the applicable permitted route. Preserve the outstanding verification gate through intervening corrections. If a necessary route is unavailable, exhausted or unresolved, halt and escalate.

PLAN re-estimates time and XYZ against the originally authorized values. Escalate an increase of two or more scale positions in any digit, any 8 (decompose into individually estimated subissues and obtain approval), scope expansion or additional permission. Preserve the control-plane step and pause with In Progress + For approval for reserved decisions. Genuine blockers or exhaustion use In Progress + Blocked. PLAN judges its changes and the daemon routes outcomes.

PLAN defines the checks and required evidence. Bind each CI result to the candidate SHA and tested base. Every pre-review change must pass the candidate gate again. Verify required PR checks after publication and after changes. Final corrections return with current CI evidence to the same QA2 session. QA2 reassesses affected criteria and runs the final candidate’s required CI. No routine repeat REV follows a QA2 correction. Missing required verification cannot pass.

## 6. Approval and integration

**S0 only.** Under the [founder’s S0 decision](https://linear.app/ai-reference-library/issue/LLM-141/validate-installed-codex-app-server-model-selection-session-lifecycle#comment-2caa90e1-a495-4ab3-a7eb-45f3582b85e4), the founder approves and performs the squash into `s0-validation`. A separately authorized DEV verifies integration and cleans up afterwards. The DEV merge steps below illustrate the standard delivery workflow.

QA2’s final handoff contains the PR identifier, explicit target branch, tested base SHA, final candidate SHA, actual REV-reviewed SHA (or not applicable), final QA2 and CI evidence, and advisory findings. Disclose any difference between reviewed and final revisions. Once all applicable gates pass, QA2 promotes to In Review + Reviewed. After the authenticated handoff, the daemon closes the QA1, DEV, REV and QA2 sessions. Reviewed marks the approval gate and cannot establish which revision REV reviewed.

Founder approves exact head SHA, target branch and tested base SHA through the control plane. If head or base changes before merge, stop; revalidate affected review/QA2/CI evidence under authorized continuation, then QA2 requests renewed founder approval. This does not reset counters or imply REV reviewed a revision it did not inspect. Fresh DEV integration session checks exact head/base and performs a successful live Railway authorization check immediately before initiating the approved squash merge. Do not initiate if offline, revoked, invalid or uncertain. The current-turn-finish allowance during disconnection does not override this gate. A head-SHA constraint alone does not ensure the base is unchanged; PLAN must validate concrete integration race controls. If a merge is already in flight, cancellation cannot be guaranteed; verify the actual GitHub result before proceeding, hold on uncertainty, and never blindly retry. Switch local checkout to target and synchronize it; delete local and remote issue branches. Verify merge and cleanup, record evidence, then mark Done and clear active phase, preserving applicable labels. If cleanup fails after successful merge, report the blocker; never repeat the merge. Do not delete unrelated branches or discard unrelated work. If preconditions or effects are uncertain, stop rather than guess.

```mermaid
sequenceDiagram
 participant Q as QA2
 participant L as Linear
 participant R as Railway
 participant D as Daemon
 participant F as Founder
 participant V as New DEV integration session
 Q->>L: Record In Review + Reviewed and final evidence handoff
 Q->>R: Register comment ID and content hash
 D->>L: Observe addressed comment
 D->>R: Verify registration and assignment
 D->>D: Close QA1, DEV, REV and QA2
 F->>R: Approve exact head, target and tested base
 D->>R: Poll authorized command
 D->>V: Initialize integration with approved context
 V->>R: Fresh online authorization check immediately before merge
 V->>V: Verify head/base, squash merge, synchronize target, clean branches
 V->>L: Verified Done and final evidence
 V->>R: Register completion handoff
 D->>D: Close DEV; start LOG after verified completion registration, RETRO after persisted LOG
```

Founder rejection records a control-plane hold. After sessions close, the founder or ChatGPT acting on explicit founder instructions updates Linear to In Progress + Blocked; this is a narrow exception to active-role-only lifecycle ownership, not authority for the daemon to write. If the tracker update fails, hold persists until manual reconciliation. No agent starts automatically. A new attempt requires explicit founder authorization; fresh counters belong only to that attempt. No automatic replay, recovery or unapproved merge/deploy.

## 7. Validation ownership

LLM-126 specifies event/report evidence, automatic LOG then RETRO after successful merge/cleanup and Done, interactive reporting and health UI. See [Observability Design](Observability%20Design.md). Do not retain delivery sessions or alter issue status/labels for reporting. LLM-127 defines acceptance demonstrations and M2 sequencing. M2 PLAN specifies wire serialization/hash, atomic acceptance/idempotency, exact Git/CI checks, safe branch cleanup and review/approval verification for each delivery issue. No runtime proof claimed. Candidate implementation mechanics remain subject to testing and applicable founder decisions.

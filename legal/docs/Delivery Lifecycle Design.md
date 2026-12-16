# Delivery lifecycle — MVP design

**Status:** Design approved and accepted by the founder, 16 December 2026 (LLM-125 complete). Planning only; no implementation, merge or deployment authorized.

**Authority:** [LLM-125](https://linear.app/ai-reference-library/issue/LLM-125), [living MVP design](Orchestrator%20MVP%20Design.md), [DT](../governance/DT.md), [PLAN](../roles/PLAN.md), [Daemon Design](Daemon%20Design.md), [Control Plane Design](Control%20Plane%20Design.md). Approved decisions govern; implementation-specific examples below are proposals unless already approved.

## 1. Issue, branch and evidence

Before Planned, PLAN records the explicit founder-approved target branch in every applicable issue. No assumed develop target. Target changes require founder approval. For development, QA validates readiness and prepares issue branch `llm-XXX` from that target before tracked test writes. The issue identifier supplies XXX (e.g. LLM-125 → llm-125). QA commits its initial independent tests before DEV starts. Handoff includes issue branch, target/base, baseline/test revision, suite and findings. If branch preparation or readiness cannot safely proceed, report a blocker or request a bounded PLAN correction as applicable.

All assigned roles use the issue branch within permission boundaries. DEV owns implementation and its tests; it must not modify QA-owned tests. QA alone corrects its tests, documents why and reverifies. REV may inspect/run tests but not edit tracked files. DEV creates and maintains one draft PR per issue, recording implementation and test evidence. REV records technical findings, QA verification results in the PR. Linear holds concise operational outcomes and links; GitHub owns technical evidence. Non-development issues need no branch, PR or DEV unless required by scope and specified workflow.

## 2. Logical delivery flow

```mermaid
flowchart TD
 P[Planned with explicit target if applicable] --> A[Founder authorizes attempt]
 A --> T{Development?}
 T -->|Yes| Q[QA readiness, branch, committed tests]
 T -->|No| N[PLAN-selected roles]
 Q -->|Blocking; cycle available| PL[PLAN refine and re-estimate]
 PL -->|In scope and below thresholds| Q
 PL -->|Approval required| HOLD[Hold for founder decision]
 Q -->|Ready / advisory| D[DEV implement, draft PR, required CI]
 Q -->|Blocked or exhausted| B[Blocked]
 D -->|Required REV| R[REV review exact candidate]
 D -->|REV not required| V[QA final verification and CI]
 R -->|PASS / PASS_WITH_NOTES| V
 R -->|CHANGES_REQUESTED| RC[DEV correction and affected checks]
 RC --> R
 R -->|BLOCKED| B
 V -->|CHANGES_REQUESTED incl. CI| VC[DEV correction and CI]
 VC -->|Direct return, no repeat REV| V
 V -->|BLOCKED| B
 V -->|All gates passed| F[QA promotes In Review + Reviewed]
 F --> C[Close QA, DEV, REV sessions]
 C --> G{Founder decision}
 G -->|Approve exact candidate/target| I[New DEV: merge and cleanup]
 G -->|Reject with feedback and new authorization| A
 G -->|Hold or reject| B
 I -->|Verified integration and cleanup| E[Done]
 E -->|Verified DEV merge and cleanup only| LG[Separate LOG report]
 LG -->|Current LOG report| RT[Separate RETRO report]
 I -->|Failure or uncertainty| B
 N -->|Specified gates and approvals passed| E
 N -->|Blocking finding| B
```

PLAN supplies the actual issue-specific flow, required roles, allowed transitions and acceptance criteria. The diagram is an example of development with mandatory QA readiness and final verification, REV when required. For non-development, respect any applicable approvals/integration; no automatic completion from merely a role exit. No mandatory SUP; optional exceptions only. LLM-126 adds automatic post-merge/cleanup LOG then RETRO in separate sequential sessions, after Done. Both remain available on demand. Reporting failures do not change delivery state or labels.

## 3. Authenticated handoff

The active agent owns permitted Linear status/phase updates and verifies them before its final handoff. It posts the structured addressed Linear comment, then registers the actual comment ID and content hash with Railway using its session-scoped credential. Daemon monitors Linear, checks matching registration and authenticated active assignment, permitted outcome/recipient and deduplication, then triggers the authorized recipient. No technical evaluation by daemon; no operational Linear writes by daemon. After handoff, the role is idle and performs no further lifecycle writes.

Illustrative logical payload (not frozen wire schema):

```text
[REV → DEV] CHANGES_REQUESTED
Issue: LLM-XXX
DT: <dt-id>
Attempt: <attempt-id>
Session: <session-id>
Candidate: <actual reviewed SHA>
Action: <bounded correction>
Evidence: <PR review and findings links>
```

Proposed implementation binding: registration carries issue/comment ID, content digest and session/attempt correlation. Validate the authenticated session against current assignment and approved workflow; verify the observed comment content matches. Reject stale, altered, unauthorized or duplicate handoffs. Define canonical encoding/hash and atomic claim behavior in M2; a role prefix, shared Linear identity or claimed session ID alone is insufficient. Do not publish credentials in comments, prompts or logs. If a tracker write or registration fails, do not advance from an incomplete handoff; report failure and preserve evidence. On uncertain acceptance, do not blindly repeat side effects. These are implementation safeguards consistent with approved fail-stop/no-replay rules.

## 4. Transition and label contract

Use the latest owner-approved Q20 and PLAN lifecycle rules. One active Agent phase; preserve applicable milestone, roadmap, provenance and Planned. Use existing approved labels only, general In progress fallback when uncertain. Examples below show the normal mapping; no new labels.

| Stage/outcome | Current role owns update | Linear status + active phase | Next |
|---|---|---|---|
| Planning not started | PLAN | Backlog; none | PLAN when assigned |
| Active planning / refinement | PLAN | In Progress + Investigating | Complete specification / QA |
| Required founder design decision | PLAN | In Progress + For approval | Founder |
| Specification validated for delivery | PLAN | Todo; none; Planned applied | Founder authorization |
| QA readiness / tests | QA | In Progress + applicable Testing/Investigating | DEV on pass, PLAN on bounded correction |
| DEV implementation | DEV | In Progress + Coding / Debugging / CI as applicable | Required REV or QA |
| Technical review | REV | In Progress + Reviewing | QA on pass, DEV on correction |
| Final verification | QA | In Progress + Verifying / Testing / CI as applicable | Founder on all gates passed |
| CHANGES_REQUESTED | requesting role | In Progress + Changes requested | Allowed correcting role |
| Resumed correction | assigned correcting role | In Progress + applicable active phase | Requesting role |
| BLOCKED | active role | In Progress + Blocked | Founder decision |
| Final QA promotion | QA | In Review + Reviewed | Founder; close DEV/REV/QA |
| Authorized integration/cleanup | fresh DEV | In Progress + Clean-up when cleaning | Done after verified completion |
| Completed approved work | active assigned role | Done; no active phase | None |

PASS = all applicable criteria met without outstanding findings; PASS_WITH_NOTES = only advisory findings; CHANGES_REQUESTED = blocking findings with correction allowance; BLOCKED = required verification unavailable or blockers at exhaustion. These are handoff outcomes, not labels. Individual passing outcomes do not imply merge authorization. Planning-only completion requires artifacts and applicable founder approval, not a merge. Non-development completion uses specified acceptance and applicable approval gates. A session loss or connectivity failure is reported through control plane: daemon does not edit Linear labels. Recovery or continuation requires founder authorization.

## 5. Corrections and CI

One common configurable correction_cycle_limit, initially 1. Separate counters per authorized attempt for QA→PLAN, REV→DEV, QA→DEV. One request + correction + reassessment is one cycle; revisiting a step does not reset it. PLAN re-estimates time/XYZ, compares each digit with originally authorized scale value, escalates at ≥2 scale positions increase, or any 8 (decompose into individually estimated subissues and obtain approval), scope expansion or permission increase. Do not resume execution until the required approval. Otherwise route updated specification back to QA within the existing cycle. PLAN judges its changes; daemon routes outcomes.

DEV runs required CI before REV handoff (and before the next applicable verification gate if REV is omitted). Required CI must pass again on changed candidate before founder approval. During final QA, a CI failure routes to DEV using the existing QA→DEV correction allowance; DEV corrects, reruns affected checks and returns directly to QA, no automatic repeat REV. At exhaustion report BLOCKED. No separate CI counter or additional agent. An unverifiable check cannot be reported PASS. Prior to the first review, DEV remains responsible for implementation/CI; if it cannot complete required checks, report the blocker. Specific checks and exact evidence must be defined in the Planned issue.

## 6. Approval and integration

Final QA handoff contains PR identifier, explicit target, final candidate SHA, actual REV-reviewed SHA (or not applicable), QA and CI results on final candidate, and advisory findings. Preserve evidence links. When all applicable gates pass, QA promotes to In Review + Reviewed and the daemon closes DEV, REV and QA sessions. Reviewed is a lifecycle phase, not proof that REV reviewed the final revision. After QA-driven corrections, explicitly disclose any gap between reviewed and final SHA; final QA and CI remain mandatory where required.

Founder approves exact candidate and target through the control plane. New DEV integration session rechecks authorization, candidate and target; stop and request renewed approval if either changes. Squash merge the approved PR. Switch local checkout to target and synchronize it; delete local and remote issue branches. Verify merge and cleanup, record evidence, then mark Done and clear active phase, preserving applicable labels. If cleanup fails after successful merge, report the blocker; never repeat the merge. Do not delete unrelated branches or discard unrelated work. If preconditions or effects are uncertain, stop rather than guess.

```mermaid
sequenceDiagram
 participant Q as QA
 participant L as Linear
 participant R as Railway
 participant D as Daemon
 participant F as Founder
 participant V as New DEV integration session
 Q->>L: Record In Review + Reviewed and final evidence handoff
 Q->>R: Register comment ID and content hash
 D->>L: Observe addressed comment
 D->>R: Verify registration and assignment
 D->>D: Close DEV, REV, QA
 F->>R: Approve exact candidate and target
 D->>R: Poll authorized command
 D->>V: Initialize integration with approved context
 V->>V: Recheck, squash merge, synchronize target, clean branches
 V->>L: Verified Done and final evidence
 V->>R: Register completion handoff
 D->>D: Close integration DEV; start separate LOG then RETRO after Done
```

Owner rejection with feedback starts a new attempt only upon explicit authorization; fresh counters belong to that attempt. Rejection without further work remains blocked. No automatic replay, recovery or unapproved merge/deploy.

## 7. Validation ownership

LLM-126 specifies event/report evidence, automatic LOG then RETRO after successful merge/cleanup and Done, interactive reporting and health UI. See [Observability Design](Observability%20Design.md). Do not retain delivery sessions or alter issue status/labels for reporting. LLM-127 defines acceptance demonstrations and M2 sequencing. M2 PLAN specifies wire serialization/hash, atomic acceptance/idempotency, exact Git/CI checks, safe branch cleanup and review/approval verification for each delivery issue. No runtime proof claimed. This artifact records the six approved design decisions; candidate implementation mechanics remain subject to testing and applicable founder decisions.

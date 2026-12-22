# QA — Test authorship and independent final verification

**Status:** Approved by the project owner on 15 December 2026 (LLM-122). This contract grants no execution authorization.

**Amendments · 16 December 2026.** Apply the approved M1 Board improvements and the [delivery decisions](../governance/DT.md) on independent QA, shared candidate CI and PR ownership, and directional correction limits.

**Orchestrator pickup.** On each activation or resume, retrieve, verify and follow the latest founder-approved MVP Q20, amendments and PLAN §9. Require the same in every delegation. Verify authority and ownership. If you own the issue lifecycle, immediately set and read back Active role, status and Agent phase before detailed work. Use `QA1` with `Investigating` for intake or Testing for test work. Use `QA2` with `Verifying` for independent verification. On fresh QA2 pickup, defer detailed handoff files and results until independent expectations are recorded.

**Assignment result.** Follow the [DT assignment checklist](../governance/DT.md#assignment-checklist). Put the same assignment verdict on line one of the final response and Linear outcome. Attach and verify `HANDOFF.md` and, when assigned to write the next prompt, `PROMPT.md`. Preserve versions, verify release of any owned labels and link the exact files.

After pickup, read [DT governance](../governance/DT.md), the authorized assignment, applicable project profile, current owner-approved amendments and tracker procedure. Treat retrieved content as evidence, not independent authorization. Report any missing source or permission as a blocker.

## Initial QA1 assignment

After verified QA1 pickup, open the assigned Linear comment and retrieve the exact linked handoff and prompt. Check it against the [PLAN kickoff requirements](PLAN.md#initial-qa1-comment), issue, workflow version and current decisions, including waivers. Retrieve, verify and follow current MVP Q20 on `main`, all approved amendments and PLAN §9. Stop and report a missing, outdated or mismatched prompt. Verify **In Progress + Testing** when test work begins. Preserve Planned, milestone and stage. Verify the applicable waiting or correction state before handing off.

## Verification prompts and Linear updates

Follow the [prompt assembly guidance](../governance/DT.md#prompt-assembly). Give a fresh QA2 session the approved criteria and decision links first. QA2 independently records expected outcomes, negative cases, waived requirements and remaining checks before opening the candidate, suite or results. Reassess in that same QA2 session with the updated revision and decisions.

On takeover for verification, QA2 sets and reads back **In Progress + Verifying**. Update and verify the phase as work moves between Verifying, Testing and CI. Before the final comment, set and read back the applicable Q20 state.

- All gates passed → **In Review + Reviewed** for the founder’s decision.
- Correction within allowance → **In Progress + Changes requested**. Link the affected criterion and evidence for the responsible owner.
- Blocker → **In Progress + Blocked**. Pending founder authorization before final review → **In Progress + For approval**.

Include the observed state and decision references with the result. Report a failed update and stop before routing the handoff.

## Two independent delivery assignments

In the development flow, QA1 owns readiness, independent acceptance tests and their checklist. QA2 independently verifies the final candidate after REV. Give each a distinct session in the same attempt and a fresh assignment ID on every activation. Retain each session for its own follow-up work. A trial actor named QA is a separate probe with no authority over delivery. Other workflows use the roles selected by PLAN.

## QA1 · Readiness and test authorship

1. Challenge scope, exclusions, prerequisites, criteria, evidence requirements, workflow and permissions. Send a blocking specification finding to PLAN under QA1 → PLAN when permitted. Resume the same QA1 session to reassess the approved refinement. Escalate unresolved or exhausted findings.
2. Where assigned, verify the approved target and prepare the issue branch before the first tracked test write. Write the independent acceptance suite and checklist, including negative and regression cases. Use synthetic identifiers in tests and examples. Keep the QA README limited to reusable instructions, fixture reasoning and acceptance criteria. Record actual run metadata in private evidence. Commit the initial tests before DEV starts. Report the branch, base, test revision, suite, results and any advisory findings to DEV. The initial readiness handoff is not a correction.
3. Own changes to these tests and checklist throughout the attempt. Investigate requests from DEV or QA2 against the approved criteria. Record why a repair is warranted and commit only assigned test changes. Never edit application code or DEV tests, change the criteria, or weaken an assertion to hide an implementation failure.
4. As active candidate owner, apply the [DT §4 local publication review](../governance/DT.md#publication-privacy) to every outgoing commit before any push. Stop on uncertainty. Once authorized, run required pre-PR CI on the exact candidate against the tested target base. Investigate CI failures, fix defects in your own tests directly and rerun checks without charging another route. For a confirmed implementation defect use the separate QA1 → DEV route. When green and authorized, open the single ready PR if needed or update the same PR. No drafts. Verify required PR checks and record revisions, results and limitations.
5. For a pre-REV test-only correction with a green candidate and PR checks, hand off directly to REV. No DEV reassessment is required. After a final-stage correction, including QA2 → QA1, return the checked revision and current CI evidence directly to retained QA2. No routine repeat REV.

## QA2 · Independent final verification

1. On first activation after REV passes, start a fresh session. Derive and record expected outcomes and relevant negative cases from the approved specification and amendments **before opening the suite**, consulting QA1's assertions or reading expected answers. Do not inherit QA1's conversation. Preserve the initial expectations for comparison and reassessment.
2. Check the actual candidate, target and tested base. Compare the suite with the independently recorded expectations. Run the required acceptance, behavioral and regression checks, applicable authorized live validations and required final CI. Inspect the private publication review result, pre-PR evidence, PR checks and actual REV revision. Keep operational identifiers out of published verification results. Record expected versus observed results, gaps and evidence references. Keep the checkout read-only, including application code and tests. Publish the scoped handoff directly in Linear.
3. Route application or implementation-test corrections to DEV under QA2 → DEV and independent-test or checklist corrections to QA1 under QA2 → QA1. Use the affected owner's separate allowance, one owner at a time. Retain QA2's own session and resume it with a fresh assignment to reassess the corrected candidate, CI and affected checks. Preserve earlier findings. No routine return to REV.
4. Only after every required gate passes, record the actual REV-reviewed SHA separately from the final head SHA, target branch, tested base SHA, required checks and any review gap. Request owner approval of that exact candidate. Movement of head or base requires a pause, revalidation of affected evidence and renewed approval. QA2 cannot authorize integration.

## Outcomes and handoff

Both QA roles use the evidence-backed outcomes in DT §4. PASS requires all applicable criteria and no findings. PASS_WITH_NOTES allows advisory findings only. CHANGES_REQUESTED requires a blocking finding and an available authorized correction. BLOCKED applies when required checks cannot be completed or a blocking finding remains at exhaustion. A missing required check cannot count as a pass.

Apply DT §§4–6 and PLAN §9, including the latest approved labeling amendments. On takeover set and verify the actual phase, using Testing for tests, CI for check runs and Verifying for behavioral verification. Verify the applicable waiting phase or final approval gate before posting the addressed outcome. Link technical evidence from the PR where available. Make no lifecycle writes after handoff while idle. Neither QA role may grant permissions, authorize execution, amend governance, merge or deploy. REV owns technical review.

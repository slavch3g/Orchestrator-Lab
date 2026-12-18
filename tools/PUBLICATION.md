# Issue CI and publication checks

The S0 workflow checks issue branches named `llm-<number>` against the approved `s0-validation` target. It can run from a branch that contains this workflow before a PR exists. Subsequent PR events check the same candidate against the current target. The workflow never publishes changes or authorizes a merge. Use the independent QA and DEV test directories `tests/qa_llm<number>` and `tests/dev_llm<number>` for each S0 issue. The job includes previous suites and rejects missing, empty, skipped or failing suites.

## Before the first push and every update

1. Read the current governance on main, verify the approved issue scope and confirm the exact live target and candidate revisions. Check the target is an ancestor and there are no competing updates. A change of target requires explicit approval.
2. Run the following locally from a clean checkout using full verified commit SHAs.

```sh
python3 -B tools/check_publication.py --base "$TESTED_BASE" --head "$CANDIDATE"
```

3. Inspect the complete outgoing history privately. Review each commit, including merge parents, paths, messages, Git identities, diffs and previously deleted versions. Check output paths, PR text and attachments. Use synthetic examples only. Keep real operational IDs in authorized private records. Do not copy the findings into public evidence.
4. Hold on incomplete checks, unresolved exposure or changed revisions. Rewriting history or publishing requires separate authorization. Repeat the review on the corrected pair. A subsequent deletion cannot remove an earlier revision from history.
5. The authorized owner pushes only the approved issue branch. Compare the candidate and tested base in the push job summary with the approved pair. Once green, open the single ready PR or update that same PR. Require matching PR evidence and all required checks. Repeat if either revision changes. The workflow checks both refs before and after the suites. The approver must still verify both live refs at the integration gate.

## What the local check covers

The checker returns 0 when it finds no matching patterns, 1 for findings and 2 for an incomplete check. It walks all outgoing commits and inspects each unique file snapshot. It flags UUID-like identifiers, selected long correlation fields, common private home paths and unreadable content. It recognizes approved Linear issue comment links and the synthetic home used in the redaction fixture. It withholds raw matches and identities. Match a reported Git object to its path via a private inspection of the named commit. A path number counts from one in Git tree order.

Patterns cannot decide whether a Git name or email is public, or detect every sensitive value. Manual review remains mandatory. Run the helper from a trusted source. Check the exact outgoing history locally before any CI-triggering push. The public job cannot undo disclosure.

## Validate changes offline

Run `python3 -B tools/test_check_publication.py` with Git and Python. Run `python3 -B tools/test_issue_ci.py` with Git, Bash, Python 3.9+ and PyYAML. These tests use disposable local repositories. They exercise the workflow scripts with synthetic events. GitHub-hosted actions, real project suites and live Codex trials require their own evidence.

For a new approved target outside S0, update the PR branch filter and target setting together and test the new mapping. Never infer a different target from a branch name.

# Independent clock, precision and causal-order acceptance

QA1 owns this directory. The scope is LLM-160 within the shared LLM-143 delivery,
branch and PR. DEV owns application code, implementation tests and CI. The tests
call real assessors, the native observer method and PostgreSQL service boundaries
offline. Synthetic data is not a live run or acceptance result. This directory
contains no actual assignment, runtime or run-report metadata.

## Run

Use Python 3.12 and the pinned S0 dependencies. PostgreSQL cases require the
explicitly disposable local `s0_qa` database, `S0_QA_DISPOSABLE=1` and private
`S0_QA_DATABASE_URL`. Only localhost, 127.0.0.1 and the isolated CI `postgres`
service are accepted. Each case drops only its random test schema. Never use
real control-plane data or print credentials.

```sh
PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests/qa_llm160 -v
```

Missing implementation, dependency or database is an error, never a skipped green
gate. Initial pre-fix failures are expected and must be reported separately from
test defects. Run affected QA and DEV suites in separate discovery processes to
avoid their shared helper module names. No network trial, runtime process or
fixture mutation is performed by these tests.

## Source model and independent expectations

`support.py` loads retained QA-owned controls, not DEV fixtures. A fresh synthetic
source clock offset is applied when constructing observations. Assessment receives
copies and must not rewrite a raw timestamp, history row, frame or record.

For inherited commands, service times stay on the service clock; daemon/runtime
and their native history use the synthetic Mac clock. The supplied
`timing_sources.claim_ack` is a normalized offline acceptance-receipt source:
event, command, assignment, accepted, local received_at and clock. It documents
the causal edge that a production adapter must corroborate. Its field names are
test input, not a prescribed public wire API. Do not ignore a supplied contradictory
local receipt, fabricate it from timestamps, or infer acceptance from proximity.

For handoffs, service commit/reservation stays on the service clock. Native
history and native `createdAt` retain whole-second values. The actual
`HandoffRuntime.observe` method records the independent local receipt time. The
constructor is bypassed only to isolate this notification method; no turn or
network transport is launched. The frame, observed event and independent history
remain separate. Zero and 125 ms receipt delays describe identical native starts.

Independent clock comparisons have an **inclusive ±10 second** allowance, with
identity and independent causal proof required. Exercise both signs at 0.10035,
10 and 10.001 seconds, plus equality. Beyond 10 seconds needs reconciliation and
stays HOLD while unresolved. The historical negative claim/dispatch delta is
generated synthetically; retain the earlier real strict HOLD untouched. Report
signed raw deltas and their source clocks, not adjusted timestamps. DEV chooses
the diagnostic encoding; fresh QA2 must verify it against the retained sources.

The allowance never extends a same-clock deadline, freshness threshold, token
expiry, intent-before-reservation requirement, local request/start order, sender
terminal/idle prerequisite, or real overlap. It never grants a second start,
restores an expired command, repairs missing history or excuses reported settings.

Every mutation starts with a passing zero-offset control. A negative that needs
the future timing behavior additionally qualifies its valid ±10 s or delayed
receipt control before asserting HOLD. This intentionally stays red before the
positive behavior is implemented, preventing an unrelated false HOLD from being
misreported as successful negative coverage. Record the observed failing predicate
separately when diagnosing pre-fix results.

## Clock inventory

The companion inventory classifies production comparisons and indexes temporal
expressions across source, helpers and tests. Keep the classification current
when DEV changes a boundary. Change only comparisons whose clocks can differ.
Unit conversion, precision and notification latency are separate from clock skew.

## Reusable acceptance checklist

1. Retrieve, verify and follow the latest founder-approved MVP Q20 and PLAN §9 on
   main, LLM-122/125/127, the ownership, immediate-pickup, verdict and file amendments
   and all later decisions. Require identical compliance in every delegation.
   Verify sole ownership and immediately read back the authorized Active role,
   status and phase. Never invent labels; use In progress if uncertain. Preserve
   M2, S0, Bug, Planned and milestone; leave the idle parent unchanged during child
   intake. Use the same first-line addressed verdict in the outcome and final reply.
2. Verify the shared branch/base/PR, intact role-governance ancestry, one attempt,
   included allowance and no competing role. Keep runtime identities private.
   Fresh QA2 records independent expectations before opening tests or detailed
   results. The prior diagnostic QA2 exposure is not independent acceptance.
3. Inventory each time source, precision, unit and causal edge. Replay the historical
   claim/dispatch discrepancy without changing its original evidence. Check both
   signs, exact boundaries and unresolved larger offsets in commands and handoffs.
   Require signed diagnostic deltas and original timestamp preservation.
4. In clean and contested handoffs compare native frames/history with local
   observation at zero and 125 ms delay. Verify assignment/thread/turn, the winning
   outgoing request, actual native start, retained QA thread and unique A3. Do not
   add invented native fields or equate receipt time with the native start.
5. From passing controls isolate premature local execution, late same-service
   intent, missing proof, foreign/contradictory starts, missing history, reported
   setting conflicts, serialized contention, extra winner and replay effects.
   Prove sender terminal and idle are both required at the actual service boundary.
6. Preserve exact 45-second Pending expiry and heartbeat freshness, strict token
   validity and Running-state behavior. Check just-before and at-boundary cases
   with other prerequisites valid so they fail for the intended reason.
7. Keep pre-fix failing expectations and passing invariants distinct. Run new,
   affected and inherited suites with pinned dependencies and disposable PG;
   report failures, errors and skips. Never weaken a test to fit current code.
   Publish only after all applicable gates and full outgoing-history privacy
   review/checker; fresh push/PR CI must cover the exact combined head/base.
8. Use the approved parent s0.2 routes and cumulative S0 counters. Initial timing
   readiness/tests and returns consume no correction. Keep non-happy-path triage
   separate from mandatory timing and false-pass gates. No old clock/history
   exception transfers. Only absent resolved model/effort has the scoped waiver.
9. Attach new sanitized HANDOFF.md and, for the assigned direct next recipient,
   PROMPT.md to the child; verify association, access and content. Preserve prior
   versions. Release the owned role and verify the applicable waiting phase before
   one addressed outcome. The initial QA1 test handoff goes to retained DEV under
   qa_ready → build, Idle. Combined REV and fresh independent QA2 remain required,
   with separately authorized live cases and founder-only exact-pair integration.
   Do not launch a successor, trial, deployment, merge or cleanup.

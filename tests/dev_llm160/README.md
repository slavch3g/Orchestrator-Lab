# DEV clock and receipt regressions

## Current causal policy and QA2 F1/F2 correction

The [founder causal-evidence policy](https://linear.app/ai-reference-library/issue/LLM-160#comment-b2b671ad)
supersedes the historical ten-second cutoff described below. The focused
`test_precision_domains.py` scenarios cover the subsequent
[QA2 findings](https://github.com/slavch3g/Orchestrator-Lab/pull/4#issuecomment-7952976536).

A whole-second native start represents the half-open interval `[t, t+1)`.
Request or reservation overlap with that interval needs the complete verified
causal chain; the point delta alone does not prove a reversal. A native interval
entirely before the request, an explicitly precise native reversal, negative
same-host notification latency, or a precise local receipt/request/notification
reversal still HOLD. No local deadline or timestamp changes. Native frame/history
must still agree exactly. With no independent delay measurement, diagnostics
report unknown exact latency and bounds; an explicit capture delay is checked
against the native precision interval, separately from quantization residual.

The scalar calibration establishes the service/runtime clock pair and their
declared aliases. Distinct founder and history clocks stay unknown and require
the applicable causal proof. Native history window checks use the actual source
pair rather than a global calibration flag. No zero offset is invented for a
third clock. Source immutability and all authorization, persistence, history,
settlement, contention, settings, deadline and single-start checks remain.

Existing DEV assertions were amended for the corrected source semantics:

- The precise false-native-start control explicitly declares precision zero;
  its real reversal and expected HOLD are retained.
- Distinct native/runtime clock diagnostics now require unknown calibration
  and latency rather than an invented service offset.
- Unreported native calibration with complete proof now passes with warnings;
  a paired missing-reservation source still HOLDs.

No QA1 file or expectation changed in this QA2 correction. Earlier DEV-authored
QA1 amendments and their ledger remain intact for independent reassessment.

## Historical implementation notes (superseded where stated above)

These are synthetic offline implementation checks. They do not prove a live
clock calibration, runtime start, trial or acceptance. QA1 owns its separate
timestamp inventory and independent tests, which are unchanged.

`s0_timing.MAX_SKEW_SECONDS` is the single inclusive 10 second policy. Supplied
capture calibration must identify source clocks and remain within that bound.
It is not a request to shift observations. Comparisons report signed raw source
deltas, clock deltas and derived causal deltas; records, native frames and history
remain unchanged. Decimal arithmetic avoids turning decimal source equality
into a tiny floating-point inversion. An unbounded or contradictory calibration
remains HOLD, including exactly 10.001 seconds.

The legacy source format remains supported with its strict ordering and native
precision constraints. Cross-clock relaxation without a supplied calibration
requires actual causal receipt sources: the service claim ID/time and local RPC
send/receive interval for commands, or the service reservation and settled
predecessor plus local receipt and independent native start/history for handoffs.
No offset is invented from packet latency. Missing proof is never replaced with
a synthetic production receipt. Notification `createdAt`/`startedAt` is captured
separately from local receipt; native history must agree with the native value.

## Audited comparisons

| Source | Clock domain and unchanged or corrected rule |
| --- | --- |
| `s0_evidence` event windows, service claim → dispatch, runtime settlement → persisted state, status read | Independent source clocks; reconciled through the common policy with actual identities and acceptance receipts. Persisted status/event timestamp equality remains strict. |
| `s0_evidence` native history | Native precision and observer receipt remain separate. The legacy whole-second constraint remains; every independent history page and the unique new turn are mandatory. |
| `s0_handoff_evidence` commit → reserve | One service clock, strict order; no allowance. |
| `s0_handoff_evidence` reserve → native start/request; sender settlement → next reserve | Independent service/observer clocks with persisted intent, correlated request and settlement sources. Actual local reservation receipt order stays strict. |
| `s0_handoff_evidence` request/start/emission/terminal/idle | One local observer clock, strict order; no allowance. |
| `s0_handoff_evidence` race validation and overlapping claims | Actual common-state contention intervals, strict order/overlap; proximity is never overlap. |
| `s0_control` health, Pending expiry, token validity, claim and persistence | One service clock. Heartbeat freshness `[0,45)`, exact 45-second Pending deadline and token validity remain strict. Running does not inherit Pending expiry. |
| `s0_handoff_service` reservation, terminal plus idle, single sender and claim | Transactional state and service clock. Guards are unchanged; reservation replies export the actual persisted predecessor state. |
| `s0_daemon` heartbeat cadence and waits | Local daemon clock, strict scheduling. Actual acceptance RPC interval and returned service event/time are captured before dispatch. |
| `s0_probe`, `s0_handoff_runtime`, `s0_client` timeout loops | Local monotonic deadlines, unchanged. Native notification fields are copied only when supplied. |
| `s0_contract` lifecycle/no-overlap, interrupt, close/release | Same local observer ISO timestamps, unchanged strict sequence. |
| `s0_setup`, `s0_workos` credential/confirmation/issuer expiry | Existing security deadlines and freshness, unchanged; no expiry extension. |
| Usage, `durationMs`, tooling waits and CI revisions | Metrics, unit conversion and local tooling constraints, unchanged. |

The tests exercise signed diagnostics, independent source preservation, both
calibration boundaries, malformed/foreign/missing receipts, actual early dispatch,
native history conflicts, and strict local intent/request/terminal order. Actual
PostgreSQL and daemon paths establish that exported receipts correspond to stored
service events and settled predecessor state. The independent suite separately
exercises exact deadline boundaries and terminal plus idle prerequisites.

Run with Python 3.12 and pinned dependencies:

```sh
python -B -m unittest discover -s tests/dev_llm160 -v
```

The database must be explicitly disposable (`S0_QA_DISPOSABLE=1`, database
`s0_qa`, loopback or the isolated CI PostgreSQL service). Keep all raw output and
operator evidence private. No skips or live action are authorized by these tests.

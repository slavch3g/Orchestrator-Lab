# Timestamp comparison inventory

## Current causal policy — DEV-authored v8 amendment

The [founder decision](https://linear.app/ai-reference-library/issue/LLM-160#comment-b2b671ad)
supersedes the numeric cutoff in the historical inventory below. Ten seconds is
now a diagnostic reference only. See [amendment attribution](DEV-AMENDMENTS.md).

| Current path | Authoritative source and rule |
| --- | --- |
| `s0_timing.ClockChecks` | Finite supplied calibration and clock provenance remain validated. Optional absent calibration is explicitly unknown, never inferred from latency. Same-clock or calibrated inversions HOLD. Each cross-clock exception requires the caller's verified receipt for that edge. No global tolerance. |
| Command send → claim → receive → dispatch | Matching accepted event/command/assignment, service claim time, real local send/receive interval and same-host dispatch order. Calibrated send/claim/receive comparisons are strict; endpoint distances include transit latency and have no cutoff. Incomplete or contradictory receipt HOLD. |
| Command measured window, settlement and status | Preserve request/authentication, immutable service status binding, fresh response, complete independent inventory/history and exactly one correlated turn. Only a complete claim round trip plus those verified records qualifies cross-clock reconciliation. Legacy captures retain strict UTC comparison. |
| Intent → reservation | Same-service committed intent precedes reservation; strict without grace. Reserve response binds the intent, assignment, service time and persisted settled predecessor. Missing mandatory receipt HOLD. |
| Sender terminal + idle → successor | Actual predecessor assignment/thread/turn/completed/idle and local settlement before receipt remain mandatory. Clock differences never manufacture these observations. |
| A3 receipt → outgoing request → observed start | Same-host comparisons are strict. Receipt at 131.510 or 131.900 after request 131.500 HOLD despite observation 132.125. Equality requires the matched receipt, winning comment/request digest/settings, unique turn and independent history. |
| Native start/history → notification | Independent raw native timestamp and identity must agree exactly. Preserve whole-second precision separately from receipt latency. A shared-clock or calibrated start before reservation/request, or a negative notification latency, HOLD. A delayed notification alone is not a new timeout. Unknown calibration requires the correlated receipt/history chain and explicit warning. |
| Diagnostics | Preserve raw values, source roles, precision, signed delta, known/unknown calibration, verified latency or unknown latency, warning reason and supporting proof. Publish success warnings only after all applicable gates pass. Protocol success remains PASS. |
| Six former T2 observations | Independently assess both routes at −10.001, +10.001 and +12 seconds. Complete synthetic chains PASS with unknown-calibration warnings; missing receipt or contradictory local request ordering HOLD. Preserve original failures and leave LLM-173 unchanged. |
| Deadlines, expiry, freshness, timeouts, overlap, versions, idempotency, identity and reported settings | All existing strict checks remain in their authoritative local, monotonic or transactional domains. No production producers, deadline code or CI configuration changed in this correction. |

The original expression index below records the pre-implementation inventory,
with historical line numbers. Current affected comparisons are in
`ClockChecks.ordered`, `ClockChecks.native_start`, `assess_trial`'s receipt interval
and measured-window checks, and `assess_handoff`'s reservation/predecessor,
native-history and outgoing-request checks. Focused executable coverage is in
`tests/dev_llm160/test_causal_policy.py`; original cases remain in `test_timing.py`.

## Historical inventory (superseded where indicated above)

This inventory covers source code, helpers and test expectations. Source units
are seconds unless explicitly stated. No timing policy is implemented here.

| Source/function | Clock / precision | Order evidence and classification |
| --- | --- | --- |
| `s0_control.CommandService.oauth` | verifier/server epoch seconds; token exp/nbf supplied by issuer | Authentication validity stays strict; no 10 s expiry extension. |
| `s0_control.CommandService.health`, `expire`, `create_start`, `accept` | one server clock; floating epoch seconds persisted by PG | Heartbeat age `[0,45)`, Pending expiry and claim deadline use the same server; strict. Running does not expire as Pending. |
| `s0_control` status, event/result timestamps | service epoch seconds | Stored update and service observation must agree; contradictory same-service values remain invalid. |
| `s0_setup` credential cache, pending evidence, confirm | same setup/server clock; epoch seconds and relative Timer delays | All 45 s, min(token expiry, deadline), fresh confirmation and credential erasure checks remain strict. |
| `s0_workos.GrantVerifier`, introspection | verifier clock and issuer exp, HTTP timeout seconds | Explicit token-expiry gate and bounded HTTP timeout remain strict; do not broaden authentication. |
| `s0_daemon.Poller` heartbeat scheduling | local injected clock / interval seconds | 15 s scheduling interval stays local; service decides 45 s health. Receipt sequence establishes claim before dispatch. |
| `s0_client` RPC, interrupt and settlement loops | local monotonic seconds | Finite waits and local request/settlement ordering stay strict. |
| `s0_client` event envelope / `s0_contract.assess_run` | local observer ISO UTC; not native start time | Same observer lifecycle sequence, no overlap, interrupt, close/release ordering remain strict. |
| `s0_probe` runtime loop | monotonic deadline plus local wall event capture | Local timeout stays strict. Native start/history source is separate from local observation. |
| `s0_probe.IndependentHistory` | native startedAt in whole seconds | Preserve native row and precision; match thread/turn independently, never replace startedAt with receipt time. |
| `s0_evidence.assess_trial` command ordering and measured window | founder, service, daemon/native epoch clocks | Cross-clock event/window comparisons need inclusive ±10 s plus causal receipts and matching identity. Same-source sequences remain strict. |
| `s0_evidence.assess_trial` history/start comparison | native history seconds vs local receipt / observer clock | Current `<1 s` relation is a precision check, not the approved 10 s independent-clock rule. Account for latency separately. |
| `s0_evidence.assess_trial` persistence/status observation | service update vs independently timed founder read | Keep exact stored service source binding. Cross-clock observation must use causal response and preserve both raw values. |
| `s0_handoff_service` register, claim, reserve, launched, settle, audit | service clock; epoch seconds | PG transaction and state, matching assignment/turn, committed intent and acknowledged sender settlement prove causality. Time allowance grants no transition or dispatch. |
| `s0_handoff_runtime` event/request capture | local observer clock; floating seconds | requested_at, local event emission and native receipt have local order. Native createdAt/history is separate; preserve both values. |
| `s0_handoff_runtime` start/settlement waits | local monotonic seconds | 30 s start wait and bounded settlement remain strict. |
| `s0_handoff_evidence` intent → dispatch | both service-side epoch values | Same-clock order stays strict, including a 100.35 ms late commitment. |
| `s0_handoff_evidence` dispatch → runtime, sender settlement → next dispatch | service vs local observer clocks | Inclusive ±10 s only with the actual committed intent and settlement/receipt proof. Never excuse true early dispatch. |
| `s0_handoff_evidence` history.started_at == started.time | native whole-second source vs local notification receipt | Exact equality currently rejects harmless 125 ms delay. Native identity/history and observer time must stay distinct. |
| `s0_handoff_evidence` request window | local requested_at / local event emission; service dispatch cross-clock | Local request before observation/terminal stays strict. Cross-clock dispatch check requires causal acceptance. |
| `s0_handoff_evidence` contention timestamps | each pre-claim client/observer; service validation/version | Require actual common-state overlap, two valid registrations, one winner and one intent. Proximity/tolerance cannot manufacture overlap. |
| duration/usage checks | durationMs → seconds; nonnegative finite metrics | Unit conversion and metric validity are not clock-skew comparisons. |
| QA/DEV 141, 142, 143 helpers and temporal assertions | synthetic source clocks above | Retain controls; review exact-time negatives by clock domain after implementation. No DEV fixture supplies expectations for this suite. |
| `tools` CI simulations / subprocess waits | local tooling clock and synthetic git events | Tool execution limits and revision assertions are not cross-clock delivery comparisons. |

The mechanical expression index below includes temporal comparisons in tracked
Python source and tests. Some are metric/type checks; the table supplies their
semantic classification rather than authorizing blanket replacement of operators.

| File | Line | Temporal expression |
| --- | --- | --- |
| `s0_contract.py` | 260 | `max((_time(first_seq[k]['occurred_at']) for k in ('terminal', 'idle'))) <= _time(seq['started']['occurred_at'])` |
| `s0_contract.py` | 291 | `times['interrupt_request'] <= times['action_settled']` |
| `s0_contract.py` | 255 | `_time(seq['started']['occurred_at']) <= min(_time(seq['terminal']['occurred_at']), _time(seq['idle']['occurred_at']))` |
| `s0_contract.py` | 279 | `_time(seq['terminal']['occurred_at']) <= _time(seq['interrupt_request']['occurred_at'])` |
| `s0_contract.py` | 287 | `times['started'] <= times['wait_request'] <= times['interrupt_request'] <= min(times['terminal'], times['idle'])` |
| `s0_contract.py` | 289 | `max(times['terminal'], times['idle'], times['action_settled']) <= times['closed'] <= times['released']` |
| `s0_control.py` | 204 | `(method, path) == ('POST', '/v1/daemons/heartbeat')` |
| `s0_control.py` | 286 | `founder_expiry <= now` |
| `s0_control.py` | 309 | `row['state'] == 'Expired'` |
| `s0_control.py` | 130 | `row['heartbeat'] is not None` |
| `s0_control.py` | 130 | `0 <= now - row['heartbeat'] < DEFAULTS['offline_seconds']` |
| `s0_control.py` | 140 | `type(now) not in (int, float)` |
| `s0_control.py` | 305 | `row['expires_at'] <= now` |
| `s0_control.py` | 116 | `type(claims['exp']) in (int, float)` |
| `s0_control.py` | 117 | `claims['exp'] > now` |
| `s0_control.py` | 117 | `claims.get('nbf', now) <= now` |
| `s0_control.py` | 224 | `row['updated_at'] <= now` |
| `s0_control.py` | 192 | `result.get('state') == 'Expired'` |
| `s0_daemon.py` | 109 | `self.last_heartbeat is None` |
| `s0_daemon.py` | 109 | `now - self.last_heartbeat >= 15` |
| `s0_evidence.py` | 59 | `set(r['negative_starts']) >= {'replay', 'conflict', 'invalid', 'expired'}` |
| `s0_evidence.py` | 64 | `start <= timestamp(chat['start_time']) < timestamp(chat['status_time']) <= end` |
| `s0_evidence.py` | 91 | `required['started']['time'] <= min((required[k]['time'] for k in ('terminal', 'idle')))` |
| `s0_evidence.py` | 92 | `max((required[k]['time'] for k in ('terminal', 'idle'))) <= required['persisted']['time']` |
| `s0_evidence.py` | 113 | `required['persisted']['time'] == timestamp(status['updated_at'])` |
| `s0_evidence.py` | 114 | `status['updated_at'] <= timestamp(status['observed_at']) == chat['status_time'] <= end` |
| `s0_evidence.py` | 110 | `status['fresh'] is True` |
| `s0_evidence.py` | 146 | `abs(native['started_at'] - required['started']['time']) < 1` |
| `s0_evidence.py` | 140 | `start - 1 < timestamp(row['started_at']) <= end` |
| `s0_handoff_evidence.py` | 211 | `required[2]['dispatch']['time'] <= when <= required[2]['started']['time']` |
| `s0_handoff_evidence.py` | 212 | `when <= request['time'] <= required[2]['terminal']['time']` |
| `s0_handoff_evidence.py` | 146 | `row['intent_committed']['time'] <= row['dispatch']['time'] <= row['started']['time']` |
| `s0_handoff_evidence.py` | 181 | `timestamp(row['started_at']) == required[index]['started']['time']` |
| `s0_handoff_evidence.py` | 147 | `row['started']['time'] <= row['terminal']['time']` |
| `s0_handoff_evidence.py` | 148 | `row['started']['time'] <= row['idle']['time']` |
| `s0_handoff_evidence.py` | 151 | `max((required[-1][k]['time'] for k in ('terminal', 'idle'))) <= row['dispatch']['time']` |
| `s0_handoff_evidence.py` | 250 | `timestamp(submission['validated_at']) <= timestamp(submission['claim_enter']) < timestamp(submission['claim_exit'])` |
| `s0_handoff_runtime.py` | 374 | `time.monotonic() < deadline` |
| `s0_handoff_runtime.py` | 402 | `time.monotonic() < deadline` |
| `s0_handoff_service.py` | 161 | `type(now) in (float, int)` |
| `s0_handoff_service.py` | 440 | `type(event['time']) in (int, float)` |
| `s0_setup.py` | 104 | `type(now) not in (int, float)` |
| `s0_setup.py` | 122 | `claims.get('nbf', self.now()) > self.now()` |
| `s0_setup.py` | 250 | `evidence['deadline'] <= self.now()` |
| `s0_setup.py` | 177 | `old['deadline'] <= now` |
| `s0_setup.py` | 208 | `item['deadline'] <= now` |
| `s0_setup.py` | 242 | `credential[1] <= self.now()` |
| `s0_setup.py` | 243 | `evidence['deadline'] <= self.now()` |
| `s0_setup.py` | 247 | `evidence['deadline'] <= self.now()` |
| `s0_setup.py` | 146 | `old[1] <= now` |
| `s0_workos.py` | 141 | `type(current['exp']) not in (int, float)` |
| `s0_workos.py` | 142 | `current['exp'] <= self.clock()` |
| `tests/dev_llm142/support.py` | 54 | `self.call('/v1/daemons/heartbeat', {'daemon': SCOPE['daemon']})['status'] == 200` |
| `tests/dev_llm142/test_corrections.py` | 153 | `path == '/v1/daemons/heartbeat'` |
| `tests/dev_llm142/test_corrections.py` | 151 | `h.now == 100` |
| `tests/dev_llm142/test_corrections.py` | 144 | `h.now >= deadline` |
| `tests/dev_llm142/test_corrections.py` | 156 | `h.now == fail_at` |
| `tests/dev_llm142/test_corrections.py` | 160 | `h.now == fail_at` |
| `tests/dev_llm142/test_workos.py` | 139 | `field == 'exp'` |
| `tests/qa_llm143/test_evidence.py` | 101 | `k != 'requested_at'` |

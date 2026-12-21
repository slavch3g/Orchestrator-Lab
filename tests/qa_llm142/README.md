# Independent control-path acceptance checks

QA1 owns this directory. DEV owns the application, daemon, implementation tests,
test adapter and CI. Request QA1 correction for a demonstrated defect here;
never edit or weaken this suite to make an implementation pass. QA2 derives and
records its own expectations from the approved specification and amendments
before inspecting this directory. These tests are synthetic offline challenges;
they do not establish an OAuth, ChatGPT, Railway or Codex integration result.

## Run

Use Python 3.12, psycopg 3 and a separately authorized disposable local PostgreSQL database
named `s0_qa`. Set `S0_QA_DISPOSABLE=1` and `S0_QA_DATABASE_URL` through the test
environment. Only localhost, 127.0.0.1 or the isolated CI service `postgres` is
accepted. Use test-only credentials; never use a real control-plane database.
Each test creates a random PostgreSQL schema namespace and drops only that schema.
Do not print connection strings or upload private test output.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.12 -B -m unittest discover -s tests/qa_llm142 -v
```

Fixture checks can run without candidate code or PostgreSQL:

```sh
PYTHONPATH=tests/qa_llm142 python3.12 -B -m unittest test_evidence.FixtureChecks -v
```

Absent implementation, unavailable PostgreSQL, skipped tests or a missing DSN
are failures, never passes. The initial QA commit can be red before DEV supplies
the implementation. DEV must add a disposable PostgreSQL service and all required
dependencies to its CI workflow, run these checks and the inherited suites on
the exact candidate/base, and verify both push and PR evidence before REV.
QA1's initial assignment does not publish or edit CI. No live credentials or
network control calls belong in CI. This directory contains no run report.

## Application test seam

DEV supplies `s0_control` (or its DEV-owned adapter exporting this interface).
The seam below is an executable test contract, not a new approved public API or
required wire serialization. An adapter must delegate to the production service,
authorization, database transactions, daemon and assessor. A test-specific fake,
in-memory database, SQLite substitute, process-local lock standing in for atomic
PostgreSQL acceptance, or hardcoded passing assessor cannot qualify.

`open_trial(database_url, namespace, clock, dispatch, verify_oauth, daemon_token,
scope)` opens an isolated PostgreSQL-backed service and its outbound REST daemon
adapter. Reopening the same namespace preserves records and uses independent
database connections. `clock()` supplies deterministic server time. The only
synthetic runtime is `dispatch(command)`, called by the daemon after a successful
claim. Its result has a thread, turn, terminal state, challenge response, observed
settings, usage and duration. This callback records offline starts only.
No app-server process or real turn is started by these tests.

The injected OAuth verifier returns signature-verified synthetic claims or
raises on an invalid token. The production authorization path still enforces
issuer, audience, allowlisted founder, scopes, validity, role and consent. The
live gateway must perform actual token/signature/TLS verification; this seam
does not prove those transport properties. The dedicated daemon service token
cannot grant founder authority. Real agent credential validation is in the
separate handoff trial, while this suite checks a controlled wrong-role fixture.

The object exposes:

- `request(method, path, json, bearer, tls=True)` returns `status` and a JSON
  `body`. Logical `/mcp/start_dt` receives `{key, payload}` and returns
  `{command, state}`. `/mcp/get_status` receives `{command}` and returns the
  persisted command, state, result, sanitized `events`, `updated_at`, `observed_at` and `fresh`.
  The result preserves sanitized output, thread/turn and available metrics.
- The approved narrow REST operations are heartbeat, pending, accept, result
  and events. Heartbeat binds `daemon`; pending returns `commands`; accept
  returns `accepted: true` exactly once. Replays return existing state or refusal
  with `accepted: false`/absent. Result registration enforces claim ownership and
  terminal immutability. Failed authorization must not create another effect.
- `poll_once(deliveries=None)` runs one production daemon polling iteration.
  A supplied list injects duplicate delivery of existing command IDs through the
  same acceptance/dispatch path. It must not bypass authentication or ownership.
  Normal polling remains outbound REST, with no direct daemon database access.
- `defaults` contains poll 2, heartbeat 15, offline 45 and pending expiry 45
  seconds. Expiry applies before acceptance only, never to Running commands.
- `revoke_consent(reference)` is a controlled fixture using the production
  revocation path; it does not grant real account-changing authority.
- `close(drop=False)` releases that client's resources and preserves records.
  `close(drop=True)` additionally drops only its disposable test namespace.
- `UncertainDispatch` is the optional explicit uncertain-outcome error. The
  daemon can record/hold an error instead. It must never retry a potentially
  started turn automatically, including after renewed health or redelivery.
- `sanitize_event(event)` applies production redaction before transmission or
  persistence, including nested credentials, private paths, raw prompts and
  private reasoning. Preserve useful sanitized output and available metrics.

Concurrent creation and acceptance tests use sixteen requests across two opened
application clients. REV must trace actual transaction/uniqueness logic on
disposable PostgreSQL. Reopened persisted results must suppress another effect.
Do not call a serialized in-memory simulation proof of atomic acceptance.
The suite also reads the isolated schema directly with an independent psycopg
connection to verify real persistence and that raw secret canaries never reach
stored rows. This test observer has database access; the daemon still must not.

## Evidence assessor seam

`assess_trial(record, read_inventory, read_history)` returns `{verdict, starts,
settings, usage, duration}`. Verdict is PASS for a complete consistent synthetic
control and HOLD for missing/conflicting mandatory evidence. This assessor PASS
is only an offline oracle result. It cannot grant live acceptance or authority.

Fixtures document the normalized record: one authorization, Pending, one claim,
one dispatch, one native start, matching terminal and idle, persisted result and
ChatGPT OAuth readback. Every event retains source, severity, type/category,
UTC time, ID, applicable correlation and payload. The status carries the same
challenge, command and attempt, result timestamp and observed freshness. Receipt,
heartbeat, an acknowledgment or dispatch without independent execution cannot
pass. Each negative requires observed zero, never unknown treated as zero.

`read_inventory(phase, cursor)` returns `{threads, next_cursor}` and
`read_history(phase, thread, cursor)` returns `{turns, next_cursor}`. Both are
independent app-server observations, not reconstructed from dispatch callbacks.
Fully consume each page, detect cursor loops and conflicting duplicate rows,
retain prior history, and reconcile all discovered trial threads. Count unique
thread/turn pairs with actual start evidence, including unexpected starts.
Duplicate notifications count once; contradictory duplicates hold.

Before dispatch, inventory all existing threads in the isolated trial scope and
snapshot all their materialized histories. After the prescribed real turn,
fully inventory again and read the union, including newly materialized threads.
The absence of a new ID from a verified complete prior inventory is the evidence
of its absence; do not read an unmaterialized new thread, assume an empty history
or send a dummy start. A newly discovered old timestamp, disappeared thread,
lost prior turn or extra actual start holds. LLM-141's first-history amendment
does not transfer to this issue.

The live inventory must include all runtime source kinds, archived states and
attached trial threads. Explicitly include noninteractive/app-server sources;
the native thread/list default covers interactive sources only. Keep the scope
isolated, account for attached threads hidden from ordinary lists, page fully and
cross-check the dispatch thread registry. Missing visibility or incomplete scope
is HOLD. This is a feasible evidence plan from the installed schema; only QA2's
authorized independent live reconciliation establishes that it works in a run.

Unavailable runtime-resolved model/effort remain null under the approved settings
waiver. Supported pairs, explicit high requests, reported settings and unresolved
reroutes remain mandatory. The usage/duration waiver was for LLM-141 only:
retain observed values, disclose genuinely unavailable values as unknown, never
infer per-turn metrics from quota or thread totals, and do not discard supplied
runtime usage. Error/capture gaps, interventions and conflicting evidence hold.

## Live acceptance checklist for fresh QA2

Use the current issue and approved amendments as the authority, not this checklist
alone. Read current main MVP Q20, PLAN §9, QA/DT contracts and the issue comments.
Require the same explicit retrieval and compliance in each further delegation.
Never invent labels. Use one phase maximum and general In progress if uncertain.

1. Verify the prerequisite PASS, compatible adapter/runtime, exact candidate and
   approved tested base, all required CI, included allowance and unused prescribed
   live-run allowance. Keep the reviewed and final SHAs distinct. Record expected
   outcomes before inspecting the suite. Preserve prior HOLDs and counters.
2. Reuse founder-confirmed MCP entitlement; do not redo setup checks. Obtain each
   separately required infrastructure, deployment, endpoint/callback, test-secret,
   OAuth-provider and live scenario authorization before its action. One HTTPS
   app plus private PostgreSQL only. No dashboard, worker, broker, direct daemon
   database access, production migration or offline queue. Keep shutdown,
   revocation and sanitized evidence retention plans.
3. Before the measured window, independently capture complete existing trial
   inventory/history and source configuration. Park outer delivery roles during
   the probe. No manual dispatch, role prompting, copied handoff or recovery
   inside the window. Record prescribed founder commands and predefined stimuli;
   unplanned assistance invalidates the case.
4. **142.1:** intended founder uses ChatGPT OAuth start_dt once with a unique key,
   approved harmless read fixture and challenge. Trace the binding to issue, repo,
   target, permissions, consent, daemon and expiry. Observe Pending → Running
   through one atomic daemon claim, one real QA high request, native start,
   matching completed result and idle, then Succeeded. ChatGPT get_status must
   retrieve the same persisted challenge/output, command/attempt, timestamp and
   freshness. Independently page post-run inventory/history. Exactly one total
   positive start; no missing source or unexpected thread/turn.
5. **142.2:** controlled same-key replay and duplicate delivery return the existing
   state without another effect. Changed payload conflicts. Missing/revoked
   consent, missing daemon credential, wrong role, issuer, audience, scopes,
   expiry, identity or scope binding is denied. A daemon cannot create founder
   authority. Require zero starts from every negative and inspect PostgreSQL
   atomic acceptance separately from the live callback evidence.
6. **142.3:** withhold acceptance of a separate Pending command through 45-second
   expiry; establish offline refusal at the approved 45-second threshold, then
   restore health. Require Expired and zero late starts. Poll 2 seconds, heartbeat
   15 seconds. Never expire Running work, replay an expired command, or treat
   renewed connectivity as authority for more role starts.
7. Compare actual ChatGPT interaction, service audit, daemon receipt and independent
   history with private correlation. Retain source IDs, UTC order, workflow and
   config/revision, authorization, DT/attempt/role/assignment/session/thread/turn,
   command and key, expected/actual results, counters and interventions. Verify
   sanitized events reached private PostgreSQL over REST; in-memory capture is
   insufficient. Test secrets, raw prompts, reasoning and private paths must
   never reach persistence or public artifacts. Preserve available useful output,
   reported metrics and unknowns. No file tailing or telemetry replay.
8. Classify blockers by impact. Required behavior, authorization/privacy gates,
   false-pass risks and missing mandatory evidence block. Group low-impact
   advisory notes for joint founder review; no automatic S5 deferral. Corrections
   go to the proper owner, one role at a time, with cumulative uncapped S0 route
   counts. No automatic retry or extra live run on an unchanged head. On pass,
   require final exact-pair CI and the prescribed founder approval gate; never
   merge or launch a successor from this checklist.

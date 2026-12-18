# LLM-141 independent QA contract

QA owns this directory. DEV may read/run it and must request QA correction through
the authorized DEV→QA route if a test is defective. No application implementation,
app-server adapter, live wait action, workflow, service or protocol replacement is
included. Synthetic records are input data, not evidence that a runtime works.

Applied amendment: the founder-approved telemetry waiver recorded on LLM-141
defers independent per-turn runtime model/effort proof to LLM-145 (M2 / S5 —
Post-MVP). Missing either or both runtime fields alone is non-blocking for S0
and MVP acceptance. Preserve each unavailable value as unknown (None), separately
for each turn and observation source; never fill it from a request, catalog,
thread configuration, another source or self-report. Actual execution settings
then remain unverified, and silent substitution may go undetected. The waiver
preserves every other acceptance criterion and review gate.

## Offline commands and candidate seam

From the repository root, using only Python's standard library:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/qa_llm141 -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/qa_llm141 -p test_contract.py -k FixtureChecks -v
```

DEV supplies an importable production module `s0_contract` with three callables.
It must use these same guard, assessment and capture paths in the eventual client;
a separate implementation that exists only to pass tests is unacceptable. The
module must be safe to import offline. Other implementation structure is DEV's
choice. These normalized Python records are a minimal observable test interface,
not an assertion about installed JSON-RPC method or field spellings.

* `guarded_start(facts, read_models, role_pairs, request, dispatch) -> bool`:
  validate version, installed schema SHA-256 (UTF-8 schema text), required logical
  operations, ChatGPT account mode, complete paginated catalog and every exact
  planned role pair before invoking `dispatch(request)` once. Unsupported,
  incomplete, looping or contradictory input returns False without dispatch.
  `read_models(cursor)` returns `{models: [{id, efforts}], next_cursor}`;
  None starts/ends pagination. No missing effort default or model substitution.
  The fixture dispatch callback records a synthetic actual start independently of
  the guard return. Only the later live history check proves zero real starts.
* `assess_run(record, read_history) -> {verdict, starts, usage, settings}`: assess the
  transcript with independent before/after paged history on every trial thread.
  `read_history(phase, thread, cursor)` returns `{turns, next_cursor}` using
  phase `before` or `after`. History rows and event shapes appear in fixtures.py.
  `starts` is the unique list of **new actual** `[thread, turn]` pairs, excluding
  preexisting history. PASS requires exactly the expected two starts and matching
  dispatches, explicit model/effort requests on both turns and terminals, with
  no reported settings mismatch or unresolved reroute. `settings` retains each
  event/history observation's thread, turn, source, model and effort, with
  unavailable runtime values None. Null or absent runtime model/effort alone
  cannot cause HOLD. HOLD still covers missing mandatory or contradictory
  evidence, reported mismatches, false provenance, extra starts/requests, false
  stops or intervention. A natural second completion before active interruption
  is INCONCLUSIVE. Unknown usage remains None.
* `capture_event(event, sink)`: sanitize recursively before the very first
  persistence/export callback, including ordinary output and error paths. Exclude
  secrets, raw prompt/reasoning and private paths while preserving the safe marker
  and correlation. A sink error may propagate safely or be handled safely;
  never retry, export the raw original or include sensitive values in diagnostics.
  The eventual client must use this boundary for every sink, including errors.

Schema fixtures deliberately say `synthetic`; they cannot certify the installed
schema. Event IDs deduplicate repeated delivery; thread/turn pairs count real
starts. Conflicting reuse of an event ID holds. Repeat notifications with a new
notification ID do not create an additional actual start. Repeated dispatch
requests remain visible even if they reuse an existing turn ID. No candidate
verdict is used to generate expected results. Positive records are independently
specified; negative cases alter a requirement and assert refusal/hold explicitly.

## Readiness findings and fixture decision

Verify the authorized repository, target, branch and exact base before tracked
writes. Implementation or CI may be absent at an initial readiness baseline;
assess this against approved scope rather than assuming a specification defect.
Check scope, role permissions, fresh assignments, per-direction counters,
evidence and settlement criteria. Actual schema, independent history, supported
pairs, explicit requests, read-only reference retrieval, interruption and release
remain feasibility questions for the separately authorized trial. Failure to
observe a required capability must hold that trial.

The unchanged README at blob `b99da8c523aecabdee6d5f050d5c31c98286cea0`
is suitable. Its header and Markdown separator are unambiguous and excluded from
inventory count; two ordered data rows have distinct identifiers and quantities.
The count is 2 and QA's expected second identifier is `Cobalt spool` (not quantity
7). Pin the blob and verify it before any trial. Supply the probe only reference
locations and the task, never this oracle, the expected identifier, or these test
files. Role, issue and fixture read evidence must come from authorized tool
observations; a model claiming it read them is insufficient. No README edit.

Before authorized work, verify the approved model/reasoning pair, installed
executable version and schema, account mode and authorized usage without
collecting identity details or credentials. Attribute operator-supplied claims
separately from independent observations. Distinguish selected/requested
settings, thread configuration and per-turn runtime evidence. Never claim
backend inference attestation. Recheck under the current approved criteria
before each separately authorized trial.

Advisory: the normalized interface tests are broad but cannot prove authentic
origin, fresh randomness, complete raw-to-normalized mapping, absent unobserved
threads, or absence of bypass sinks. REV must inspect those paths and QA must use
independent live evidence. The fixture's safe marker is deterministic only for
offline assertions; the future driver must generate a fresh random marker.
The CI runner decision is already recorded: standard GitHub-hosted Ubuntu,
credential-free `s0-contract`, included allowance. No workflow or CI run here.

## Later live checklist — do not run during readiness

Before a future measured window, obtain separate founder trial authorization,
park outer sessions, verify the revision, installed executable, allowance, exact
schema and permissions. Record operator setup separately. Retain one persistent
probe thread/session, distinct from outer QA, with a fresh assignment for each
activation. No manual role prompting, dispatch, marker copying, relay or
recovery inside the window; prescribed test stimuli only. Record every attempt
and intervention. An assisted demonstration is invalid.

1. **141.1:** record actual executable version and installed schema fingerprint,
   schema-supported initialization/start/resume/interrupt/history/release
   mapping and available event/settings fields. Observe ChatGPT mode without
   identity. Fully page model/list; verify QA high and DEV/REV/PLAN medium for
   exact gpt-6.1-sol. Inspect no silent fallback. Exercise unsupported guard and
   compare both outbound start requests and independent new history: each zero.
   Unsupported capability or missing explicit request settings holds; never substitute.
2. **141.2:** establish independent paged before history on **all** trial threads,
   then automatically supply approved read-only references and a fresh random
   marker to one persistent QA probe thread, explicitly gpt-6.1-sol/high.
   Observe tool reads of assigned issue, role and pinned fixture, count 2, one
   actual start, recorded explicit outgoing gpt-6.1-sol/high request, completion
   and idle. Keep any reported runtime model/effort separate; each unavailable
   field is unknown and non-blocking. A picker, request value, default, thread
   configuration or self-report cannot prove actual execution settings.
3. **141.3:** resume that same thread with fresh assignment and changed
   instruction; do not repeat the marker or disclose the second identifier.
   Observe prior marker and correct second identifier inside the harmless wait
   request, one additional actual start and another recorded explicit outgoing
   gpt-6.1-sol/high request. Preserve runtime unknowns without inference; hold on
   a reported mismatch or unresolved reroute. Interrupt
   **while active**; observe matching interrupted terminal, settled action and
   no active turn before logical closure and supported release with retained
   history. RPC acknowledgement alone fails. Early natural finish is
   inconclusive. Confirm no next start or automatic recovery.
4. **141.4:** independently page after history on every trial thread. Compare
   before/after delta against outbound dispatch requests, actual started events
   and terminals, keyed by thread/turn; retain duplicates and unexpected starts
   as evidence before deduplication. Reconcile wrong assignment/thread,
   contradictory terminal/settings, reroutes, missing events and unobserved
   history. Inspect the raw schema-to-normalized mapping without publishing raw
   sensitive material. Verify both outgoing model/effort requests against the
   approved pair. Missing mandatory or conflicting evidence holds; unavailable
   per-turn runtime model/effort alone does not. Keep unknowns source-attributed
   and disclose unverified execution settings. Exercise synthetic
   secret canary through normal and error paths; verify each actual sink is
   sanitized before persistence/export and safe marker survives. Inspect sink
   failures for no raw fallback or retries. Unknown usage stays unknown; state
   the strongest observed settings layer without backend attestation claims.

Preserve sanitized event IDs, UTC ordering, source attribution, version/schema,
revision, authorization reference, DT/attempt/session/assignment/thread/turn and
applicable command IDs, requested/resolved settings, output, errors, duration,
usage and counters. Do not invent unavailable IDs or values. Event normalization
must preserve original evidence references; never persist raw prompts, reasoning,
credentials, identities or private paths. Retain safe history/evidence through
MVP. LLM-144 owns the amended consolidated verdict matrix: missing mandatory proof holds, bounded
mapping defects may be corrected within authorization, fundamental gaps go to
founder; extra starts, exposure or false stop immediately stop progression.
Local interruption does not satisfy LLM-144's integrated stop requirement.

Readiness PASS_WITH_NOTES may hand committed local tests to DEV only **awaiting
separate founder authorization**. It proves no live feasibility. No hosted
registration exists for this operator handoff; do not simulate authentication.
Reporting remains separate. Do not start DEV/PLAN from this file or from a
tracker label/comment.

## Correction ownership and gates

Compare an addressed test-defect request with the approved criteria and
amendments. QA1 alone repairs the independent suite and checklist. Under the
telemetry waiver, cover missing model, effort or both as null and absent keys
on either or both turns and event/history sources. Preserve each unknown
without inference. Keep reported-mismatch, false-provenance, unresolved-reroute,
explicit-request, supported-pair, independent-history, count, resume,
interruption, settlement, release and redaction checks.

Preserve per-direction counters across resumption and workflow changes. A local
repair, rerun or reassessment consumes no additional cross-role cycle. Charge a
new cross-role request only on recorded acceptance; never infer a reset from
an example or a workflow revision.

Only separately authorized operations may run. Local offline results do not
establish required CI or live feasibility. Complete exact candidate/base CI and
the single-ready-PR gate before the applicable review transition. If permission
or evidence is missing, follow current waiting-phase and handoff rules and
stop. Never claim a green transition while a required check remains pending,
or activate another role from this document.

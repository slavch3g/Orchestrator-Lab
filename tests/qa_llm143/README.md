# Independent authenticated handoff acceptance checks

QA1 owns this directory. DEV owns the application, its adapter, implementation
tests and CI. Request QA1 correction for a demonstrated test defect; never edit
or weaken this suite to make a candidate pass. QA2 must derive and record its
own expectations from the approved specification and amendments before reading
this directory. Delivery QA1/QA2 are separate from the QA and PLAN probe actors.

These are synthetic offline challenges, with no live Linear, Railway, OAuth or
app-server calls. A synthetic PASS does not establish integration acceptance,
real contention or real runtime starts. This README is reusable; actual run
identities, receipts, timestamps, revisions and findings belong in private records.

## Run and interpret

From the repository root, with the pinned S0 dependencies and Python 3.12:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.12 -B -m unittest discover -s tests/qa_llm143 -v
```

For application tests, separately authorize a disposable PostgreSQL database
named `s0_qa`, set `S0_QA_DISPOSABLE=1` and supply `S0_QA_DATABASE_URL` through the
private test environment. Only localhost, 127.0.0.1 and the isolated CI service
`postgres` are accepted. Each test creates and drops only its random `qa143_`
schema. Never use a real control-plane database or print credentials. CI requires
actual PostgreSQL, independent clients and production transaction/authorization
paths; SQLite, process-local locks and test-specific fake services do not qualify.

The fixture checks and inherited production redaction check need no candidate
handoff module, database or extra dependency:

```sh
PYTHONPATH=tests/qa_llm143 python3.12 -B -m unittest test_evidence.FixtureChecks test_handoff.RedactionChecks -v
```

Missing implementation, missing PostgreSQL, errors and skipped tests are not a
green gate. Initial QA tests may be red before DEV supplies the implementation.
DEV must run every new and inherited suite, tooling checks and exact head/base
CI gates before the single ready PR reaches REV. QA1's initial local assignment
does not publish, edit CI, create a Linear fixture or start another role.

## DEV-owned test seam

`s0_handoff` exports the interface below, directly or through a DEV-owned adapter.
This is an executable test seam, not a founder-approved public API or prescribed
wire encoding. The adapter must translate these synthetic boundary inputs into
the actual service, assignment credentials, PostgreSQL claims, durable intents,
daemon routing and evidence assessor. It may translate representations; it may
not implement a second fake engine, fabricate observations or bypass security.

`open_trial(database_url, namespace, scope, clock, dispatch, read_comment,
founder_token, daemon_token)` opens an isolated persisted trial. Reopening its
namespace uses independent database connections and preserves state. `scope`
separates the synthetic delivery issue from the fixture issue where probe
comments occur; binds DT, attempt, workflow, repository and target; supplies the
initial fixture revision, model and role efforts. The synthetic `COUNTERS` view
keeps the probe's QA>PLAN distinct from all six outer delivery directions; only
the probe counter changes. `clock()` returns deterministic server time.

`read_comment(id)` returns synthetic Linear data: ID, fixture issue, author, exact
UTF-8 body and decoded payload. The body contains a sender prefix, newline and
JSON payload. The production parser must bind the body itself; the payload field
is only an adapter convenience and cannot override inconsistent body bytes.
`dispatch(intent)` records an offline attempt to launch and returns a synthetic
thread/turn receipt. It never starts Codex. The intent carries role, assignment,
retained thread or null for a new thread, resume flag, explicit model/effort and
winning evidence.

The returned object exposes these production-boundary operations:

- `start(key, bearer)` represents founder-authorized entry. Only the founder
  credential can create it. Returns `accepted` and a refusal `reason` when denied.
- `scoped_credential(assignment)` is a trusted fixture/runtime-helper accessor
  for that assignment's previously issued credential. It is not a public agent
  endpoint or permission to retrieve another real role's credential. It can
  retrieve an already retired test token to challenge replay. The real helper
  supplies credentials outside prompts and evidence. `revoke_credential(id)`
  invokes the real revocation path under the trusted test setup authority.
- `register(comment_id, sha256, bearer)` applies real session authentication and
  permitted-outcome checks. Returns `registered`, exact body `digest` and durable
  receipt, or refusal with `reason`. Registration cannot itself launch work.
- `claim(comment_id, bearer, before_claim=None)` authenticates the daemon,
  rereads the actual comment, compares registration and current assignment,
  then atomically claims the permitted transition. Returns `accepted` and the
  winner or a refusal `reason`. Invalid/stale inputs are audited without effects;
  a previously registered required body that becomes unverifiable must hold.
- `before_claim(state)` is optional test instrumentation immediately after
  full individual validation and immediately before the conditional transaction,
  with assignment, workflow-state version and comment ID. It changes no state.
  The race test blocks both independent clients there before either can claim.
  Calling it after a process lock or after the claim cannot pass this test.
- `dispatch_ready(bearer)` executes the production daemon's ready-intent path.
  Commit the winning outcome, transition, counter change, next assignment and
  uniquely identified launch intent in one PostgreSQL transaction before dispatch.
  Sender matching terminal and idle settlement must precede recipient launch.
  Multiple clients and redelivery must not dispatch the same intent twice.
- `settle(assignment, terminal, idle, bearer)` is a synthetic injection at the
  real daemon receipt boundary; bind the actual assignment/turn. It is not an
  agent-supplied claim of successful execution. Partial settlement cannot launch
  the recipient. The final QA PASS ends the probe with no additional assignment.
- `snapshot()` returns `active`, `version`, `counters`, `transitions`,
  `launch_intents`, `fixture_revision`, `held`, plus audit/receipt records.
  Active assignment has assignment/session/role/thread/turn; each launch intent
  has ID/role/resume/winner. These are canonical logical views of persisted
  state, not substitutes for the suite's independent PostgreSQL inspection.
- `close(drop=False)` releases the client; `drop=True` additionally drops only
  the test namespace. It never cleans real issue branches, services or records.

The new fixture revision in a valid PLAN return is a synthetic authorized
fixture-read boundary input. Production must verify the actual fixture delta,
new specification digest, time/XYZ/permission reassessment and subsequent QA
rule check. Tests cannot establish those live observations.

## Evidence assessor contract

`assess_handoff(record, read_inventory, read_history)` returns `verdict` (PASS or
HOLD), unique actual `starts`, `qa_resumes`, per-activation `usage` and `duration`.
Catch malformed/missing/conflicting evidence as HOLD. Do not equate reported
booleans with authenticated proof or use expected counters as observed values.

`qa143_data.py` documents the normalized synthetic sources. Bind comment body,
intended body, real readbacks, digest, persisted registration receipt, transactional
winner and durable intent. Reconcile intent/dispatch/native-start/terminal/idle
events and independent history for each activation. Require QA A1 on Q → PLAN
A2 on P → QA A3 on Q, distinct Q/P, assignments and turns, two recipient launches,
one resume, one QA→PLAN increment, every other counter unchanged and no fourth
start. The final rule revision/check and all reassessments remain mandatory.

Contested evidence uses a distinct attempt. Require two independently valid,
registered comments with distinct IDs/digests at the same A2/version before either
claim; overlapping claim windows; one winner, one durable A3 intent and one real
A3 turn. Validate both actual payloads and receipts. Duplicate delivery of one
comment, sequential requests or a loser rejected before reaching the common
pre-claim state do not prove contention. Retain the harmless replay observation.

The synthetic losing submission supplies its own persisted receipt, with a
distinct ID and matching comment, returned-body digest, A2 and common starting
version. The winner keeps its existing handoff receipt source. Flags alone,
missing or foreign sources, reused receipt IDs, unpersisted registrations and a
receipt contradicting the common starting version must HOLD. Production must
persist and export both registrations; synthetic receipt data cannot prove that
the corresponding live operations happened.

The positive A3 record also needs a persisted intent digest and exactly one
runtime request observation. `a3_execution_inputs` separately declares synthetic
outgoing `turn/start` parameters and a native response before constructing the
handoff report. The exported request reference, canonical request digest,
explicit settings, thread and returned turn come from that source. Native history
keeps its actual fields; do not invent winning-comment fields in it. The request
URL/body digest and durable winner must agree in clean and contested cases,
including when submission order changes. Captured input is exercised through a
fake transport and the production request extractor, without DEV fixture helpers.

Every assessor challenge first establishes PASS for both complete positive
controls, preventing missing request proof from masking the intended negative.
Missing proof, a losing URL/reference, substituted intent, conflicting native
settings or identity/order, and an additional distinct request must HOLD.
Identical request notifications count once. Synthetic input supports these offline
checks only; real outgoing capture and independent native history remain required
for separately authorized live acceptance.

`read_inventory(phase, cursor)` returns threads and next_cursor;
`read_history(phase, thread, cursor)` returns turns and next_cursor. Both are
independent observer sources, not reconstructed from dispatch callbacks. Fully
page before/after inventories and the union of discovered histories, including
all source kinds, both archive states and recursively attached threads. Cross-check
the dispatch registry. Verify absence through complete prior inventory; do not
read an unmaterialized new thread or manufacture an empty history. Preserve old
turns and detect disappearances, extra/orphan starts, cursor loops, conflicting
duplicates and capture gaps. Identical notifications/history rows count once.

Each negative window needs observed zero starts, transitions and counter changes,
with durable rejection reasons. Unknown is never zero. Preserve supplied usage
and duration, separately per activation; genuinely unavailable values stay null.
The LLM-141 runtime-fields waiver permits absent resolved model/effort only:
supported explicit requests and reported discrepancies remain mandatory. No
LLM-141 history/usage exception, LLM-142 clock exception or deferred LLM-160 time
policy transfers. Never change timestamps or call an unverifiable result PASS.

## Later live checklist for fresh QA2

Use the approved issue and amendments as authority. Retrieve, verify and comply
with the latest founder-approved MVP Design Q20 and PLAN §9 on main, LLM-122/125/127,
the handoff amendment and all later approved amendments, including decision
recording. Explicitly require the same compliance in every further delegation.
Use one applicable existing Agent phase, general In progress if uncertain. Never
invent labels; read back every write. Preserve M2, S0, milestone and valid Planned.

1. Before opening this suite, record independent expectations. Verify predecessor
   acceptance/cleanup and compatibility, exact candidate/base, actual REV SHA,
   required fresh CI, one active role, included allowance and unused prescribed
   live-run allowance. Check all current decisions and prior attempts/HOLDs.
   QA2 takes Verifying; outbound handoff must first verify its waiting phase.
2. Obtain the specific founder authority for fixture creation, synthetic brief,
   fixture-only edits/messages, deployments and both clean/contested scenarios.
   Authorization for a local QA1 assignment supplies none of these. Verify the
   dedicated fixture's real milestone, approved labels and phase readbacks.
   Keep probe identities separate from delivery QA1/QA2 and all S0 work issues.
3. Before each measured run, independently inventory all trial runtime sources,
   archives and attached threads and read every materialized history page.
   Preserve complete private source records. Park outer delivery roles. The
   founder start and predefined stimuli are the only permitted manual inputs;
   manual dispatch, role prompting, copied handoffs or recovery invalidate a run.
4. **143.1 clean:** one ChatGPT OAuth founder start; QA A1 on Q identifies the
   approved harmless incomplete rule. QA updates/readbacks its permitted waiting
   state, posts/readbacks its real comment and registers its returned UTF-8 digest
   with its scoped credential. Re-read before transactional claim. Wait for A1
   terminal plus idle before PLAN A2 on P starts. PLAN changes only the bounded
   rule, records new digest, reassesses time/XYZ/permissions and returns verified
   evidence. QA A3 resumes Q with fresh assignment/instructions, independently
   checks the rule and ends PASS without another launch. Require Q≠P, three
   distinct assignments/turns, two recipient starts, one resume and no overlap.
5. **143.2 negatives:** on the separately authorized fresh attempt, preserve
   before/after counter and effect snapshots around registration/notification
   redelivery, stale authenticated A1 during A3, changed body/digest, wrong
   workflow/recipient, missing registration and inactive assignment. Prove the
   missing-registration gate closed before supplying the real matching receipt.
   Test revoked/foreign credentials, cross-assignment/attempt submission and
   agent attempts at founder-only actions. Shared author/prefix/thread alone
   is insufficient. Every refusal needs a reason and observed zero extra effects.
6. **143.3 contention:** stage two genuine valid A2→QA comments, different actual
   IDs/bodies/digests, with both registrations synchronized before claim. Preserve
   independent evidence that both passed full validation on the same starting
   assignment/version and overlapped at the transactional boundary. Require one
   winner, losing transaction, one committed A3 intent, one dispatch and one
   unique runtime turn bound to the winner. Replay after settlement must have
   zero effects. No second PLAN/QA session. Missing overlap/proof means HOLD.
7. Page independent after inventories/histories and reconcile all events,
   registration receipts, comment readbacks/hashes, claims, launch intents,
   counters and source IDs. Inspect possible old/new/attached orphan threads.
   Each run has exactly three real starts, one QA→PLAN increment and unchanged
   other counters. Compare final fixture revision/rule result to the approved
   brief. Do not infer native execution from receipt, dispatch or final text.
8. Retain useful sanitized output, settings/unknowns, usage/duration, all attempts,
   interventions and failures privately. Sanitize nested secrets, raw prompts,
   reasoning and paths before REST persistence; confirm sanitized PostgreSQL
   evidence and credential revocation. No file tailing or telemetry replay.
   Lost/uncertain acknowledgment holds without retry; LLM-144 owns that separate
   measured scenario. No extra live run follows from failure or CI rerun.
9. Classify blocking behavior, privacy/authentication gates, false-pass risks and
   missing mandatory proof. Route a classified defect to its owner, one role at
   a time, with cumulative uncapped S0 correction counts. Group advisory findings
   for founder review; no automatic S5 deferral. On final pass, preserve actual
   reviewed/final revisions, exact head/target/tested base and live/CI evidence;
   only QA2 may request the founder gate with In Review + Reviewed. Merge remains
   founder-only and separately authorized; changed head/base requires affected
   revalidation and renewed exact approval. Record approved decisions separately
   once on the responsible issue, verify them, post/read back the addressed
   outcome and stop. No successor activation follows from this checklist.

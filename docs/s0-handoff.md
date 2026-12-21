# S0 authenticated handoff slice

This slice implements only QA A1 → PLAN A2 → the retained QA thread A3. It reuses
the S0 OAuth gateway, consent and heartbeat checks, outbound TLS REST transport,
installed model guard and independent history observer. Imports perform no live
call or provisioning. Deterministic tests use synthetic Linear/native inputs and
disposable PostgreSQL; they do not prove live acceptance.

## Boundaries

`s0_handoff_service.py` persists the current assignment, scoped credential
digests, returned-comment digest/registration receipts, conditional transitions,
counters and durable launch intents in PostgreSQL. Independent validation uses
no attempt lock. The conditional transaction rechecks the exact assignment and
version, revocation, actual returned comment and fixture revision after taking
the lock. A unique transition per assignment and unique intent per recipient
assignment commit with the counter and next assignment. Only QA>PLAN changes.

Each dispatch consumes a durable one-sender reservation before calling the native
runtime. Both matching terminal completion and idle are required before the next
recipient can launch. An uncertain callback, receipt or transaction holds work;
its reservation is never reset automatically, including after process restart.
Final QA ends the probe without another assignment. Duplicate, stale and invalid
handoffs create sanitized rejection records without another transition or start.

`s0_handoff_daemon.py` and `s0_handoff_driver.py` have no database, repository,
project-file or tracker-write interface. They receive REST transport, a native
runtime callback and a read-only fixture comment feed. The driver uses the
inherited heartbeat worker while a turn is active. The service reuses the
control plane's consent/health locks in the same PostgreSQL transaction.

`s0_handoff_runtime.py` contains explicit host and actor adapters. The actor
requests supported model/effort pairs on each turn, retains only QA's thread,
captures native starts/terminal/idle/metrics and supplies the exact incoming
comment reference. Initial idle is distinct from settled idle even when the
native bytes match. It uses assignment-scoped dynamic tools, with no shell,
delegation or broad tracker tool. This is a behavioral role boundary; it is not
additional local sandbox isolation.

The actor's `ScopedHelper` owns fixture writes and uses a trusted private
credential accessor. The model never receives an assignment or Linear bearer.
The helper rechecks assignment/revocation/revision authorization before writes,
verifies status/label and comment readbacks, and registers the SHA-256 of exactly
the returned UTF-8 body. Credentials are bound to scope and assignment, stored
only as digests, and retired on transition or explicit revocation. No helper
credential retrieval endpoint exists. A shared Linear author grants no routing
authority. Linear and PostgreSQL are separate systems: uncertain writes hold;
there is no claim of an atomic transaction across them.

## Explicit later host wiring

Under separate live setup authority, construct the accepted `CommandService`
with the approved OAuth verifier and immutable consent scope. Use a fresh
namespace for each authorized trial attempt. Supply a dedicated helper key from
private configuration, separate from daemon and Linear credentials.

Create a fixed `LinearFixture` from the existing shared integration and verified
fixture ID, author, In Progress state ID and current phase-ID mapping. The
service receives its read-only methods; only the actor helper receives mutation
methods. Its JSON description contains `brief` and, after refinement,
`reassessment`. Private setup supplies the approved initial and corrected briefs
differing only in `tie_break`, plus the already approved time/XYZ/permissions.
Do not silently expand that authorization or create a fixture through this code.

`build_handoff_service` wraps that control service with the handoff routes.
Pass the wrapper to the existing `s0_gateway.create_gateway` with approved HTTPS
and authorization-server settings. The existing MCP `start_dt(key,payload)`
receives exactly the fixed scope fields: issue, DT, attempt, workflow, fixture,
repository, target and initial revision. It cannot change the approved scope.
`get_status` requires founder OAuth and the exact attempt command identifier.

The local host supplies the installed, separately authorized RPC and supported
account facts to `HandoffRuntime`, an empty isolated private runtime directory,
current reference readers and its scoped helper factory. The initial authority
includes an exact addressed Linear `initial_comment_url`; subsequent intents
reference the winning comment under the fixed `fixture_url`. Supply runtime
events over `/v1/handoffs/events`; sanitize before persistence, preserving useful
usage and duration without raw prompts, reasoning, paths or credentials.

Wire `HandoffRouter` to `HTTPSControl`, and its dispatch callback to the runtime.
Give `HandoffDriver` only that router/runtime boundary and the fixture's paged
read-only `comment_ids` callback. Capture independent before/after inventories
and fully paged histories through the existing `IndependentHistory` observer.
Runtime callbacks and dispatch receipts cannot substitute for that observer.

For the separately authorized contested attempt, permit exactly two PLAN helper
returns with distinct evidence and bodies. Stage both registrations before the
driver's two independent HTTPS claim clients run. A trusted host-only
`preclaim_observer` can synchronize the two fully validated A2/version checks;
never expose contention controls as request parameters. Preserve both validation
records and both registration receipts, the winning transaction/intent, one A3
dispatch/native turn and the harmless post-settlement replay. Missing overlap
or a missing losing receipt is HOLD, even when a `registered` flag is true.

The private operator must supply the actual approved references and configuration
under the separate scenario/fixture/deployment permissions. This module is not a
deployment or trial command. It launches nothing automatically from this checkout.

## Verification

With pinned requirements, Python 3.12 and explicitly disposable local `s0_qa`,
run independent `tests/qa_llm143`, DEV `tests/dev_llm143`, all inherited QA/DEV
suites, and both CI tooling suites in separate discovery processes. The existing
issue CI workflow discovers the new directories without a workflow change.

`assess_handoff` checks exact bodies/readbacks/receipts, assignments, transitions,
intents, complete independent history, no overlap or orphan starts, counters,
negative windows, race overlap and final rule/reassessment evidence. Unknown
metrics stay null. Only absent resolved runtime model/effort use the LLM-141
waiver; discrepancies and missing explicit supported requests still hold. No
clock or history exception transfers from LLM-142 or deferred LLM-160.

The initial QA1 contested source lacks the losing registration receipt while its
positive test expects PASS. DEV's stricter receipt checks reproduce that source
defect without modifying QA1's files. A green candidate requires QA1's correction
and all required exact-head/base CI gates. Live Linear, OAuth and native starts
remain mandatory for the later separately authorized QA2 acceptance.

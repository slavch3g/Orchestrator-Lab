# S0 control-path prototype

This slice implements the LLM-142 command path. It does not establish live
ChatGPT, OAuth-provider, Railway or Codex acceptance. Imports start no services,
create no runtime thread and grant no execution authority. The delivery branch
contains no deployment or infrastructure automation.

`s0_gateway.py` combines two FastMCP tools and the narrow REST interface in one
ASGI process. `s0_control.py` shares their authorization and PostgreSQL
transactions. `s0_daemon.py` polls through outbound HTTPS REST only; it has no
database, repository or tracker access. `s0_probe.py` reuses the accepted
stdio adapter and guard for one separately authorized harmless QA read.
`s0_evidence.py` reconciles observed service, daemon, runtime, ChatGPT and
independent history evidence. Synthetic assessor PASS is an offline result.

## Local verification

Use Python 3.12 and `requirements-s0.txt`. Initialize a dedicated disposable
PostgreSQL 17 cluster with UTF-8 encoding, listening only on loopback. Create
only a test database named `s0_qa`. Set `S0_QA_DATABASE_URL` and
`S0_QA_DISPOSABLE=1` in the private environment. Never print a real connection
string. Each test owns a random schema and drops only that schema. Shut down
the disposable cluster after verification; retain private evidence separately.

Run the independent and DEV directories in separate Python processes, keeping
their similarly named helper modules isolated:

```sh
python3.12 -B -m unittest discover -s tests/qa_llm142 -v
python3.12 -B -m unittest discover -s tests/dev_llm142 -v
python3.12 -B -m unittest discover -s tests/qa_llm141 -v
python3.12 -B -m unittest discover -s tests/dev_llm141 -v
python3.12 -B tools/test_check_publication.py
python3.12 -B tools/test_issue_ci.py
```

The service tests use real PostgreSQL, separate connections, concurrent claims,
concurrent duplicate delivery, reopen, lost claim/result acknowledgments,
revocation, expiry, claim ownership, immutable results and redaction. Gateway
tests use the real in-process ASGI/MCP protocol, with synthetic claims. Separate
JWT tests sign RSA tokens and verify signature, issuer, audience, expiry and
algorithm restrictions. These replace neither provider consent nor live TLS
proof. Only runtime callbacks and independent app-server observations are
synthetic. Missing PostgreSQL or skipped suites fail.

The reusable `s0-contract` job provisions an ephemeral PostgreSQL service,
installs pinned dependencies and runs inherited plus current QA/DEV suites.
Its push and PR gates verify the actual issue head and live approved target
before and after testing. The CI tooling simulations test Git/event behavior;
they do not simulate PostgreSQL success. Public CI retains sanitized totals,
not raw test diagnostics or runtime evidence.

## Transaction and failure contract

One schema binds an immutable approved scope and daemon. A unique request-key
digest preserves replay state and rejects changed payloads. Scope initialization
is serialized with a PostgreSQL advisory transaction lock. Every request locks
the consent row before health/command rows, making revocation and acceptance
linearizable across independent clients. No Python lock substitutes for storage.

Acceptance uses a conditional Pending-to-Running update with server time and
expiry. The service samples transition time after acquiring consent, daemon
and command locks, then rechecks health and the command/token deadline. A
lock-delayed expired claim commits Expired while refusing dispatch. A partial
unique index prevents two Running commands in the isolated
trial scope. Only the successful claimant receives its claim secret; storage
keeps its digest, and result registration requires it. A duplicate claim cannot
dispatch. A crash or lost claim response leaves Running, without a lease-based
retry. A terminal result is immutable. A lost result acknowledgment leaves the
stored result available to authenticated readback, without redispatch.

Poll, heartbeat, offline and pending-expiry defaults are 2, 15, 45 and 45
seconds. Command validity never exceeds the originating OAuth token's expiry.
Running work has no pending deadline. A transport/observation failure holds the
poller; reconnection grants no automatic continuation. The service persists
expiry even when a requested claim is refused. No offline queue or event replay
is implemented. A dispatch failure may have started work, so it records an
uncertain failure where possible and never retries.

During a synchronous active turn, a separate daemon thread sends only health
heartbeats, scheduled from the last successful heartbeat rather than turn start.
It never claims or dispatches work. Heartbeat failure holds subsequent work while
the current turn may settle; restored connectivity does not clear that hold.
Identical native start notifications use native thread/turn correlation for
deduplication in either RPC-response order. Conflicting starts still hold.

## Preparing the separately authorized live environment

The founder still selects/approves the OAuth provider, its registered client,
HTTPS endpoint/callback, test-secret injection, Railway resources, spend envelope
and each deployment. `build_approved_gateway` takes those supplied values; it
chooses no provider and changes no account. Remote OAuth discovery advertises
the supplied authorization server. The server verifies RS256 signatures using
that provider's HTTPS JWKS and requires exact issuer/audience, expiry, allowlisted
founder subject, founder role, operation scope, current consent and revocation.
Provider-specific claims must satisfy this explicit contract; an unsupported
mapping holds rather than inferring authority. A dedicated daemon credential
never acts as founder authority. Secrets remain outside role context and logs.

Serve the returned ASGI app using a single HTTPS application process and private
PostgreSQL. Configure the approved edge and ASGI server to trust only its known
proxy addresses. The app rejects non-HTTPS ASGI requests and never trusts a
caller-supplied forwarding header itself. All REST operations authenticate
explicitly, independently of FastMCP's transport middleware. No browser origin,
forwarded header or tool annotation authorizes an operation. Disable access/debug
logging that could expose tokens, bodies or private runtime evidence.

Configure the daemon with `HTTPSControl`, its dedicated token, daemon ID and
`Poller`. Its HTTPS client refuses redirects, verifies certificates and never
retries a side effect. For the real probe, supply a separately authorized
`StdioRPC`, accepted protocol/facts, a private isolated read-only working
directory, verified immutable issue/role/fixture contents and `ReadProbe`.
Wire `ReadProbe.emit` to `Poller.runtime_event`, then use that probe as the
poller's dispatch callback. Do not construct it with LLM-141-only authority.
Explicit gpt-6.1-sol/high and catalog checks remain mandatory. A settings waiver
preserves unknown runtime model/effort; it never waives a discrepancy or reroute.
Only turn-correlated usage `last` and native duration are retained; unknown
metrics remain null. Runtime output is reduced to the validated harmless count
and unique challenge. Stop/resume and the agent credential trial remain later
S0 slices.

## Independent live evidence

Fresh QA2 records expectations before inspecting the independent suite and
verifies unused live allowance, exact revisions, required CI and all scenario
permissions. Reuse founder-confirmed MCP entitlement; do not repeat setup checks.

Before dispatch, use a separate authorized read observer and
`IndependentHistory.capture('before')`. The trial scope must be isolated and
account for every attached root. The observer explicitly requests every accepted
source kind and both archive states, recursively lists attachments and pages
all materialized histories. After settlement, capture `after` and cross-check
the dispatch-thread registry. Missing visibility, lost prior history, incomplete
pages, conflicting duplicates or extra starts hold. Never read an unmaterialized
new thread, assume an empty prior history or issue a dummy start.

Build the normalized record from the actual source records, keeping raw and
derived provenance separate. Bind pre-dispatch service/daemon events to their
command/attempt/assignment/session; bind native events and final status to the
observed thread/turn too. Capture the intended account's actual ChatGPT OAuth
start/readback independently. Status readback must contain matching persisted
output and challenge, time and freshness. Preserve all available metrics and
negative-case observations. History timestamps have whole-second precision;
the assessor allows less than one second of quantization when comparing their
native start to the observed notification time. It does not waive history.

Only one positive actual start is allowed. Each controlled negative requires
observed zero additional starts. The 45-second pending-expiry case uses a
separate command with acceptance withheld; renewing health must not revive it.
Fixtures or an in-process MCP client cannot qualify as live ChatGPT evidence.
Uncertain/failed live work holds without an automatic retry. Keep runtime IDs,
raw observations, prompts, paths and source records private; use synthetic values
in tracked artifacts. Preserve sanitized PostgreSQL evidence before separately
authorized shutdown and credential revocation.

After the candidate passes push CI and required PR checks on the same head and
approved base, hand off to independent REV. Do not deploy, start a live probe,
merge or activate the successor from these operating notes.

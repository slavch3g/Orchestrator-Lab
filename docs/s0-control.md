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

WorkOS AuthKit staging is selected for this trial. Compatibility and the actual
ChatGPT registration remain unverified. `build_approved_gateway` requires explicit
WorkOS client configuration and a securely injected introspection credential;
missing configuration fails before storage initialization. It changes no account.
Separate endpoint/callback, secret, resource, spending and revision-specific
deployment permissions remain applicable. A reviewed or previously approved
deployment revision does not approve deploying a later correction.

WorkOS signs the authorization ID as `sid`, rather than the prototype's internal
`consent` field. Preserve the existing signed founder-role requirement; do not
invent a role or configure unsupported consent/revocation template inputs.
The [WorkOS claims contract](https://workos.com/docs/authkit/connect/token-claims)
and [introspection reference](https://workos.com/docs/reference/workos-connect/introspection)
govern the adapter. Signature, exact issuer/audience, founder subject, expiry and
signed operation scopes still qualify the token before current grant evidence.

Operator prerequisites, to verify separately before any live setup:

1. Establish the actual token client's registration and authentication method in
   the intended staging environment. Do not infer it from ChatGPT's name or from
   documentation examples. CIMD, DCR and predefined clients are possible under
   the [OpenAI OAuth contract](https://developers.openai.com/plugins/build/auth).
2. Select `WorkOSClientConfig(token_client_id=..., introspection_client_id=...,
   mode=...)`. `first_party_public` requires a verified public token client and
   a separate first-party introspecting application in that same environment.
   `own_confidential` requires the token client to introspect its own tokens,
   with equal client IDs and its own available client secret. Credentials from
   another first-party app cannot check confidential-client tokens. Unknown
   registration, unavailable own credentials or no supported combination means
   HOLD for a founder decision; do not change provider/client settings or weaken
   checks to force compatibility.
3. Bind `scope['client_id']` to that approved token client, `scope['founder']` to
   the exact approved subject and `scope['consent']` to the verified trial `sid`.
   Scope is immutable in its PostgreSQL namespace. Use a newly authorized
   disposable namespace if its scope changes; never overwrite existing evidence.
4. Supply `workos_clients`, `introspection_client_secret` and, optionally,
   `introspection_timeout` to `build_approved_gateway`. Discovery must use the
   exact configured issuer; JWKS must be its `/oauth2/jwks`. The server posts to
   that issuer's `/oauth2/introspection`, never to a location selected by token
   contents. The client secret stays in secure server configuration, outside
   PostgreSQL scope, prompts, tracked files and logs. No real values are supplied
   by these notes or tests.

Each check is one HTTPS form POST using the introspecting application's ID and
secret, the received access token and `token_type_hint=access_token`. It has no
redirects, retries or positive validity cache; the total deadline defaults to
three seconds (maximum five), and the response is capped at 32 KiB. Unknown or
invalid responses fail closed without exposing provider bodies or credentials.

Require `active: true` and access-token type. Introspection must match signed
issuer, audience, subject, token client, `sid`, token ID and expiry. Compare any
additional supplied role, scope, organization or issue-time evidence too. The
service derives its internal consent/revocation fields only after these checks;
missing evidence never defaults to active. Both `start_dt` and `get_status`
recheck current validity, including after the locked PostgreSQL consent check.
No role/identity/scope authority is synthesized. The dedicated daemon credential
and PostgreSQL revocation gate remain independent and unchanged.

For later separately authorized revocation validation, distinguish Connect
authorization from login sessions or individual refresh tokens. WorkOS documents
that deleted authorization makes its access tokens inactive under introspection,
even while local JWT verification could succeed; renewed consent has a new
`sid`. See [WorkOS authorization lifetimes](https://workos.com/docs/authkit/mcp#token-and-authorization-lifetimes).
These are operating prerequisites, not permission to revoke anything or a claim
of verified staging compatibility. All current adapter tests use synthetic
provider responses and tokens; only PostgreSQL persistence is real.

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

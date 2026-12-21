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

WorkOS AuthKit staging is selected. The first-time environment has no grant;
client registration, callback and provider compatibility remain live prerequisites.
Imports and the factories change no provider settings. Endpoint/callback, secrets,
resources, spending and revision-specific deployment require separate approval.
Previous deployment approval does not transfer to a corrected revision.

WorkOS signs the authorization ID as `sid`, rather than the prototype's internal
`consent`. Keep the signed founder-role requirement; unsupported consent/revocation
JWT-template inputs are unnecessary. The [claims contract](https://workos.com/docs/authkit/connect/token-claims),
[introspection reference](https://workos.com/docs/reference/workos-connect/introspection)
and [OpenAI OAuth contract](https://developers.openai.com/plugins/build/auth)
govern the adapter. Never infer authority from a caller's name or first arrival.

### Discovery-first setup, one deployment and no planned restart

`prepare_first_consent_gateway` is an explicit alternative to strict normal
startup. It returns `PreparedGateway(app, operator)`. Deploy only `app`; retain
`operator` privately inside that same single application process. It is not a
route, MCP tool or remotely authenticated administration service. No operator
listener is included. The separately maintained private launcher must supply a
host-controlled operator console or private IPC that accesses this exact handle,
with its own access control, outside HTTP/MCP and outside the measured trial.
A separate CLI process holding a different object cannot activate the running
object. Multi-worker launches are unsupported. Do not deploy until the private
launcher can provide this interaction without a restart; hold for a decision if
its platform cannot. Code review here is not launcher or deployment proof.

1. Under separate configuration/provisioning authority, prepare the staging user,
   signed founder role and operation scopes, OAuth resource and permitted client
   mechanism. A same-environment first-party application and secret are needed
   for `first_party_public`. For `own_confidential`, the token application must
   check its own tokens using its own secret. Another application's secret cannot
   check a confidential client's tokens. If actual registration is unknown,
   choose no automatic fallback: setup can discover a candidate but private
   activation must wait for independent registration verification.
2. Before deploying once, inject `database_url`, an approved unused `namespace`,
   dedicated `daemon_token`, `public_url`, `authorization_server`, `jwks_uri`,
   `introspection_client_id`, `client_mode`, `introspection_client_secret` and
   optional `introspection_timeout` (default 3 s, maximum 5 s). Supply `scope`
   with exactly `issue`, `repo`, `target`, `permission_digest`, `daemon`, `issuer`
   and `audience`. Do not invent `founder`, `client_id` or `consent` in setup scope.
   Secrets stay in secure configuration, never evidence, prompts or tracked files.
3. Set `scope['issuer']` and `authorization_server` to the exact issuer string
   from the intended WorkOS authorization-server metadata, including a trailing
   slash when present. For example, `https://identity.invalid/` is different
   from `https://identity.invalid`. Discovery emits the supplied string verbatim;
   configured JWT issuer, provider metadata issuer and authorization-response
   issuer must agree exactly. Endpoint joins alone strip the root slash:
   `jwks_uri` is the issuer origin plus `/oauth2/jwks`; introspection uses
   `/oauth2/introspection`. Tokens never choose those endpoints. An actual issuer
   mismatch requires correction/decision, never silent normalization.
4. `public_url` is the approved application base; resource metadata at
   `/.well-known/oauth-protected-resource/mcp` (also the root alias) publishes
   resource `public_url + '/mcp'`. `scope['audience']` must equal that exact HTTPS
   resource. The OAuth authorization and token requests must carry that resource;
   the resulting signed token audience must match. Provider metadata must
   advertise authorization-code flow and PKCE `S256`. ChatGPT handles code exchange
   and PKCE; the resource server creates no callback or token-exchange route.
5. Copy the exact redirect URI and client metadata URI shown on the actual
   ChatGPT connection management page. Depending on issuer identification support,
   OpenAI documents either a callback-ID-specific
   `https://chatgpt.com/connector/oauth/{callback_id}` or stable
   `https://chatgpt.com/connector_platform_oauth_redirect` redirect. Do not guess
   the callback ID or register a Railway callback. CIMD identifies the client by
   its metadata URI; DCR returns a client ID during registration; a predefined
   client uses its approved ID. Verify which mechanism and public/confidential
   authentication method the real connection uses before approving the grant.
6. Launch this one application with private PostgreSQL. Discovery and an
   unauthenticated MCP `tools/list` or `initialize` request work before any grant;
   the latter receives an OAuth challenge. A valid signed, currently introspected
   token permits only setup handshake and metadata enumeration: `initialize`,
   initialized notification, `ping`, `tools/list`, `resources/list`,
   `resources/templates/list` and `prompts/list`. The lists use the installed
   server's actual definitions (resources/templates/prompts are empty in this
   fixed gateway). `server/discover` also reaches native OAuth/version handling;
   it does not grant modern protocol support. These requests record private
   pending evidence, never authority. Operational
   calls, status data and every daemon route remain locked; even `start_dt` without
   credentials is rejected without using it to trigger setup.
7. Founder connects the actual ChatGPT client and completes consent. WorkOS then
   issues the signed `sub`, token `client_id` and consent `sid`; ChatGPT sends its
   access token on a subsequent MCP handshake. These identifiers cannot be known
   from an empty namespace. The candidate must pass real signature, exact issuer
   and audience, founder role, both scopes, expiry and fresh bound introspection.
   If ChatGPT starts sign-in only on a tool call, obtain separate authorization for
   one **read-only setup `get_status` attempt** outside the measured trial, using
   a non-sensitive synthetic command reference. It returns a locked tool error,
   discloses no status and cannot dispatch. Do not execute this step under DEV
   authority. If connection requires a successful operational call before the
   handshake or cannot tolerate the locked result, hold for a founder decision.
8. The private operator inspects `operator.pending_evidence()` and independently
   verifies the founder subject, intended environment, actual client registration
   and permitted introspection relationship. Evidence contains an opaque pending
   ID, exact issuer/resource/subject/client/consent, token ID, expiry, signed role
   and scopes, observation time and deadline; at most eight candidates persist.
   Neither first arrival nor an ambiguous/conflicting candidate selects authority.
   Obtain explicit founder approval of that exact evidence and trial scope.
   Then invoke `operator.approve(evidence, founder_approved=True,
   registration_confirmed=True, approval_reference=...)` through the private host
   interface, using a short non-secret decision reference. These arguments attest
   a private operator action; exposing them publicly would invalidate the design.
9. Pending evidence is valid for at most 45 s, bounded by token expiry. The access
   token is held only as a bounded transient request credential for the fresh
   confirmation check, never persisted/exported as evidence. Idle timers erase
   retained credentials; rejection, successful activation and shutdown clear them.
   A stale/missing credential or changed proof requires a fresh eligible handshake
   and approval. `operator.reject(evidence)` persists rejection of that grant;
   neither reconnect nor a new token silently reopens it. Hitting the candidate
   bound holds; do not erase or rebind the approved namespace to recover silently.
10. Confirmation locks PostgreSQL, rechecks current WorkOS validity, compares the
    exact pending evidence, then commits the immutable consent scope, service
    tables and binding in one transaction. One concurrent confirmer wins. Failure
    rolls back activation. The same live object enables the operational gateway
    only after commit, without deployment or restart. No setup request is replayed
    or upgraded if activation races it: a fresh authenticated request is mandatory.
    Only afterward may a separately authorized daemon send its first heartbeat and
    the separately authorized trial use `start_dt` and `get_status`. Reopening
    the same plan loads the persisted binding; it never chooses a new caller.

The sequence is covered through the real in-process MCP/REST gateway, synthetic
RSA-signed WorkOS tokens, synthetic HTTP introspection and disposable PostgreSQL.
It does not prove actual ChatGPT login order, live metadata, callback allowlisting,
PKCE exchange, client mode, founder role issuance, complete introspection evidence,
private launcher access or TLS/proxy configuration. Missing actual proof holds
live entry. No account, user, resource, client, credential or deployment was created
by this correction.

### Connection compatibility and bounded diagnosis

The installed FastMCP 3.4.16 / MCP 1.30.0 stack uses the legacy initialization
protocol. An authenticated modern HTTP probe with protocol version `2026-07-28`
gets the SDK's own HTTP 400 legacy version error. Under the
[MCP HTTP fallback rule](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http#backward-compatibility),
a client supporting both eras can then use `initialize` and a mutually supported
legacy version. The setup wrapper must preserve that native refusal and OAuth
challenge, rather than preempting either with an operational-policy refusal.
An unversioned unsupported discovery probe retains the SDK's error; no successful
discovery result or capability is fabricated. Actual client fallback remains
unproven by these synthetic ASGI tests.

The finite metadata set above matches the installed gateway's advertised
capabilities. It permits no resource reads/subscriptions, prompt execution,
unknown methods or additional tools. Invalid credentials still fail native OAuth;
malformed/unsafe requests still refuse. Enumeration does not renew unchanged
pending proof or its 45-second/token deadline, bind a caller, reveal command
status, enable the daemon or replay any setup request after approval.

The launcher interface, secure inputs and private approval action are unchanged.
Any revised deployment still needs separate approval. An ambiguous refusal alone
cannot identify the request or establish token validity or approval expiry. If
additional live evidence is needed, request a founder decision before collection
or retry. A minimal proposed private diagnostic is bounded counters in fixed
categories only: `setup_parse_refused`, `setup_policy_refused`, `oauth_refused`,
`native_version_refused`, `metadata_completed`, `pending_available`. Do not record
raw methods, bodies, headers, identifiers, credentials or exception payloads; do
not add a public diagnostic route. This is a proposal, not implemented logging or
permission to change/run the private launcher. Keep SDK/access/error payload
logging disabled or filtered so it cannot bypass that restriction.

### Normal startup with an already approved grant

`build_approved_gateway` remains strict. Supply complete immutable scope including
approved `founder`, `client_id` and `consent` (the real `sid`), plus
`WorkOSClientConfig(token_client_id=..., introspection_client_id=..., mode=...)`,
`workos_clients` and securely injected `introspection_client_secret`. Missing
configuration fails before initialization. Public-client mode requires distinct
client IDs; own-confidential mode requires equal IDs and its own secret. Verify
registration, same environment and the intended subject out of band. Unknown
mode or unavailable credentials requires a founder decision. Normal namespaces
cannot be silently converted into setup namespaces; scope drift always holds.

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

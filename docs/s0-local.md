# LLM-141 local prototype

Run offline from the repository root with Python 3.12 or later:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/dev_llm141 -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/qa_llm141 -v
PYTHONDONTWRITEBYTECODE=1 python3 -m s0_client
```

Imports and the CLI never launch a process. Tests use an offline recording RPC
and separately controlled history. The prepared `s0-contract` job uses no live
services or credentials; its definition is not permission to push or execute CI.
QA-owned null-setting assertions have been reconciled with the founder waiver;
run the complete independent and DEV suites without skips. Offline success does
not establish a live pass.

`s0_contract` is the production guard, assessor and recursive capture boundary.
Both the stdio adapter and its observer use these same paths. Request values,
thread configuration and unavailable per-turn execution values remain separate.
Unknown model, effort or usage stays unknown. Mismatches, false provenance,
missing explicit requests, unresolved reroutes and lifecycle gaps still hold.
Under the LLM-141-only B2/P2 founder waiver, reported token usage and turn duration
may be omitted from observer output, including values supplied by the runtime.
This is a collection gap: missing values are never zero, and thread totals do
not establish per-turn usage. Existing instrumentation remains in place.
Native error notifications retain their source, explicit correlation and retry
information through the shared sanitization boundary. Terminal and independent
history errors also hold assessment. A retry notification proves no recovery;
later interruption, settlement or release cannot erase an error. Explicit stop
and release remain available after a hold, but no new activation is permitted.
The observer's strongest layer is app-server protocol evidence, never backend
inference attestation. Silent substitution can remain undetected under the waiver.

Later independent review must inspect installed schema mapping and all sinks.
`InstalledProtocol` reads the exact executable's generated JSON bundle and checks
native operations including `thread/unsubscribe` and paged `thread/turns/list`.
Its reproducible tree fingerprint hashes sorted relative POSIX paths, NUL, file
bytes, NUL. The guard separately hashes the exact ClientRequest schema text.
Never publish schema dumps or raw metadata. Metadata-only `StdioRPC` permits
initialize/account/catalog calls and refuses thread/turn methods. The executable
must be supplied by absolute path; no PATH fallback or account selection exists.
`ordinaryUsageAllowed` is a backend permission flag, not an allowance balance.

There is deliberately no CLI live-trial entry point. Separate explicit founder
trial authority, pinned revision/schema, current included-usage preflight and
approved permissions are preconditions to construct `ProbeClient`. A supplied
authority object is the caller's attestation, not authenticated registration.
Use a fresh private empty directory outside the delivery checkout and only the
approved issue, QA-role and pinned fixture contents as read-only reference data.
Never supply QA tests, their oracle, delivery session metadata or this handoff.
Read-only sandbox plus probe instructions are behavioral restrictions; they do
not establish technical tool isolation. Inspect inherited tool access before
any later trial. Do not expose private evidence directories to the probe.

The reviewed later driver would create one persistent probe, call `activate`
with a fresh assignment, pump observed reads/output/terminal/idle, then resume
that same thread with another fresh assignment. Resume sends only the changed
instruction and explicit model/high request, never marker, oracle or recreated
history. At the observed harmless wait request, interrupt while active and pump
the matching terminal, dynamic-tool completion and idle notifications. An RPC
acknowledgment or local tool reply alone cannot settle the action. `release`
requires confirmed interruption and settlement, ends ownership and checks actual
unsubscribe plus independently reread retained history before assessment. Fully
page before and after history for every trial thread. Extra starts and repeated
requests remain visible. Missing observations or uncertain effects stop; no
automatic recovery, retransmission, extra turn or live pass follows offline tests.

Retain only sanitized UTC evidence privately through MVP. No raw prompts,
reasoning, identities, credentials or private paths belong in exported evidence.
The founder alone may separately authorize S0 integration and publication.

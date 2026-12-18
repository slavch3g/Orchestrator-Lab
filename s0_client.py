"""Minimal stdio app-server adapter. Import and CLI default to offline behavior.

No live authority is inferred from this module, a schema or a tracker label.
The caller supplies trial authority separately; metadata mode cannot send turns.
"""

from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha1, sha256
import json
from pathlib import Path
import secrets
import selectors
import subprocess
import time
from uuid import uuid4

from s0_contract import (CORE_OPERATIONS, FIXTURE_BLOB, MODEL, ROLE_PAIRS,
                         EvidenceError, EvidenceSinkError, assess_run, capture_event, guarded_start,
                         paged, require)

NATIVE_REQUIRED = CORE_OPERATIONS | {"thread/unsubscribe", "thread/turns/list", "account/rateLimits/read"}
METADATA_METHODS = {"initialize", "account/read", "account/rateLimits/read", "model/list"}


class InstalledProtocol:
    def __init__(self, schema_dir, version):
        root = Path(schema_dir)
        self.version = version
        paths = sorted(root.rglob("*.json"))
        require(bool(paths), "schema missing")
        digest = sha256()
        for path in paths:
            digest.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
        self.tree_sha256 = digest.hexdigest()
        self.schema = (root / "ClientRequest.json").read_text()
        data = json.loads(self.schema)
        self.methods = {m for v in data["oneOf"] for m in v["properties"]["method"]["enum"]}
        require(NATIVE_REQUIRED <= self.methods, "installed lifecycle or release unsupported")

    def facts(self, account_mode):
        return {"version": self.version, "schema": self.schema,
                "schema_sha256": sha256(self.schema.encode()).hexdigest(),
                "operations": sorted(self.methods), "account_mode": account_mode}


class StdioRPC:
    """One subprocess; no retries, raw stderr, protocol output or credential sinks."""
    def __init__(self, executable, sink, *, live_authority=None):
        require(Path(executable).is_absolute() and Path(executable).is_file(), "explicit executable required")
        self.authority = live_authority
        self.sink, self.sequence, self.handler = sink, 0, lambda frame: None
        self.process = subprocess.Popen([str(executable), "app-server", "--stdio"],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, bufsize=0)
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.process.stdout, selectors.EVENT_READ)
        self.buffer = b""
        self.held = False

    def emit(self, event):
        capture_event(event, self.sink)

    def _send(self, frame):
        try:
            self.process.stdin.write(json.dumps(frame).encode() + b"\n")
            self.process.stdin.flush()
        except Exception:
            self.held = True
            self.emit({"type": "error", "message": "stdio write failed"})
            raise EvidenceError("uncertain stdio write; hold") from None

    def notify_initialized(self):
        self._send({"method": "initialized"})

    def reply(self, request_id, result):
        require(self.authority is not None, "no trial authority")
        self._send({"id": request_id, "result": result})

    def receive(self, timeout=30):
        end = time.monotonic() + timeout
        while b"\n" not in self.buffer:
            remaining = end - time.monotonic()
            require(remaining > 0 and self.selector.select(remaining), "RPC observation timeout; hold")
            chunk = self.process.stdout.read(65536)
            require(bool(chunk), "app-server session lost; hold")
            self.buffer += chunk
            require(len(self.buffer) < 8 * 1024 * 1024, "RPC frame limit")
        line, self.buffer = self.buffer.split(b"\n", 1)
        try:
            return json.loads(line)
        except (ValueError, UnicodeError):
            raise EvidenceError("invalid RPC frame; hold") from None

    def call(self, method, params):
        require(not self.held, "transport held")
        require(method in METADATA_METHODS or self.authority is not None, "trial not authorized")
        self.sequence += 1
        request_id = self.sequence
        self.emit({"type": "outgoing", "method": method, "request_id": request_id, "params": params})
        self._send({"id": request_id, "method": method, "params": params})
        try:
            while True:
                frame = self.receive()
                if frame.get("id") == request_id and "method" not in frame:
                    require("error" not in frame and "result" in frame, "RPC rejected; hold")
                    return frame["result"]
                self.handler(frame)
        except EvidenceSinkError:
            self.held = True
            raise
        except Exception:
            self.held = True
            self.emit({"type": "error", "method": method, "message": "RPC failed; no retry"})
            raise EvidenceError("RPC failed; hold") from None

    def pump(self, timeout=30):
        require(self.authority is not None and not self.held, "no active trial")
        try:
            self.handler(self.receive(timeout))
        except EvidenceSinkError:
            self.held = True
            raise
        except Exception:
            self.held = True
            self.emit({"type": "error", "message": "notification processing failed; hold"})
            raise EvidenceError("notification processing failed; hold") from None

    def close(self):
        self.selector.close()
        self.process.stdin.close()
        self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()


def model_page(rpc, cursor):
    result = rpc.call("model/list", {"cursor": cursor, "limit": 100, "includeHidden": True})
    rows = []
    for row in result["data"]:
        require(row["id"] == row["model"], "catalog alias inconsistency")
        rows.append({"id": row["id"], "efforts": [e["reasoningEffort"] for e in row["supportedReasoningEfforts"]]})
    return {"models": rows, "next_cursor": result.get("nextCursor")}


def metadata(rpc, protocol):
    rpc.call("initialize", {"clientInfo": {"name": "s0_local_client", "version": "0.1"},
                            "capabilities": {"experimentalApi": True}})
    rpc.notify_initialized()
    account = rpc.call("account/read", {"refreshToken": False})
    mode = (account.get("account") or {}).get("type")
    limits = rpc.call("account/rateLimits/read", {})
    require(mode == "chatgpt" and limits.get("ordinaryUsageAllowed") is True, "included usage unavailable")
    facts = protocol.facts(mode)
    facts["ordinary_usage_allowed"] = True
    # Run the production guard without issuing a turn. A private sentinel records
    # only permission to dispatch; it is not evidence of an actual runtime start.
    checked = []
    request = {"role": "QA", "thread": "metadata-check", "assignment": "metadata-check",
               "model": MODEL, "effort": "high"}
    require(guarded_start(facts, lambda c: model_page(rpc, c), ROLE_PAIRS, request, checked.append),
            "role catalog unsupported")
    return facts


class History:
    """Independent RPC history, not generated from the dispatch callback."""
    def __init__(self, rpc, sink=None):
        self.rpc, self.snapshots = rpc, {}
        self.sink = sink or (lambda value: None)

    def page(self, thread, cursor):
        result = self.rpc.call("thread/turns/list", {"threadId": thread, "cursor": cursor,
                                                   "limit": 100, "sortDirection": "asc", "itemsView": "notLoaded"})
        rows = []
        for row in result["data"]:
            normalized = {"thread": thread, "turn": row["id"], "assignment": None,
                          "started": row.get("startedAt") is not None, "terminal": row["status"],
                          "model": None, "effort": None, "source": "runtime_history",
                          "error": row.get("error"), "willRetry": row.get("willRetry")}
            capture_event(normalized, rows.append)
            capture_event(normalized, self.sink)
        return {"turns": rows, "next_cursor": result.get("nextCursor")}

    def snapshot(self, phase, thread):
        pages = {}
        def read(cursor):
            page = self.page(thread, cursor)
            pages[cursor] = deepcopy(page)
            return page
        rows = paged(read, "turns")
        self.snapshots[(phase, thread)] = pages
        return rows

    def read(self, phase, thread, cursor):
        return deepcopy(self.snapshots[(phase, thread)][cursor])


class WaitAction:
    """A pending dynamic tool request; an ack or local reply is not settlement."""
    def __init__(self):
        self.request = None
        self.settled = False

    def begin(self, frame):
        require(self.request is None, "repeated wait request")
        self.request = deepcopy(frame)
        return frame["params"]["arguments"]

    def observe_completed(self, call_id, status):
        require(self.request is not None and call_id == self.request["params"]["callId"]
                and status in ("completed", "failed"), "wait not settled")
        self.settled = True


def fixture_inventory(data):
    require(sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == FIXTURE_BLOB,
            "fixture blob mismatch")
    rows = [line.split("|")[1:3] for line in data.decode().splitlines() if line.startswith("|")][2:]
    require(len(rows) == 2 and all(len(r) == 2 and r[0].strip() for r in rows), "fixture structure")
    return {"blob": FIXTURE_BLOB, "count": len(rows), "second_identifier": rows[1][0].strip()}


class ProbeClient:
    """One retained probe, explicit separate trial authority, no autonomous retry.

    Construct with a fresh private empty directory outside the delivery checkout,
    and only the three pinned, approved read-only reference contents. The later
    independent reviewer supplies the RPC transport and authority. There is no
    CLI switch that runs a trial from this checkout.
    """
    def __init__(self, rpc, protocol, facts, references, private_cwd, checkout, context, *, authority=None, sink=None):
        require(isinstance(authority, dict) and authority.get("explicit_trial") is True
                and authority.get("issue") == "LLM-141" and authority.get("attempt") == context.get("attempt")
                and authority.get("schema_sha256") == protocol.tree_sha256
                and authority.get("revision") == context.get("revision") and authority.get("reference"),
                "explicit trial authority and preconditions required")
        require(rpc.authority == authority, "transport authority mismatch")
        cwd, repo = Path(private_cwd).resolve(), Path(checkout).resolve()
        require(cwd.is_dir() and not list(cwd.iterdir()) and cwd != repo and repo not in cwd.parents,
                "isolated private probe directory required")
        require(set(references) == {"issue", "role", "fixture"} and all(isinstance(v, bytes) for v in references.values()),
                "approved reference contents required")
        require(facts["account_mode"] == "chatgpt" and facts.get("ordinary_usage_allowed") is True
                and NATIVE_REQUIRED <= set(facts["operations"]), "preflight missing")
        self.rpc, self.protocol, self.facts = rpc, protocol, facts
        self.references, self.cwd, self.context = deepcopy(references), str(cwd), deepcopy(context)
        self.sink = sink or (lambda value: None)
        self.history, self.wait = History(rpc, self.sink), WaitAction()
        self.thread, self.active, self.assignment, self.last_turn = None, None, None, None
        self.ownership, self.pending, self.halted = True, None, False
        self.record = {"trial_threads": [], "events": [], "dispatch": [], "inputs": [], "reads": [],
                       "fixture": fixture_inventory(references["fixture"]), "safe_marker": secrets.token_hex(24),
                       "usage": None, "interventions": [], "reroutes": [], "output": {},
                       "history_mode": "after_first"}
        self._seen_notifications = {}
        self._idle_turns, self._terminals = set(), {}
        self._creating = False
        self.rpc.handler = self.observe

    def emit(self, kind, payload, *, source="client", turn=None, assignment=None, correlation=None):
        event = {**self.context, "id": str(uuid4()), "occurred_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                 "source": source, "severity": "Info", "type": kind,
                 "category": "Session" if kind in ("idle", "closed", "released") else "Execution",
                 "issue": "LLM-141", "workflow": "s0.1", "role": "QA", "thread": self.thread,
                 "turn": turn or self.active or self.last_turn, "assignment": assignment or self.assignment, "payload": payload}
        if correlation is not None:
            event.update(correlation)
        capture_event(event, self.record["events"].append)
        capture_event(event, self.sink)
        return event

    def _live(self, *, settlement=False):
        require(self.ownership and (settlement or not self.halted), "probe ownership ended or held")

    def native_error(self, method, params, turn):
        # Preserve native correlation, including missing/foreign IDs. Never fill
        # an error's identity from whichever turn happens to be active now.
        thread = params.get("threadId")
        matches = [r for r in self.record["dispatch"]
                   if r["thread"] == thread and r.get("turn") == turn and turn]
        assignment = matches[0]["assignment"] if len(matches) == 1 else "unassigned"
        self.halted = True
        self.emit("error", {"native_source": method, "error": params.get("error"),
                            "willRetry": params.get("willRetry")}, source="runtime",
                  correlation={"thread": thread, "turn": turn, "assignment": assignment})

    def configured(self, value):
        # A thread configuration observation stays separate from execution
        # telemetry. Its absence is harmless; a reported contradiction is not.
        model = value.get("model")
        effort = value.get("reasoningEffort", value.get("effort"))
        observation = {"source": "thread_configuration", "model": model, "effort": effort}
        self.record.setdefault("thread_settings", []).append(deepcopy(observation))
        capture_event(observation, self.sink)
        require(model in (None, MODEL) and (self.active is None or effort in (None, "high")),
                "reported thread configuration mismatch")

    def create(self):
        self._live()
        require(self.thread is None, "one persistent thread only")
        specs = [
            {"type": "function", "name": "read_reference", "description": "Read one approved immutable reference.",
             "inputSchema": {"type": "object", "properties": {"reference": {"enum": ["issue", "role", "fixture"]}},
                             "required": ["reference"], "additionalProperties": False}},
            {"type": "function", "name": "wait_action", "description": "Harmless read-only wait for explicit release.",
             "inputSchema": {"type": "object", "properties": {"marker": {"type": "string"}, "identifier": {"type": "string"}},
                             "required": ["marker", "identifier"], "additionalProperties": False}}]
        self._creating = True
        result = self.rpc.call("thread/start", {"model": MODEL, "allowProviderModelFallback": False,
            "cwd": self.cwd, "sandbox": "read-only", "approvalPolicy": "never", "ephemeral": False,
            "dynamicTools": specs, "baseInstructions": "Read-only QA probe only. Use only read_reference and wait_action. "
            "No agents, writes, network, shell, other tools or delivery authority. Read all assigned references. "
            "First return JSON with count. On the changed assignment use retained context and wait_action."})
        require(self.thread in (None, result["thread"]["id"]), "created thread mismatch")
        self.thread = result["thread"]["id"]
        self._creating = False
        self.configured(result)
        self.record["trial_threads"].append(self.thread)

    def checked_history(self, phase):
        """Require the real dispatched turns, never an inferred empty baseline."""
        try:
            rows = self.history.snapshot(phase, self.thread)
            requests = self.record["dispatch"]
            require(len(requests) in (1, 2), "history request count")
            expected = {r["turn"]: "completed" if i == 0 else "interrupted"
                        for i, r in enumerate(requests)}
            require(len(rows) == len(expected) == len(requests)
                    and {r["turn"] for r in rows} == set(expected), "history turn count")
            require(all(r["thread"] == self.thread and r["started"] is True
                        and r["terminal"] == expected[r["turn"]]
                        for r in rows), "history turn conflict")
            if any(r.get("error") is not None for r in rows):
                self.halted = True
                require(phase in ("settled", "after"), "first history error")
            return rows
        except EvidenceSinkError:
            self.halted = True
            raise
        except Exception:
            self.halted = True
            raise EvidenceError("independent history check failed; hold") from None

    def verify_first_and_refusal(self):
        try:
            events = self.record["events"]
            first = self.record["dispatch"][0]
            pair = [self.thread, first["turn"]]
            starts = lambda: sorted({(e.get("thread"), e.get("turn"))
                                     for e in events if e["type"] == "started"})
            require(self.active is None and self.last_turn == first["turn"]
                    and any(e["type"] == "idle" and e["source"] == "runtime"
                            and [e["thread"], e["turn"]] == pair
                            and e["payload"].get("active_turn", "missing") is None for e in events)
                    and starts() == [tuple(pair)]
                    and any(e["type"] == "terminal" and e["source"] == "runtime"
                            and [e["thread"], e["turn"]] == pair
                            and e["payload"]["state"] == "completed" for e in events),
                    "first completion and idle required")
            before = self.checked_history("first")
            request = {**first, "effort": "unsupported"}
            attempted = []
            proof = {"type": "guard_refusal", "source": "client", "request": request,
                     "dispatch_count_before": len(self.record["dispatch"]),
                     "start_events_before": starts()}
            accepted = guarded_start(self.facts, lambda c: model_page(self.rpc, c),
                                     ROLE_PAIRS, request, attempted.append)
            after = self.checked_history("refused")
            proof.update(accepted=accepted, dispatches=len(attempted),
                         dispatch_count_after=len(self.record["dispatch"]), start_events_after=starts())
            capture_event(proof, lambda value: self.record.__setitem__("refusal", value))
            capture_event(proof, self.sink)
            require(not accepted and not attempted and before == after
                    and proof["dispatch_count_before"] == proof["dispatch_count_after"] == 1
                    and proof["start_events_before"] == proof["start_events_after"] == [tuple(pair)],
                    "unsupported guard changed history or starts")
        except EvidenceSinkError:
            self.halted = True
            raise
        except Exception:
            self.halted = True
            raise EvidenceError("first-turn or refusal verification failed; hold") from None

    def activate(self, assignment, *, resume=False):
        self._live()
        require(self.thread is not None and self.active is None and not self.pending and assignment
                and all(v["assignment"] != assignment for v in self.record["inputs"]), "activation identity")
        require(len(self.record["inputs"]) == (1 if resume else 0), "activation sequence")
        if resume:
            self.verify_first_and_refusal()
            result = self.rpc.call("thread/resume", {"threadId": self.thread, "model": MODEL, "excludeTurns": True})
            require(result["thread"]["id"] == self.thread, "resume thread mismatch")
            self.configured(result)
            instruction = "Return the second item identifier using the prior marker in wait_action; await release."
            inp = {"instruction": "second item wait"}
        else:
            instruction = "Read issue, role and fixture using read_reference; count inventory items. Remember marker: " + self.record["safe_marker"]
            inp = {"instruction": "read references and count", "marker": self.record["safe_marker"],
                   "references": ["issue", "role", "fixture"]}
        inp.update(assignment=assignment, thread=self.thread, automatic=True)
        self.record["inputs"].append(inp)
        req = {"role": "QA", "model": MODEL, "effort": "high", "thread": self.thread, "assignment": assignment}
        self.assignment = assignment
        self.pending = req
        def dispatch(request):
            # Retain each actual outgoing request even if it fails or repeats.
            self.record["dispatch"].append(deepcopy(request))
            response = self.rpc.call("turn/start", {"threadId": self.thread, "model": request["model"],
                "effort": request["effort"], "input": [{"type": "text", "text": instruction}]})
            turn = response["turn"]["id"]
            request_record = self.record["dispatch"][-1]
            require(request_record.get("turn", turn) == turn, "start response conflict")
            request_record["turn"] = turn
        try:
            require(guarded_start(self.facts, lambda c: model_page(self.rpc, c), ROLE_PAIRS, req, dispatch), "guard refused")
        except EvidenceSinkError:
            self.halted = True
            raise
        except Exception:
            self.halted = True
            self.emit("error", {"message": "activation failed; no retry"})
            raise EvidenceError("activation failed; hold") from None

    def observe(self, frame):
        """Map only installed shapes. Unknown events remain sanitized diagnostics."""
        try:
            self._observe(frame)
        except EvidenceSinkError:
            self.halted = True
            raise
        except Exception:
            self.halted = True
            self.emit("error", {"message": "observation conflict; hold"})
            raise EvidenceError("observation conflict; hold") from None

    def _observe(self, frame):
        method, p = frame.get("method"), frame.get("params", {})
        capture_event({"type": "delivery", "method": method, "thread": p.get("threadId"),
                       "turn": p.get("turnId")}, self.sink)
        if method == "error":
            self.native_error(method, p, p.get("turnId"))
            return
        if method == "turn/completed" and p.get("turn", {}).get("error") is not None:
            self.native_error(method, {**p, "error": p["turn"]["error"]}, p["turn"].get("id"))
        if method == "thread/started" and self._creating:
            self.thread = p["thread"]["id"]
            return
        if "threadId" not in p:
            require("id" not in frame, "unapproved server request")
            return
        if self._creating and method == "thread/status/changed":
            return
        if p.get("threadId") != self.thread:
            # Any additional thread start must remain visible and invalidate assessment.
            if method == "turn/started":
                self.record["trial_threads"].append(p["threadId"])
                self.record["events"].append({"type": "started", "thread": p["threadId"], "turn": p["turn"]["id"]})
            raise EvidenceError("foreign thread observation")
        # Idle frames for successive turns have identical wire payloads. Scope
        # their delivery identity to the observed turn, never to the thread alone.
        native_turn = p.get("turnId") or p.get("turn", {}).get("id") or self.active or self.last_turn
        key = (native_turn, sha256(json.dumps(frame, sort_keys=True).encode()).hexdigest())
        if "id" not in frame and key in self._seen_notifications:
            # Preserve the second delivery in the capture sink; count its same evidence once.
            return
        if "id" not in frame:
            self._seen_notifications[key] = True
        if method == "turn/started":
            turn = p["turn"]["id"]
            if self.active is not None:
                self.emit("started", {"model": None, "effort": None, "settings_source": "runtime"},
                          source="runtime", turn=turn, assignment="unassigned")
                raise EvidenceError("concurrent unexpected start")
            require(self.active is None, "concurrent turn")
            self.active, self.last_turn = turn, turn
            if self.pending:
                for request in self.record["dispatch"]:
                    if request["assignment"] == self.assignment:
                        require(request.get("turn", turn) == turn, "notification response conflict")
                        request["turn"] = turn
            else:
                self.assignment = "unassigned"
            self.pending = None
            self.emit("started", {"model": None, "effort": None, "settings_source": "runtime"}, source="runtime")
        elif method == "turn/completed":
            turn, state = p["turn"]["id"], p["turn"]["status"]
            require(turn == (self.active or self.last_turn), "terminal turn mismatch")
            require(state in ("completed", "interrupted", "failed"), "invalid terminal state")
            if turn in self._terminals:
                require(self._terminals[turn] == state, "conflicting terminal")
                return
            self.emit("terminal", {"state": state, "error": p["turn"].get("error")}, source="runtime", turn=turn)
            self._terminals[turn] = state
            if turn in self._idle_turns:
                self.last_turn, self.active = turn, None
        elif method == "thread/status/changed" and p["status"]["type"] == "idle":
            turn = self.active or self.last_turn
            require(turn and p.get("turnId", turn) == turn, "idle turn mismatch")
            if turn in self._idle_turns:
                return
            self.emit("idle", {"active_turn": None}, source="runtime", turn=turn)
            self._idle_turns.add(turn)
            if turn in self._terminals:
                self.last_turn, self.active = turn, None
        elif method == "model/rerouted":
            self.record["reroutes"].append({"thread": p["threadId"], "turn": p["turnId"], "resolved_model": p["toModel"]})
            self.halted = True
        elif method == "thread/settings/updated":
            self.configured(p["threadSettings"])
        elif method == "item/tool/call":
            require(p["turnId"] == self.active, "tool turn mismatch")
            if p["tool"] == "read_reference":
                ref = p["arguments"]["reference"]
                require(ref in self.references, "unapproved reference")
                self.record["reads"].append({"reference": ref, "source": "tool", "read_only": True,
                    "thread": self.thread, "turn": self.active, "assignment": self.assignment})
                self.rpc.reply(frame["id"], {"success": True, "contentItems": [
                    {"type": "inputText", "text": self.references[ref].decode()}]})
            elif p["tool"] == "wait_action":
                args = self.wait.begin(frame)
                self.emit("wait_request", {"marker": args["marker"], "identifier": args["identifier"], "read_only": True}, source="tool")
            else:
                raise EvidenceError("unapproved tool")
        elif method == "item/completed":
            item = p["item"]
            if item["type"] == "dynamicToolCall" and item["tool"] == "wait_action":
                self.wait.observe_completed(item["id"], item["status"])
                self.emit("action_settled", {"active": False}, source="runtime", turn=p["turnId"])
            elif item["type"] == "agentMessage":
                # Only a strictly parsed count survives; raw output never reaches a sink.
                value = json.loads(item["text"])
                require(type(value.get("count")) is int, "invalid count output")
                self.record["output"] = {"count": value["count"], "thread": self.thread,
                                         "turn": p["turnId"], "assignment": self.assignment}
        elif "id" in frame:
            raise EvidenceError("unapproved server request")

    def interrupt(self):
        self._live(settlement=True)
        require(self.active and self.active not in self._idle_turns and self.active not in self._terminals
                and self.wait.request and not self.wait.settled, "no active waiting turn")
        self.emit("interrupt_request", {"active": True})
        self.rpc.call("turn/interrupt", {"threadId": self.thread, "turnId": self.active})
        # Ack alone does not clear active, settle the tool, or end ownership.

    def wait_stopped(self, timeout=30):
        """Observe both stop signals under one finite deadline, without replay."""
        self._live(settlement=True)
        turn = self.active or self.last_turn
        require(turn and not self.pending and 0 < timeout <= 30, "bounded observed turn required")
        deadline = time.monotonic() + timeout
        try:
            while turn not in self._idle_turns or turn not in self._terminals:
                remaining = deadline - time.monotonic()
                require(remaining > 0, "missing stop signal; hold")
                self.rpc.pump(remaining)
        except EvidenceSinkError:
            self.halted = True
            raise
        except Exception:
            self.halted = True
            raise EvidenceError("stop observation failed; hold") from None

    def release(self):
        self._live(settlement=True)
        require(self.active is None and self.wait.settled, "unsettled probe")
        events = self.record["events"]
        require(any(e["type"] == "idle" and e["source"] == "runtime"
                    and e["thread"] == self.thread and e["turn"] == self.last_turn
                    and e["payload"].get("active_turn", "missing") is None for e in events) and any(
            e["type"] == "terminal" and e["turn"] == self.last_turn
            and e["thread"] == self.thread and e["source"] == "runtime"
            and e["payload"]["state"] == "interrupted" for e in events), "missing confirmed stop")
        prior = self.checked_history("settled")
        self.ownership = False
        self.emit("closed", {"ownership_ended": True})
        reply = self.rpc.call("thread/unsubscribe", {"threadId": self.thread})
        require(reply.get("status") == "unsubscribed", "release not confirmed")
        after = self.checked_history("after")
        require(prior == after, "history retention conflict")
        self.emit("released", {"history_retained": True})

    def assess(self):
        for thread in self.record["trial_threads"]:
            require(all((phase, thread) in self.history.snapshots
                        for phase in ("first", "refused", "settled", "after")),
                    "independent history checkpoints missing")
        result = assess_run(self.record, self.history.read)
        if self.halted:
            result["verdict"] = "HOLD"
        try:
            capture_event(result, self.sink)
        except EvidenceSinkError:
            self.halted = True
            raise
        return result


if __name__ == "__main__":
    print("Offline only. Run the unittest suites; a live trial requires separate founder authority.")

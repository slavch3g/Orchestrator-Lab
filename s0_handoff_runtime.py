"""Explicit host/runtime adapters for the separately authorized handoff trial.

No live operation on import. The existing gateway, TLS REST client, installed
protocol guard and independent history observer are reused. The daemon receives
only REST routes and a native-launch callback. Agent helpers own fixture writes
and assignment credentials; neither belongs to the daemon or the model context.
"""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import time
from uuid import uuid4

import httpx

from s0_client import model_page
from s0_contract import MODEL, ROLE_PAIRS, guarded_start, sanitize
from s0_handoff_service import BINDINGS, EDGES, Denied, HandoffService, canonical, digest, distinct_object, require
from s0_probe import IndependentHistory  # Reuse the full independent observer.


GOVERNANCE = ("Retrieve, verify and follow current founder-approved MVP Design Q20 on main, "
              "LLM-122/125/127, the handoff amendment, all later approved amendments and PLAN §9, "
              "including decision recording. Require identical compliance in every delegation. "
              "Use one existing Agent phase, preserve milestone and approved labels, and read back every write.")
REQUEST_REFERENCE = "\nHandoff evidence: "


def request_evidence(parameters):
    """Extract references from the actual outgoing RPC input, never a summary.

    Only its digest, explicit settings and reference are exported. No raw input,
    prompt, credentials or private runtime directory enters the evidence sink.
    The caller adds the native turn from the actual RPC response/notification.
    """
    require(len(parameters["input"]) == 1 and parameters["input"][0]["type"] == "text", "one scoped input required")
    instruction, encoded = parameters["input"][0]["text"].rsplit(REQUEST_REFERENCE, 1)
    reference = json.loads(encoded, object_pairs_hook=distinct_object)
    require(set(reference) == {"intent", "winner", "digest"}
            and all(isinstance(v, str) and v for v in reference.values()), "complete outgoing handoff reference required")
    suffix = " and execute only the authorized assignment."
    require(instruction.endswith(suffix), "scoped instruction required")
    url = instruction.rsplit(" Read ", 1)[1][:-len(suffix)]
    require(url.startswith("https://linear.app/") and url.endswith("#comment-" + reference["winner"]),
            "outgoing URL/reference conflict")
    return {**reference, "comment_url": url, "method": "turn/start", "request_digest": digest(canonical(parameters)),
            "request_thread": parameters["threadId"], "requested_model": parameters["model"],
            "requested_effort": parameters["effort"]}


class LinearFixture:
    """One fixed fixture, using the existing shared Linear integration.

    Only the agent-side helper has the mutation methods. The service receives
    read-only bound methods; the routing daemon receives neither this object nor
    its integration credential. No generic GraphQL passthrough is exposed.
    """
    def __init__(self, *, fixture_id, author_id, integration_token, state_id, phases, client=None):
        require(fixture_id and author_id and integration_token and state_id, "explicit fixture binding required")
        require(set(phases) >= {"Investigating", "Verifying", "Idle"}
                and all(phases.values()), "verified phase mapping required")
        self.fixture, self.author = fixture_id, author_id
        self._integration_token, self.state_id, self.phases = integration_token, state_id, deepcopy(phases)
        self.client = client or httpx.Client(timeout=10, follow_redirects=False)

    def query(self, query, variables):
        response = self.client.post("https://api.linear.app/graphql", json={"query": query, "variables": variables},
                                    headers={"Authorization": self._integration_token})
        require(response.status_code == 200, "Linear operation uncertain; hold")
        result = response.json()
        require(not result.get("errors") and isinstance(result.get("data"), dict), "Linear result uncertain; hold")
        return result["data"]

    def read_comment(self, identifier):
        data = self.query("query($id:String!){comment(id:$id){id body user{id} issue{id}}}", {"id": identifier})["comment"]
        require(data is not None, "comment unavailable")
        return {"id": data["id"], "body": data["body"], "author": data["user"]["id"], "issue": data["issue"]["id"]}

    def read(self):
        data = self.query("""query($id:String!){issue(id:$id){id description state{id name}
            projectMilestone{id} labels{nodes{id name parent{id name}}}}}""", {"id": self.fixture})["issue"]
        require(data["id"] == self.fixture, "fixture mismatch")
        return {"id": data["id"], "document": json.loads(data["description"]), "state": data["state"],
                "milestone": data["projectMilestone"], "labels": data["labels"]["nodes"]}

    def update(self, fields):
        require(set(fields) <= {"description", "stateId", "labelIds"}, "fixture-only mutation required")
        result = self.query("""mutation($id:String!,$input:IssueUpdateInput!){issueUpdate(id:$id,input:$input){success issue{id}}}""",
                            {"id": self.fixture, "input": fields})["issueUpdate"]
        require(result["success"] is True and result["issue"]["id"] == self.fixture, "fixture write uncertain; hold")

    def phase(self, phase):
        require(phase in self.phases, "unapproved phase")
        before = self.read()
        preserved = {label["id"] for label in before["labels"]
                     if (label.get("parent") or {}).get("name") != "Agent phase"}
        expected = preserved | {self.phases[phase]}
        self.update({"stateId": self.state_id, "labelIds": sorted(expected)})
        after = self.read()
        require(after["state"]["id"] == self.state_id and {l["id"] for l in after["labels"]} == expected
                and after["milestone"] == before["milestone"] and after["document"] == before["document"],
                "phase readback mismatch; hold")
        return after

    def post_comment(self, body):
        result = self.query("""mutation($input:CommentCreateInput!){commentCreate(input:$input){success comment{id}}}""",
                            {"input": {"issueId": self.fixture, "body": body}})["commentCreate"]
        require(result["success"] is True and result["comment"]["id"], "comment write uncertain; hold")
        return result["comment"]["id"]

    def comment_ids(self):
        cursor, seen, identifiers = None, set(), set()
        for _ in range(1000):
            require(cursor not in seen, "comment pagination loop; hold")
            seen.add(cursor)
            result = self.query("""query($id:String!,$after:String){issue(id:$id){id
                comments(first:100,after:$after){nodes{id} pageInfo{hasNextPage endCursor}}}}""",
                {"id": self.fixture, "after": cursor})["issue"]
            require(result["id"] == self.fixture, "foreign comment feed")
            page = result["comments"]
            identifiers.update(c["id"] for c in page["nodes"])
            if page["pageInfo"]["hasNextPage"] is False:
                return sorted(identifiers)
            cursor = page["pageInfo"]["endCursor"]
            require(isinstance(cursor, str) and cursor, "comment page incomplete; hold")
        raise ValueError("comment inventory incomplete; hold")


class FixtureVerifier:
    """Reads the real fixture, checking the sole preapproved rule change.

    The private setup supplies both approved brief versions and estimates.
    Independent QA must still demonstrate the rule with its own example.
    """
    def __init__(self, linear, *, initial, corrected, time_minutes, xyz, permissions):
        require(isinstance(initial, dict) and isinstance(corrected, dict)
                and initial != corrected and set(initial) == set(corrected)
                and [k for k in initial if initial[k] != corrected[k]] == ["tie_break"],
                "only the approved tie-break delta is in scope")
        require(type(time_minutes) is int and time_minutes > 0 and len(xyz) == 3
                and all(type(x) is int and x in (0, 1, 2, 3, 5) for x in xyz), "approved estimates required")
        self.linear, self.initial, self.corrected = linear, deepcopy(initial), deepcopy(corrected)
        self.reassessment = {"time_minutes": time_minutes, "xyz": list(xyz), "permissions": deepcopy(permissions)}

    def __call__(self, payload, state):
        snapshot = self.linear.read()
        require(snapshot["id"] == state["scope"]["fixture"], "fixture drift")
        document = snapshot["document"]
        brief = document["brief"]
        require(payload["revision"] == digest(canonical(brief)), "fixture revision mismatch")
        if payload["sender"] == "QA" and payload["outcome"] == "CHANGES_REQUESTED":
            require(brief == self.initial, "initial rule changed")
        else:
            require(brief == self.corrected and document["reassessment"] == self.reassessment,
                    "bounded delta and reassessment required")
        require(snapshot["state"]["name"] == "In Progress"
                and [l["name"] for l in snapshot["labels"]
                     if (l.get("parent") or {}).get("name") == "Agent phase"] == ["Idle"],
                "verified waiting phase required")


class ScopedHelper:
    """Agent-invoked tools; no token value is returned to the model or evidence."""
    def __init__(self, *, intent, scope, linear, request, credential, references, verifier,
                 competing_returns=False):
        require(all(intent.get(k) == scope[k] for k in BINDINGS), "helper scope mismatch")
        require(set(references) >= {"issue", "role", "governance"}, "approved references required")
        self.intent, self.scope = deepcopy(intent), deepcopy(scope)
        self.linear, self.request, self._credential = linear, request, credential
        self.references, self.verifier = references, verifier
        require(not competing_returns or intent["role"] == "PLAN", "only PLAN returns may contend")
        self.maximum = 2 if competing_returns else 1
        self.activated, self.submitted, self.failed = False, [], False
        self.receipts = []
        self.reads = set()

    def call(self, operation, arguments):
        require(not self.failed, "helper held")
        try:
            return self._call(operation, arguments)
        except Exception:
            self.failed = True  # Never repeat an uncertain mutation.
            raise

    def authorize(self, operation):
        revision = digest(canonical(self.linear.read()["document"]["brief"]))
        data = {"assignment": self.intent["assignment"], "operation": operation, "revision": revision}
        response = self.request("POST", "/v1/handoffs/helper_authorize", json=data,
                                bearer=self._credential(self.intent["assignment"]))
        require(response["status"] == 200 and response["body"].get("authorized") is True
                and all(response["body"].get(k) == v for k, v in data.items()), "helper authority unavailable; hold")

    def _call(self, operation, arguments):
        require(isinstance(arguments, dict), "tool arguments required")
        if operation == "read_reference":
            require(set(arguments) == {"reference"} and arguments["reference"] in self.references,
                    "unapproved reference")
            key = arguments["reference"]
            value = self.references[key]()  # Retrieve current assigned sources.
            require(isinstance(value, str) and value, "reference unavailable")
            self.reads.add(key)
            return {"reference": key, "content": value}
        if operation == "read_handoff":
            require(arguments == {} and self.intent["winner"], "no incoming handoff")
            comment = self.linear.read_comment(self.intent["winner"])
            require(comment["id"] == self.intent["winner"] and comment["issue"] == self.scope["fixture"]
                    and comment["author"] == self.scope["author"]
                    and digest(comment["body"]) == self.intent["digest"], "incoming handoff changed; hold")
            self.reads.add("handoff")
            return comment
        require({"issue", "role", "governance"} <= self.reads, "read assigned governance first")
        require(not self.intent["winner"] or "handoff" in self.reads, "read winning handoff first")
        if operation == "activate":
            require(arguments == {} and not self.activated, "one activation only")
            self.authorize("activate")
            phase = "Investigating" if self.intent["role"] == "PLAN" else "Verifying"
            self.linear.phase(phase)
            self.activated = True
            return {"active": True, "phase": phase}
        require(self.activated and len(self.submitted) < self.maximum, "inactive or settled helper")
        if operation == "read_fixture":
            require(arguments == {}, "fixed fixture only")
            self.authorize("read_fixture")
            return self.linear.read()
        if operation == "revise_rule":
            require(self.intent["role"] == "PLAN" and arguments == {"tie_break": self.verifier.corrected["tie_break"],
                    "reassessment": self.verifier.reassessment}, "only the approved PLAN delta is permitted")
            self.authorize("revise_rule")
            before = self.linear.read()
            require(before["document"]["brief"] == self.verifier.initial, "initial revision drift")
            document = deepcopy(before["document"])
            document.update(brief=deepcopy(self.verifier.corrected), reassessment=deepcopy(self.verifier.reassessment))
            self.linear.update({"description": canonical(document)})
            after = self.linear.read()
            require(after["document"] == document and after["labels"] == before["labels"]
                    and after["milestone"] == before["milestone"] and after["state"] == before["state"],
                    "rule write readback mismatch; hold")
            return {"revision": digest(canonical(document["brief"]))}
        require(operation == "handoff" and set(arguments) == {"evidence", "rule_example"}, "unapproved operation")
        evidence = arguments["evidence"]
        require(isinstance(evidence, list) and 0 < len(evidence) <= 20
                and all(isinstance(v, str) and 0 < len(v) <= 2048 for v in evidence)
                and sanitize(arguments) == arguments, "sanitized evidence references required")
        index = 2 if self.intent["resume"] else 1 if self.intent["role"] == "PLAN" else 0
        sender, recipient, outcome, action = EDGES[index]
        if index == 2:
            # Keep the independent example as evidence, not an engine-generated
            # answer. Its substantive correctness belongs to the live QA2 gate.
            require(isinstance(arguments["rule_example"], dict) and arguments["rule_example"], "QA rule check required")
        self.authorize("phase_wait")
        self.linear.phase("Idle")
        fixture = self.linear.read()
        payload = {**{k: self.scope[k] for k in BINDINGS}, "assignment": self.intent["assignment"],
                   "session": self.intent["session"], "sender": sender, "recipient": recipient,
                   "outcome": outcome, "action": action, "revision": digest(canonical(fixture["document"]["brief"])),
                   "evidence": evidence}
        self.verifier(payload, {"scope": self.scope})
        require(sanitize(payload) == payload and isinstance(payload["evidence"], list) and payload["evidence"],
                "sanitized evidence references required")
        body = f"[{sender} → {recipient}]\n" + canonical(payload)
        actual_digest = digest(body)
        require(actual_digest not in self.submitted, "distinct competing body required")
        self.submitted.append(actual_digest)  # Before remote write; no blind retry.
        self.authorize("post_outcome")  # Recheck after the waiting-state write/readback.
        identifier = self.linear.post_comment(body)
        returned = self.linear.read_comment(identifier)
        require(returned == {"id": identifier, "body": body, "author": self.scope["author"],
                             "issue": self.scope["fixture"]}, "comment roundtrip mismatch; hold")
        actual_digest = digest(returned["body"])
        response = self.request("POST", "/v1/handoffs/register",
                                json={"comment": identifier, "digest": actual_digest},
                                bearer=self._credential(self.intent["assignment"]))
        require(response["status"] == 200 and response["body"].get("registered") is True
                and response["body"]["digest"] == actual_digest, "registration uncertain; hold")
        self.receipts.append(deepcopy(response["body"]["receipt"]))
        return {"comment": identifier, "digest": actual_digest, "receipt": response["body"]["receipt"],
                "rule_example": deepcopy(arguments["rule_example"])}


class HandoffRuntime:
    """Exactly QA, PLAN, then the retained QA thread; explicit native requests."""
    def __init__(self, rpc, facts, *, authority, scope, private_cwd, helper_factory, emit, clock=time.time):
        require(authority == rpc.authority and authority.get("explicit_trial") is True
                and authority.get("issue") == "LLM-143" and authority.get("attempt") == scope["attempt"]
                and authority.get("revision") and authority.get("reference")
                and authority.get("schema_sha256"), "separate live trial authority required")
        require(facts.get("account_mode") == "chatgpt" and facts.get("ordinary_usage_allowed") is True,
                "included allowance required")
        cwd = Path(private_cwd)
        require(cwd.is_dir() and not list(cwd.iterdir()), "new isolated private runtime directory required")
        self.rpc, self.facts, self.scope = rpc, deepcopy(facts), deepcopy(scope)
        self.initial_comment_url = authority.get("initial_comment_url")
        self.cwd, self.helper_factory, self.emit, self.clock = str(cwd), helper_factory, emit, clock
        self.used, self.threads, self.active = set(), {}, None
        self.held = False
        self.rpc.handler = self.observe

    def event(self, kind, payload):
        a = self.active
        self.emit(sanitize({"id": str(uuid4()), "source": "runtime", "type": kind,
            "severity": "Info", "time": self.clock(), **{k: self.scope[k] for k in BINDINGS},
            "assignment": a["intent"]["assignment"], "thread": a["thread"], "turn": a["turn"], "payload": payload}))

    def settings(self, value):
        effort = self.active["intent"]["effort"]
        require(value.get("model") in (None, MODEL)
                and all(value.get(k) in (None, effort) for k in ("effort", "reasoningEffort")),
                "reported settings mismatch")

    def __call__(self, intent):
        require(not self.held and intent["assignment"] not in self.used and len(self.used) < 3,
                "runtime held or activation repeated")
        require(self.active is None or (self.active["terminal"] and self.active["terminal"]["status"] == "completed"
                and self.active["idle"]), "sender not settled")
        index = len(self.used)
        require(intent["role"] == ("QA", "PLAN", "QA")[index] and intent["resume"] is (index == 2)
                and intent["model"] == MODEL and intent["effort"] == self.scope["efforts"][intent["role"]]
                and all(intent[k] == self.scope[k] for k in BINDINGS), "unapproved activation")
        self.used.add(intent["assignment"])
        self.active = {"intent": deepcopy(intent), "thread": intent["thread"], "turn": None,
                       "started": False, "terminal": None, "idle": False, "seen": {}, "queue": [],
                       "usage": None, "helper": self.helper_factory(deepcopy(intent))}
        try:
            if intent["resume"]:
                require(intent["thread"] == self.threads["QA"], "retained QA thread required")
                response = self.rpc.call("thread/resume", {"threadId": intent["thread"], "model": MODEL, "excludeTurns": True})
                require(response["thread"]["id"] == intent["thread"], "resume mismatch")
            else:
                response = self.rpc.call("thread/start", {"model": MODEL, "allowProviderModelFallback": False,
                    "cwd": self.cwd, "sandbox": "read-only", "approvalPolicy": "never", "ephemeral": False,
                    "baseInstructions": GOVERNANCE + " You are a separate S0 fixture actor. Use only fixture_tool. "
                    "Read assigned issue, role and governance references; activate your own fixture phase. "
                    "Execute the assigned bounded task, hand off through the scoped helper, then end the turn. "
                    "No shell, other tools, delegates, other issue writes, founder actions or recovery.",
                    "dynamicTools": [{"type": "function", "name": "fixture_tool", "description":
                        "Operations: read_reference(reference: issue/role/governance), read_handoff({}), activate({}), "
                        "read_fixture({}), revise_rule(tie_break,reassessment), handoff(evidence,rule_example).",
                        "inputSchema": {"type": "object", "properties": {"operation": {"type": "string"}, "arguments": {"type": "object"}},
                                        "required": ["operation", "arguments"], "additionalProperties": False}}]})
                thread = response["thread"]["id"]
                require(self.active["thread"] in (None, thread) and thread not in self.threads.values(), "new role thread conflict")
                self.active["thread"] = thread
                self.threads[intent["role"]] = thread
            self.settings(response)
            request = {"role": intent["role"], "model": MODEL, "effort": intent["effort"],
                       "thread": self.active["thread"], "assignment": intent["assignment"]}

            def dispatch(value):
                reference = intent.get("comment_url") if intent["winner"] else self.initial_comment_url
                require(isinstance(reference, str) and reference.startswith("https://linear.app/"),
                        "exact authorized addressed comment URL required")
                instruction = GOVERNANCE + " Read " + reference + " and execute only the authorized assignment."
                if intent["winner"]:
                    instruction += REQUEST_REFERENCE + canonical({"intent": intent["id"], "winner": intent["winner"],
                                                                  "digest": intent["digest"]})
                parameters = {"threadId": value["thread"], "model": MODEL, "effort": value["effort"],
                              "input": [{"type": "text", "text": instruction}]}
                proof = request_evidence(parameters) if intent["winner"] else None
                requested_at = self.clock()
                response = self.rpc.call("turn/start", parameters)
                turn = response["turn"]["id"]
                require(self.active["turn"] in (None, turn), "native turn conflict")
                self.active["turn"] = turn
                self.settings(response["turn"])
                if proof is not None:
                    self.event("request", {**proof, "requested_at": requested_at})

            require(guarded_start(self.facts, lambda c: model_page(self.rpc, c), ROLE_PAIRS, request, dispatch),
                    "supported explicit model/effort required")
            deadline = time.monotonic() + 30
            while not self.active["started"]:
                require(time.monotonic() < deadline, "native start missing; hold")
                self.rpc.pump(min(10, max(0.1, deadline - time.monotonic())))
            return {"thread": self.active["thread"], "turn": self.active["turn"], "state": "started"}
        except Exception:
            self.held = True
            raise

    def tool(self, frame):
        p = frame["params"]
        require(p["tool"] == "fixture_tool" and p["turnId"] == self.active["turn"], "unapproved runtime tool")
        arguments = p["arguments"]
        require(set(arguments) == {"operation", "arguments"}, "invalid tool invocation")
        result = self.active["helper"].call(arguments["operation"], arguments["arguments"])
        if arguments["operation"] in ("handoff", "revise_rule", "activate"):
            self.event("helper", {"operation": arguments["operation"], "result": result})
        # The model sees references and safe receipts, never bearer credentials.
        self.rpc.reply(frame["id"], {"success": True, "contentItems": [{"type": "inputText", "text": canonical(result)}]})

    def pump_until_settled(self, timeout=120):
        """Call after the service accepted the launch receipt, not before."""
        require(not self.held and self.active is not None, "runtime inactive")
        try:
            for frame in self.active["queue"]:
                self.tool(frame)
            self.active["queue"] = []
            self.active["acknowledged"] = True
            deadline = time.monotonic() + timeout
            while not (self.active["terminal"] and self.active["idle"]):
                require(time.monotonic() < deadline, "native settlement missing; hold")
                self.rpc.pump(min(30, max(0.1, deadline - time.monotonic())))
            terminal = self.active["terminal"]
            require(terminal["status"] == "completed" and terminal.get("error") is None
                    and self.active["helper"].submitted, "successful handoff and settlement required")
            result = {"assignment": self.active["intent"]["assignment"], "thread": self.active["thread"],
                      "turn": self.active["turn"], "terminal": "completed", "idle": True,
                      "usage": deepcopy(self.active["usage"]),
                      "comments": [r["comment"] for r in self.active["helper"].receipts],
                      "duration": None if terminal.get("durationMs") is None else terminal["durationMs"] / 1000}
            self.event("terminal", {"state": "completed", "usage": result["usage"], "duration": result["duration"]})
            return result
        except Exception:
            self.held = True
            raise

    def observe(self, frame):
        a = self.active
        require(a is not None, "unexpected native activity")
        method, p = frame.get("method"), frame.get("params", {})
        require(method not in ("error", "model/rerouted"), "native error or reroute; hold")
        if method == "thread/started":
            require(a["thread"] in (None, p["thread"]["id"]) and not a["intent"]["resume"], "extra native thread")
            a["thread"] = p["thread"]["id"]
            return
        if "threadId" not in p:
            require("id" not in frame, "unapproved native request")
            return
        require(p["threadId"] == a["thread"], "foreign native thread")
        turn = p.get("turnId") or p.get("turn", {}).get("id")
        if turn is not None:
            require(a["turn"] in (None, turn), "extra native turn")
            a["turn"] = turn
        # Initial idle and settled idle can have identical native bytes. Their
        # turn context differs; deduplicating only by the frame loses settlement.
        key = (canonical(frame), a["turn"])
        if "id" not in frame and key in a["seen"]:
            return
        a["seen"][key] = True
        if method == "turn/started":
            require(not a["started"], "extra native start")
            a["started"] = True
            self.settings(p["turn"])
            self.event("started", {**{k: p["turn"].get(k) for k in ("model", "effort", "reasoningEffort")},
                "native_started_at": p["turn"].get("createdAt", p["turn"].get("startedAt")),
                **({"reservation_receipt": deepcopy(a["intent"]["reservation_receipt"])}
                   if "reservation_receipt" in a["intent"] else {})})
        elif method == "turn/completed":
            require(a["terminal"] in (None, p["turn"]), "conflicting native terminal")
            self.settings(p["turn"])
            a["terminal"] = p["turn"]
            self.event("native_terminal", {"state": p["turn"]["status"], "error": p["turn"].get("error"),
                **{k: p["turn"].get(k) for k in ("model", "effort", "reasoningEffort")}})
        elif method == "thread/status/changed" and p["status"]["type"] == "idle":
            if a["started"]:
                a["idle"] = True
                self.event("idle", {"active_turn": None})
        elif method == "thread/tokenUsage/updated":
            require(turn == a["turn"] and turn is not None, "usage correlation required")
            a["usage"] = deepcopy(p["tokenUsage"]["last"])
            self.event("usage", {"usage": a["usage"]})
        elif method == "thread/settings/updated":
            self.settings(p["threadSettings"])
        elif method == "item/tool/call":
            if a.get("acknowledged"):
                self.tool(frame)
            else:
                a["queue"].append(deepcopy(frame))
        elif "id" in frame:
            raise ValueError("unapproved native request")


class HandoffGateway:
    """Reuse the LLM-142 OAuth/consent/health and gateway transport boundaries."""
    def __init__(self, control, handoff):
        require(control.namespace == handoff.namespace and control.dsn == handoff.dsn
                and all(control.scope[k] == handoff.scope[k] for k in ("issue", "repo", "target")),
                "same approved control scope required")
        self.control, self.handoff = control, handoff
        self.verify_oauth, self.oauth, self.clock = control.verify_oauth, control.oauth, control.clock

    def request(self, method, path, json=None, bearer=None, tls=True):
        if path.startswith("/v1/handoffs/"):
            return self.handoff.request(method, path, json=json, bearer=bearer, tls=tls)
        if path in ("/mcp/start_dt", "/mcp/get_status"):
            try:
                require(tls is True and method == "POST" and isinstance(json, dict), "TLS JSON POST required")
                if path.endswith("start_dt"):
                    expected = {k: self.handoff.scope[k] for k in (*BINDINGS, "repo", "target", "revision")}
                    require(set(json) == {"key", "payload"} and json["payload"] == expected, "start scope mismatch")
                    response = self.handoff.request("POST", path, json={"key": json["key"]}, bearer=bearer)
                    if response["status"] == 200:
                        response["body"].update(command=self.handoff.scope["attempt"], state="Running")
                    return response
                self.control.oauth(bearer, "get_status", self.clock())
                require(json == {"command": self.handoff.scope["attempt"]}, "foreign attempt")
                with self.handoff.connection() as conn:
                    self.control.authorization(conn)
                    self.control.oauth(bearer, "get_status", self.clock())
                    state = self.handoff.state(conn)
                return {"status": 200, "body": {"command": self.handoff.scope["attempt"],
                    "state": "Held" if state["held"] else "Succeeded" if state["version"] == 4 else "Running",
                    "result": self.handoff.snapshot(), "observed_at": self.clock()}}
            except Exception:
                return {"status": 403, "body": {"error": "authorization or scope refused; hold"}}
        return self.control.request(method, path, json=json, bearer=bearer, tls=tls)


def build_handoff_service(control, *, scope, linear, verify_fixture, credential_key, preclaim_observer=None):
    """Trusted setup only; the daemon cannot replace scope, verifier or keys."""
    require(all(scope[k] == control.scope[k] for k in ("issue", "repo", "target")), "scope drift")
    require(isinstance(scope.get("fixture_url"), str) and scope["fixture_url"].startswith("https://linear.app/")
            and linear.fixture == scope["fixture"] and linear.author == scope["author"], "fixed fixture required")

    def guard(conn):
        control.authorization(conn)  # Same database, schema, transaction and lock order.
        control.health(conn, control.current_time())

    def founder(token, operation):
        try:
            return control.oauth(token, operation, control.current_time())
        except Exception:
            raise Denied("founder required") from None

    service = HandoffService(database_url=control.dsn, namespace=control.namespace, scope=scope,
        clock=control.clock, read_comment=linear.read_comment, verify_fixture=verify_fixture,
        credential_key=credential_key, daemon_token=control.token, founder_auth=founder, guard=guard,
        preclaim_observer=preclaim_observer)
    return HandoffGateway(control, service)

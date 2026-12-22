"""The two S0 handoff edges, not a general delivery engine.

Each operation opens an independent PostgreSQL transaction. The attempt row is
the claim boundary; validation before that boundary deliberately takes no lock.
Only digests of assignment credentials and returned comment bodies are stored.
Host factories, not daemon requests, install scope and credential helpers.
"""

from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import hmac
import json
import math
import re
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from s0_contract import MODEL, sanitize

COUNTERS = {key: 0 for key in ("QA>PLAN", "QA1>PLAN", "DEV>QA1", "QA1>DEV",
                              "REV>DEV", "QA2>DEV", "QA2>QA1")}
BINDINGS = ("issue", "dt", "attempt", "workflow", "fixture")
FIELDS = set(BINDINGS) | {"assignment", "session", "sender", "recipient", "outcome",
                          "action", "revision", "evidence"}
EDGES = (("QA", "PLAN", "CHANGES_REQUESTED", "refine"),
         ("PLAN", "QA", "revalidated", "resume"), ("QA", "END", "PASS", "finish"))


def digest(body):
    return sha256(body.encode("utf-8")).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


class Denied(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Denied(reason)


def distinct_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def parse_comment(comment, scope, assignment, revision):
    """The returned UTF-8 body is authoritative; never trust a decoded sidecar."""
    require(isinstance(comment, dict), "comment unavailable")
    require(comment.get("issue") == scope["fixture"] and comment.get("author") == scope["author"],
            "foreign comment")
    require(isinstance(comment.get("id"), str) and bool(comment["id"]), "comment identity missing")
    body = comment.get("body")
    require(isinstance(body, str) and 0 < len(body.encode("utf-8")) <= 65536, "invalid comment body")
    prefix, raw = body.split("\n", 1)
    payload = json.loads(raw, object_pairs_hook=distinct_object,
                         parse_constant=lambda value: (_ for _ in ()).throw(Denied("invalid JSON number")))
    require(isinstance(payload, dict) and set(payload) == FIELDS, "invalid handoff fields")
    require(all(payload.get(k) == scope[k] for k in BINDINGS), "scope mismatch")
    index = assignment["index"]
    sender, recipient, outcome, action = EDGES[index]
    require(prefix == f"[{sender} → {recipient}]", "sender prefix mismatch")
    expected = {"assignment": assignment["assignment"], "session": assignment["session"],
                "sender": sender, "recipient": recipient, "outcome": outcome, "action": action}
    require(all(payload[k] == v for k, v in expected.items()), "unpermitted transition")
    require(assignment["role"] == sender and assignment["thread"] and assignment["turn"],
            "assignment not started")
    require(isinstance(payload["revision"], str)
            and re.fullmatch(r"[0-9a-f]{64}", payload["revision"]), "invalid specification digest")
    require((index == 1 and payload["revision"] != revision)
            or (index != 1 and payload["revision"] == revision), "wrong revision")
    evidence = payload["evidence"]
    require(isinstance(evidence, list) and 0 < len(evidence) <= 20
            and all(isinstance(x, str) and 0 < len(x) <= 2048 for x in evidence), "missing evidence")
    require(sanitize(payload) == payload, "private handoff payload refused")
    # A convenience payload can corroborate, but cannot override, the body.
    require("payload" not in comment or comment["payload"] == payload, "body/payload conflict")
    return payload, digest(body)


class HandoffService:
    def __init__(self, *, database_url, namespace, scope, clock, read_comment,
                 verify_fixture, credential_key, daemon_token, founder_auth, guard=None,
                 preclaim_observer=None):
        require(re.fullmatch(r"[a-z][a-z0-9_]{0,62}", namespace) is not None, "invalid namespace")
        require(all(isinstance(scope.get(k), str) and scope[k] for k in
                    (*BINDINGS, "author", "repo", "target", "revision", "model")), "complete scope required")
        require(scope["workflow"] == "s0.2" and scope["model"] == MODEL
                and scope["efforts"] == {"QA": "high", "PLAN": "medium"}
                and scope["issue"] != scope["fixture"]
                and re.fullmatch(r"[0-9a-f]{64}", scope["revision"]), "unsupported scope")
        require(isinstance(credential_key, bytes) and len(credential_key) >= 32
                and isinstance(daemon_token, str) and bool(daemon_token), "dedicated credentials required")
        require(callable(verify_fixture) and callable(founder_auth), "trusted host boundaries required")
        self.dsn, self.namespace, self.scope = database_url, namespace, deepcopy(scope)
        self.clock, self.read_comment, self.verify_fixture = clock, read_comment, verify_fixture
        self._key, self.daemon_token, self.founder_auth = credential_key, daemon_token, founder_auth
        self.guard = guard or (lambda conn: None)
        self.preclaim_observer = preclaim_observer
        with self.connection() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (namespace,))
            conn.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(namespace)))
            self.search_path(conn)
            conn.execute("""CREATE TABLE IF NOT EXISTS handoff_attempt (
                singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton), body jsonb NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS handoff_credentials (
                assignment text PRIMARY KEY, digest text NOT NULL, revoked boolean NOT NULL DEFAULT false)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS handoff_registrations (
                comment text PRIMARY KEY, assignment text NOT NULL, digest text NOT NULL,
                receipt jsonb NOT NULL, payload jsonb NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS handoff_transitions (
                assignment text PRIMARY KEY, comment text NOT NULL UNIQUE,
                body jsonb NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS handoff_intents (
                id text PRIMARY KEY, assignment text NOT NULL UNIQUE, body jsonb NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS handoff_audit (
                id text PRIMARY KEY, body jsonb NOT NULL)""")
            conn.execute("INSERT INTO handoff_attempt(body) VALUES (%s) ON CONFLICT DO NOTHING",
                         (Jsonb({"scope": self.scope, "active": None, "assignments": [], "version": 0,
                                 "counters": deepcopy(COUNTERS), "transitions": [], "launch_intents": [],
                                 "fixture_revision": scope["revision"], "held": False, "start_key": None}),))
            require(self.state(conn)["scope"] == self.scope, "persisted scope drift")

    def search_path(self, conn):
        conn.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(self.namespace)))

    @contextmanager
    def connection(self):
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5) as conn:
            self.search_path(conn)
            conn.execute("SET LOCAL lock_timeout='10s'")
            yield conn

    def state(self, conn, lock=False):
        row = conn.execute("SELECT body FROM handoff_attempt WHERE singleton" +
                           (" FOR UPDATE" if lock else "")).fetchone()
        require(row is not None and row["body"]["scope"] == self.scope, "persisted scope drift")
        return row["body"]

    def save(self, conn, state):
        conn.execute("UPDATE handoff_attempt SET body=%s WHERE singleton", (Jsonb(state),))
        for intent in state["launch_intents"]:
            conn.execute("""INSERT INTO handoff_intents(id,assignment,body) VALUES (%s,%s,%s)
                ON CONFLICT(id) DO UPDATE SET body=EXCLUDED.body""",
                         (intent["id"], intent["assignment"], Jsonb(intent)))

    def now(self):
        now = self.clock()
        require(type(now) in (float, int) and math.isfinite(now), "invalid service clock")
        return now

    def audit(self, conn, kind, reason, **payload):
        body = {"id": str(uuid4()), "source": "service", "type": kind, "severity": "Info",
                "time": self.now(), **{k: self.scope[k] for k in BINDINGS},
                "payload": {"reason": reason, **payload}}
        conn.execute("INSERT INTO handoff_audit(id,body) VALUES (%s,%s)", (body["id"], Jsonb(sanitize(body))))

    def daemon(self, bearer):
        require(isinstance(bearer, str) and hmac.compare_digest(bearer, self.daemon_token), "daemon required")

    def trusted_credential(self, assignment):
        """Host/runtime-helper only; intentionally absent from the REST surface."""
        material = canonical({"scope": self.scope, "assignment": assignment}).encode()
        return hmac.new(self._key, material, sha256).hexdigest()

    def credential(self, conn, state, assignment, bearer=None):
        row = conn.execute("SELECT * FROM handoff_credentials WHERE assignment=%s", (assignment,)).fetchone()
        require(row is not None and row["revoked"] is False, "credential retired or revoked")
        require(state["active"] is not None and state["active"]["assignment"] == assignment,
                "inactive assignment")
        if bearer is not None:
            require(isinstance(bearer, str) and hmac.compare_digest(row["digest"], digest(bearer)),
                    "assignment credential required")

    def new_assignment(self, conn, state, index, winner=None):
        role = EDGES[index][0]
        prior = state["assignments"][0] if index == 2 else None
        assignment = {"assignment": str(uuid4()), "session": prior["session"] if prior else str(uuid4()),
                      "role": role, "thread": prior["thread"] if prior else None, "turn": None,
                      "index": index, "terminal": None, "idle": False}
        state["assignments"].append(assignment)
        state["active"] = assignment
        token = self.trusted_credential(assignment["assignment"])
        conn.execute("INSERT INTO handoff_credentials(assignment,digest) VALUES (%s,%s)",
                     (assignment["assignment"], digest(token)))
        predecessor = state["assignments"][index - 1]["assignment"] if index else None
        intent = {"id": str(uuid4()), "assignment": assignment["assignment"], "session": assignment["session"],
                  "role": role, "thread": assignment["thread"], "resume": index == 2, "winner": winner,
                  "predecessor": predecessor, "model": MODEL, "effort": self.scope["efforts"][role],
                  "state": "pending", "committed_at": self.now(),
                  **{k: self.scope[k] for k in BINDINGS}}
        if winner and self.scope.get("fixture_url"):
            intent["comment_url"] = self.scope["fixture_url"] + "#comment-" + winner
        state["launch_intents"].append(intent)
        return assignment, intent

    def deny(self, kind, reason):
        with self.connection() as conn:
            self.audit(conn, kind, reason)
        return {"accepted": False, "registered": False, "reason": reason}

    def start(self, key, bearer):
        self.founder_auth(bearer, "start_dt")
        require(isinstance(key, str) and 0 < len(key) <= 200, "start key required")
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            self.founder_auth(bearer, "start_dt")  # Recheck after blocking locks.
            require(not state["held"] and state["version"] == 0, "attempt already started or held")
            state["start_key"] = digest(key)
            self.new_assignment(conn, state, 0)
            state["version"] = 1
            self.save(conn, state)
            self.audit(conn, "authorized", "founder start")
        return {"accepted": True}

    def register(self, identifier, supplied_digest, bearer):
        # Authenticate before using the shared Linear reader. Invalid callers
        # must neither read through that integration nor hold a valid attempt.
        require(isinstance(bearer, str), "assignment credential required")
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            require(not state["held"] and state["active"] is not None, "attempt inactive or held")
            active = state["active"]
            self.credential(conn, state, active["assignment"], bearer)
            try:
                comment = self.read_comment(identifier)
            except Exception:
                raise Denied("required readback unverifiable; hold") from None
            require(comment.get("id") == identifier, "comment readback mismatch")
            payload, actual_digest = parse_comment(comment, self.scope, active, state["fixture_revision"])
            require(isinstance(supplied_digest, str) and hmac.compare_digest(actual_digest, supplied_digest),
                    "returned UTF-8 digest mismatch")
            self.verify_fixture(deepcopy(payload), deepcopy(state))
            old = conn.execute("SELECT * FROM handoff_registrations WHERE comment=%s", (identifier,)).fetchone()
            if old:
                require(old["digest"] == actual_digest and old["payload"] == payload
                        and old["assignment"] == active["assignment"], "registration conflict")
                return {"registered": True, "digest": actual_digest, "receipt": old["receipt"]}
            receipt = {"id": str(uuid4()), "comment": identifier, "digest": actual_digest,
                       "assignment": active["assignment"], "version": state["version"],
                       "time": self.now(), "persisted": True}
            conn.execute("INSERT INTO handoff_registrations VALUES (%s,%s,%s,%s,%s)",
                         (identifier, active["assignment"], actual_digest, Jsonb(receipt), Jsonb(payload)))
            self.audit(conn, "registered", "assignment authenticated", comment=identifier, digest=actual_digest)
        return {"registered": True, "digest": actual_digest, "receipt": receipt}

    def validate_claim(self, conn, state, identifier):
        require(not state["held"] and state["active"] is not None, "attempt inactive or held")
        receipt = conn.execute("SELECT * FROM handoff_registrations WHERE comment=%s", (identifier,)).fetchone()
        require(receipt is not None, "missing registration")
        active = state["active"]
        require(receipt["assignment"] == active["assignment"], "stale assignment")
        self.credential(conn, state, active["assignment"])
        try:
            comment = self.read_comment(identifier)
            require(comment.get("id") == identifier, "comment readback mismatch")
            payload, actual_digest = parse_comment(comment, self.scope, active, state["fixture_revision"])
            require(receipt["digest"] == actual_digest and receipt["payload"] == payload,
                    "registered comment changed")
            self.verify_fixture(deepcopy(payload), deepcopy(state))
        except Exception:
            # A *registered required* handoff became unverifiable. The caller
            # persists HOLD, rather than silently treating that as unrelated noise.
            raise Denied("required readback unverifiable; hold") from None
        return payload, receipt

    def hold(self, reason):
        with self.connection() as conn:
            state = self.state(conn, True)
            state["held"] = True
            self.save(conn, state)
            self.audit(conn, "held", reason)

    def claim(self, identifier, bearer, before_claim=None):
        self.daemon(bearer)
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn)  # No attempt lock during individual validation.
            _, registration = self.validate_claim(conn, state, identifier)
            expected = {"assignment": state["active"]["assignment"], "version": state["version"],
                        "comment": identifier}
            self.audit(conn, "validated", "full individual validation before claim",
                       **expected, digest=registration["digest"])
        observer = before_claim or self.preclaim_observer
        if observer is not None:
            observer(deepcopy(expected))
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            require(state["active"] is not None and state["active"]["assignment"] == expected["assignment"]
                    and state["version"] == expected["version"], "lost conditional claim")
            payload, registration = self.validate_claim(conn, state, identifier)
            active = state["active"]
            index = active["index"]
            transition = {**expected, "digest": registration["digest"], "accepted": True,
                          "transaction": str(uuid4()), "time": self.now(), "outcome": payload["outcome"],
                          "next_assignment": None}
            # Every field below and the uniqueness constraints commit together.
            state["transitions"].append(transition)
            state["version"] += 1
            if index == 0:
                state["counters"]["QA>PLAN"] += 1
            if index == 1:
                state["fixture_revision"] = payload["revision"]
            if index < 2:
                next_assignment, intent = self.new_assignment(conn, state, index + 1, identifier)
                intent["digest"] = registration["digest"]
                transition["next_assignment"] = next_assignment["assignment"]
            else:
                require(active["terminal"] == "completed" and active["idle"] is True,
                        "final sender not settled")
                state["active"] = None
            conn.execute("UPDATE handoff_credentials SET revoked=true WHERE assignment=%s", (active["assignment"],))
            conn.execute("INSERT INTO handoff_transitions VALUES (%s,%s,%s)",
                         (active["assignment"], identifier, Jsonb(transition)))
            self.save(conn, state)
            self.audit(conn, "claimed", "conditional transaction won", **transition)
        return {"accepted": True, "winner": identifier, "transition": transition}

    def reserve(self, bearer):
        self.daemon(bearer)
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            require(not state["held"], "attempt held")
            for intent in state["launch_intents"]:
                if intent["state"] != "pending":
                    continue
                if intent["predecessor"]:
                    sender = next(x for x in state["assignments"] if x["assignment"] == intent["predecessor"])
                    if sender["terminal"] != "completed" or sender["idle"] is not True:
                        return {"intent": None}
                # Durable one-sender reservation. Never reset after lost ACK.
                require(state["active"]["assignment"] == intent["assignment"], "orphan intent")
                intent["state"] = "dispatching"
                intent["reserved_at"] = self.now()
                self.save(conn, state)
                self.audit(conn, "dispatch_reserved", "one sender", intent=intent["id"])
                predecessor_receipt = None if not intent["predecessor"] else {
                    k: sender[k] for k in ("assignment", "thread", "turn", "terminal", "idle")}
                return {"intent": deepcopy(intent), "predecessor_receipt": predecessor_receipt}
            return {"intent": None}

    def launched(self, identifier, receipt, bearer):
        self.daemon(bearer)
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            require(not state["held"], "attempt held")
            intent = next((x for x in state["launch_intents"] if x["id"] == identifier), None)
            require(intent is not None and intent["state"] == "dispatching", "launch not reserved")
            active = state["active"]
            require(active is not None and active["assignment"] == intent["assignment"], "orphan receipt")
            require(isinstance(receipt, dict) and receipt.get("state") == "started"
                    and all(isinstance(receipt.get(k), str) and receipt[k] for k in ("thread", "turn")),
                    "missing native start receipt")
            require((intent["resume"] and receipt["thread"] == intent["thread"])
                    or (not intent["resume"] and all(receipt["thread"] != x["thread"]
                        for x in state["assignments"] if x["assignment"] != active["assignment"])),
                    "thread changed or shared between roles")
            require(all(receipt["turn"] != x["turn"] for x in state["assignments"]), "turn reused")
            active.update(thread=receipt["thread"], turn=receipt["turn"])
            next(x for x in state["assignments"] if x["assignment"] == active["assignment"]).update(active)
            intent.update(state="dispatched", receipt={k: receipt[k] for k in ("thread", "turn", "state")})
            self.save(conn, state)
        return {"accepted": True}

    def settle(self, assignment, thread, turn, terminal, idle, bearer):
        self.daemon(bearer)
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            row = next((x for x in state["assignments"] if x["assignment"] == assignment), None)
            require(row is not None and row["thread"] == thread and row["turn"] == turn and thread and turn,
                    "settlement correlation conflict")
            require(terminal in (None, "completed", "failed", "interrupted") and type(idle) is bool,
                    "invalid settlement")
            require(row["terminal"] in (None, terminal) or terminal is None, "conflicting terminal")
            row["terminal"] = terminal or row["terminal"]
            row["idle"] = row["idle"] or idle
            if row["terminal"] in ("failed", "interrupted"):
                state["held"] = True
            if state["active"] and state["active"]["assignment"] == assignment:
                state["active"] = deepcopy(row)
            self.save(conn, state)
        return {"accepted": True}

    def revoke_credential(self, assignment):
        with self.connection() as conn:
            self.guard(conn)
            self.state(conn, True)  # Same lock order as registration and claim.
            conn.execute("UPDATE handoff_credentials SET revoked=true WHERE assignment=%s", (assignment,))

    def authorize_helper(self, data, bearer):
        require(isinstance(bearer, str) and set(data) == {"assignment", "operation", "revision"},
                "scoped helper authorization required")
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            require(not state["held"] and state["active"] is not None, "inactive or held helper")
            active = state["active"]
            require(data["assignment"] == active["assignment"], "foreign helper assignment")
            self.credential(conn, state, active["assignment"], bearer)
            operation = data["operation"]
            require(operation in ("activate", "read_fixture", "phase_wait", "post_outcome", "revise_rule")
                    and (operation != "revise_rule" or active["index"] == 1), "unpermitted helper operation")
            require(isinstance(data["revision"], str) and re.fullmatch(r"[0-9a-f]{64}", data["revision"]),
                    "helper revision required")
            require(data["revision"] == state["fixture_revision"]
                    or (active["index"] == 1 and operation in ("phase_wait", "post_outcome", "read_fixture")),
                    "helper revision drift")
            self.audit(conn, "helper_authorized", "assignment-bound operation", **data)
            return {"authorized": True, **data, "version": state["version"]}

    def record_events(self, events, bearer):
        self.daemon(bearer)
        require(isinstance(events, list) and 0 < len(events) <= 100, "bounded event batch required")
        with self.connection() as conn:
            self.guard(conn)
            state = self.state(conn, True)
            for event in events:
                require(isinstance(event, dict) and all(event.get(k) == self.scope[k] for k in BINDINGS),
                        "event scope mismatch")
                require(all(k in event for k in ("id", "source", "severity", "type", "time", "payload"))
                        and event["id"] and event["source"] in ("runtime", "daemon")
                        and event["type"] in ("started", "terminal", "native_terminal", "idle", "usage", "helper", "request"),
                        "invalid runtime event")
                require(type(event["time"]) in (int, float) and math.isfinite(event["time"]), "invalid event time")
                assignment = next((x for x in state["assignments"] if x["assignment"] == event.get("assignment")), None)
                require(assignment is not None, "foreign runtime assignment")
                require(all(isinstance(event.get(k), str) and event[k] for k in ("thread", "turn")),
                        "runtime correlation missing")
                require(all(assignment[k] is None or assignment[k] == event[k] for k in ("thread", "turn")),
                        "runtime correlation conflict")
                safe = sanitize(event)
                old = conn.execute("SELECT body FROM handoff_audit WHERE id=%s", (event["id"],)).fetchone()
                require(old is None or old["body"] == safe, "conflicting runtime event")
                conn.execute("INSERT INTO handoff_audit VALUES (%s,%s) ON CONFLICT DO NOTHING", (event["id"], Jsonb(safe)))
        return {"stored": len(events)}

    def snapshot(self):
        with self.connection() as conn:
            state = self.state(conn)
            state["audit"] = [x["body"] for x in conn.execute("SELECT body FROM handoff_audit ORDER BY body->>'time',id")]
            state["receipts"] = [x["receipt"] for x in conn.execute("SELECT receipt FROM handoff_registrations ORDER BY comment")]
            return state

    def request(self, method, path, json=None, bearer=None, tls=True, *, before_claim=None):
        try:
            require(tls is True and isinstance(json if json is not None else {}, dict), "TLS and JSON required")
            data = {} if json is None else json
            if (method, path) == ("POST", "/mcp/start_dt"):
                require(set(data) == {"key"}, "unapproved start fields")
                result = self.start(data["key"], bearer)
            elif (method, path) == ("POST", "/v1/handoffs/register"):
                result = self.register(data["comment"], data["digest"], bearer)
            elif (method, path) == ("POST", "/v1/handoffs/claim"):
                result = self.claim(data["comment"], bearer, before_claim)
            elif (method, path) == ("POST", "/v1/handoffs/reserve"):
                result = self.reserve(bearer)
            elif (method, path) == ("POST", "/v1/handoffs/launched"):
                result = self.launched(data["intent"], data["receipt"], bearer)
            elif (method, path) == ("POST", "/v1/handoffs/settle"):
                result = self.settle(data["assignment"], data["thread"], data["turn"],
                                     data["terminal"], data["idle"], bearer)
            elif (method, path) == ("POST", "/v1/handoffs/hold"):
                self.daemon(bearer)
                self.hold("uncertain daemon operation")
                result = {"held": True}
            elif (method, path) == ("POST", "/v1/handoffs/events"):
                result = self.record_events(data["events"], bearer)
            elif (method, path) == ("POST", "/v1/handoffs/helper_authorize"):
                result = self.authorize_helper(data, bearer)
            elif (method, path) == ("GET", "/v1/handoffs/status"):
                self.daemon(bearer)
                result = self.snapshot()
            else:
                raise Denied("unknown operation")
            return {"status": 200, "body": result}
        except Denied as exc:
            reason = str(exc)
            if reason == "required readback unverifiable; hold":
                self.hold(reason)
            return {"status": 409, "body": self.deny("rejected", reason)}
        except (KeyError, TypeError, ValueError, UnicodeError):
            return {"status": 400, "body": self.deny("rejected", "invalid or unavailable input")}
        except Exception:
            # An uncertain transaction/read must never be retried automatically.
            try:
                self.hold("operation uncertain")
            except Exception:
                pass
            return {"status": 503, "body": {"accepted": False, "registered": False,
                                           "reason": "operation uncertain; hold"}}

    def close(self, drop=False):
        if drop:
            require(self.namespace.startswith(("qa143_", "dev143_")), "only isolated test namespace may be dropped")
            with self.connection() as conn:
                conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(self.namespace)))

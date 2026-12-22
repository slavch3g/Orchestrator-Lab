"""Narrow S0 command service. PostgreSQL owns claims and terminal results.

No provisioning, account mutation, deployment or dispatch occurs on import.
The host supplies an approved scope, verified OAuth adapter and daemon secret.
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

DEFAULTS = {"poll_seconds": 2, "heartbeat_seconds": 15,
            "offline_seconds": 45, "pending_expiry_seconds": 45}
BINDINGS = ("issue", "repo", "target", "permission_digest", "consent", "daemon")
sanitize_event = sanitize


class Refused(Exception):
    def __init__(self, status=403, reason="refused"):
        self.status, self.reason = status, reason


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return sha256(value.encode()).hexdigest()


class CommandService:
    """Independent connection per request; no process-local acceptance lock."""
    def __init__(self, database_url, namespace, clock, verify_oauth, daemon_token, scope, *, _initialization_connection=None):
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", namespace):
            raise ValueError("invalid schema namespace")
        if not isinstance(daemon_token, str) or not daemon_token:
            raise ValueError("dedicated daemon credential required")
        if not all(scope.get(k) for k in (*BINDINGS, "issuer", "audience", "founder")):
            raise ValueError("complete approved scope required")
        self.dsn, self.namespace, self.clock = database_url, namespace, clock
        self.verify_oauth, self.token = verify_oauth, daemon_token
        self.scope = deepcopy(scope)
        if _initialization_connection is None:
            with self.connection() as conn:
                self.initialize(conn)
        else:
            # Bootstrap activation owns this transaction and the same lock order.
            self.initialize(_initialization_connection)

    def initialize(self, conn):
        # Serialize schema bootstrap only, never command effects in Python.
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (self.namespace,))
        conn.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(self.namespace)))
        self.search_path(conn)
        conn.execute("""CREATE TABLE IF NOT EXISTS consent_records (
            reference text PRIMARY KEY, scope jsonb NOT NULL, revoked boolean NOT NULL DEFAULT false)""")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_scope ON consent_records ((true))")
        conn.execute("""CREATE TABLE IF NOT EXISTS daemons (
            id text PRIMARY KEY, heartbeat double precision)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS commands (
            id text PRIMARY KEY, request_key text NOT NULL UNIQUE,
            payload_digest text NOT NULL, payload jsonb NOT NULL,
            attempt text NOT NULL, session text NOT NULL, assignment text NOT NULL,
            state text NOT NULL CHECK(state IN ('Pending','Running','Succeeded','Failed','Expired')),
            created_at double precision NOT NULL, expires_at double precision NOT NULL,
            updated_at double precision NOT NULL, claim_digest text, result jsonb)""")
        # This prototype has one approved daemon/scope and one active probe.
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_running ON commands ((true)) WHERE state = 'Running'")
        conn.execute("""CREATE TABLE IF NOT EXISTS events (
            id text PRIMARY KEY, command text NOT NULL REFERENCES commands(id), body jsonb NOT NULL)""")
        conn.execute("INSERT INTO consent_records(reference,scope) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                     (self.scope["consent"], Jsonb(self.scope)))
        row = conn.execute("SELECT scope FROM consent_records").fetchone()
        if not row or row["scope"] != self.scope:
            raise ValueError("persisted scope drift")
        conn.execute("INSERT INTO daemons(id) VALUES (%s) ON CONFLICT DO NOTHING", (self.scope["daemon"],))

    def search_path(self, conn):
        conn.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(self.namespace)))

    @contextmanager
    def connection(self):
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5) as conn:
            self.search_path(conn)
            yield conn

    def authorization(self, conn):
        row = conn.execute("SELECT * FROM consent_records WHERE reference=%s FOR UPDATE",
                           (self.scope["consent"],)).fetchone()
        if not row or row["revoked"] or row["scope"] != self.scope:
            raise Refused()

    def oauth(self, token, operation, now):
        if not token or hmac.compare_digest(token, self.token):
            raise Refused(401)
        try:
            claims = self.verify_oauth(token)
            valid = (claims["iss"] == self.scope["issuer"]
                     and claims["aud"] == self.scope["audience"]
                     and claims["sub"] == self.scope["founder"]
                     and claims["role"] == "founder" and claims.get("revoked") is False
                     and claims["consent"] == self.scope["consent"]
                     and operation in claims["scopes"]
                     and isinstance(claims["scopes"], list)
                     and type(claims["exp"]) in (int, float) and math.isfinite(claims["exp"])
                     and claims["exp"] > now and claims.get("nbf", now) <= now)
            if not valid:
                raise ValueError()
        except Exception:
            raise Refused(403) from None
        return claims

    def daemon(self, token):
        if not isinstance(token, str) or not hmac.compare_digest(token, self.token):
            raise Refused(401)

    def health(self, conn, now, required=True):
        row = conn.execute("SELECT heartbeat FROM daemons WHERE id=%s FOR UPDATE", (self.scope["daemon"],)).fetchone()
        fresh = row and row["heartbeat"] is not None and 0 <= now - row["heartbeat"] < DEFAULTS["offline_seconds"]
        if required and not fresh:
            raise Refused(503, "daemon unavailable")
        return bool(fresh)

    def expire(self, conn, now):
        conn.execute("UPDATE commands SET state='Expired', updated_at=%s WHERE state='Pending' AND expires_at<=%s", (now, now))

    def current_time(self):
        now = self.clock()
        if type(now) not in (int, float) or not math.isfinite(now):
            raise Refused(503)
        return now

    def event(self, conn, command, kind, now, payload=None, source="service", event_id=None):
        body = {"id": event_id or str(uuid4()), "time": now, "source": source,
                "category": "authorization" if kind == "authorized" else "execution",
                "severity": "Info", "type": kind, "command": command["id"],
                "attempt": command["attempt"], "assignment": command["assignment"],
                "session": command["session"], "issue": self.scope["issue"],
                "daemon": self.scope["daemon"], "payload": payload or {}}
        self.store_event(conn, body)
        return body["id"]

    def store_event(self, conn, event):
        safe = sanitize_event(event)
        old = conn.execute("SELECT body FROM events WHERE id=%s", (safe["id"],)).fetchone()
        if old:
            if old["body"] != safe:
                raise Refused(409, "conflicting event")
            return
        conn.execute("INSERT INTO events(id,command,body) VALUES (%s,%s,%s)",
                     (safe["id"], safe["command"], Jsonb(safe)))

    def request(self, method, path, json=None, bearer=None, tls=True):
        try:
            if tls is not True:
                raise Refused(400, "TLS required")
            now = self.current_time()
            data = {} if json is None else json
            if not isinstance(data, dict):
                raise Refused(400)
            founder = path in ("/mcp/start_dt", "/mcp/get_status")
            founder_expiry = None
            if founder:
                founder_expiry = self.oauth(bearer, path.rsplit("/", 1)[1], now)["exp"]
            else:
                self.daemon(bearer)
            with self.connection() as conn:
                # Consistent lock order also makes revocation/claim linearizable.
                self.authorization(conn)
                now = self.current_time()
                if founder:
                    # The verified token may have expired while consent was locked.
                    founder_expiry = self.oauth(bearer, path.rsplit("/", 1)[1], now)["exp"]
                self.expire(conn, now)
                try:
                    with conn.transaction():
                        result = self.route(conn, method, path, data, now, founder_expiry)
                except Refused as exc:
                    # Preserve expiry even when the requested transition is denied.
                    response = {"status": exc.status, "body": {"error": exc.reason}}
                else:
                    expired_claim = path.endswith("/accept") and result.get("state") == "Expired"
                    response = {"status": 410 if expired_claim else 200, "body": result}
            return response
        except Refused as exc:
            return {"status": exc.status, "body": {"error": exc.reason}}
        except (KeyError, TypeError, ValueError):
            return {"status": 400, "body": {"error": "invalid request"}}
        except psycopg.Error:
            # Never include DSNs, SQL parameters or raw database diagnostics.
            return {"status": 503, "body": {"error": "storage unavailable; hold"}}

    def route(self, conn, method, path, data, now, founder_expiry=None):
        if (method, path) == ("POST", "/v1/daemons/heartbeat"):
            if data.get("daemon") != self.scope["daemon"]:
                raise Refused()
            conn.execute("UPDATE daemons SET heartbeat=%s WHERE id=%s", (now, self.scope["daemon"]))
            return {"time": now}
        if (method, path) == ("POST", "/mcp/start_dt"):
            return self.start(conn, data, now, founder_expiry)
        if (method, path) == ("GET", "/v1/commands/pending"):
            self.expire(conn, now)
            if not self.health(conn, now, required=False):
                return {"commands": []}
            return {"commands": [row["id"] for row in conn.execute("SELECT id FROM commands WHERE state='Pending' ORDER BY created_at,id")]}
        if (method, path) == ("POST", "/mcp/get_status"):
            self.expire(conn, now)
            row = self.command(conn, data["command"])
            events = [e["body"] for e in conn.execute("SELECT body FROM events WHERE command=%s ORDER BY body->>'time',id", (row["id"],))]
            return {"command": row["id"], "attempt": row["attempt"], "state": row["state"],
                    "session": row["session"], "assignment": row["assignment"],
                    "issue": self.scope["issue"], "daemon": self.scope["daemon"],
                    "result": row["result"], "events": events, "updated_at": row["updated_at"],
                    "observed_at": now, "fresh": row["updated_at"] <= now,
                    "daemon_online": self.health(conn, now, required=False)}
        match = re.fullmatch(r"/v1/commands/([^/]+)/(accept|result)", path)
        if method == "POST" and match:
            if data.get("daemon") != self.scope["daemon"]:
                raise Refused()
            self.expire(conn, now)
            if match[2] == "accept":
                return self.accept(conn, match[1], now)
            return self.result(conn, match[1], data, now)
        if (method, path) == ("POST", "/v1/events"):
            events = data["events"]
            if not isinstance(events, list) or len(events) > 100:
                raise Refused(400)
            for event in events:
                row = self.command(conn, event["command"])
                if event.get("daemon") != self.scope["daemon"]:
                    raise Refused()
                for key in ("id", "source", "category", "severity", "type", "time", "payload"):
                    if key not in event:
                        raise Refused(400)
                if (event["source"] not in ("daemon", "runtime")
                        or event["type"] in ("authorized", "pending", "claimed", "persisted")):
                    raise Refused(403)
                for key in ("attempt", "session", "assignment"):
                    if key in event and event[key] != row[key]:
                        raise Refused()
                self.store_event(conn, event)
            return {"stored": len(events)}
        raise Refused(400, "unknown operation")

    def command(self, conn, command_id):
        row = conn.execute("SELECT * FROM commands WHERE id=%s FOR UPDATE", (command_id,)).fetchone()
        if not row:
            raise Refused(403)
        return row

    def start(self, conn, data, now, founder_expiry):
        payload, key = data["payload"], data["key"]
        if not isinstance(key, str) or not 1 <= len(key) <= 200 or not isinstance(payload, dict):
            raise Refused(400)
        expected = {**{k: self.scope[k] for k in BINDINGS}, "role": "QA", "model": MODEL,
                    "effort": "high", "fixture": "readonly-inventory"}
        if (set(payload) != set(expected) | {"challenge"}
                or any(payload.get(k) != v for k, v in expected.items())
                or not isinstance(payload["challenge"], str)
                or not re.fullmatch(r"[A-Za-z0-9:_-]{1,200}", payload["challenge"])):
            raise Refused()
        fingerprint = digest(canonical(payload))
        # Scope and caller are fixed and immutable for this isolated prototype.
        request_key = digest(key)
        old = conn.execute("SELECT * FROM commands WHERE request_key=%s", (request_key,)).fetchone()
        if old:
            if old["payload_digest"] != fingerprint:
                raise Refused(409, "request key conflict")
            self.expire(conn, now)
            old = self.command(conn, old["id"])
            return {"command": old["id"], "state": old["state"]}
        self.health(conn, now)
        # Health acquisition can block too. Both rows are held at this point;
        # recheck the token lifetime and health immediately before insertion.
        now = self.current_time()
        if founder_expiry <= now:
            raise Refused(403)
        self.health(conn, now)
        command = str(uuid4())
        row = conn.execute("""INSERT INTO commands
            (id,request_key,payload_digest,payload,attempt,session,assignment,state,created_at,expires_at,updated_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,'Pending',%s,%s,%s) RETURNING *""",
            (command, request_key, fingerprint, Jsonb(payload), str(uuid4()), str(uuid4()), str(uuid4()),
             now, min(now + DEFAULTS["pending_expiry_seconds"], founder_expiry), now)).fetchone()
        self.event(conn, row, "authorized", now)
        self.event(conn, row, "pending", now)
        return {"command": command, "state": "Pending"}

    def accept(self, conn, command_id, now):
        # Acquire every potentially blocking row lock before sampling transition
        # time. Transaction-start or request-entry time cannot authorize a claim.
        self.health(conn, now, required=False)
        row = self.command(conn, command_id)
        now = self.current_time()
        if row["state"] == "Pending" and row["expires_at"] <= now:
            conn.execute("UPDATE commands SET state='Expired',updated_at=%s WHERE id=%s", (now, command_id))
            # Commit this denial rather than rolling expiry back in the savepoint.
            return {"accepted": False, "state": "Expired"}
        if row["state"] == "Expired":
            return {"accepted": False, "state": "Expired"}
        self.health(conn, now)
        if row["state"] != "Pending":
            return {"accepted": False, "state": row["state"]}
        if conn.execute("SELECT id FROM commands WHERE state='Running'").fetchone():
            raise Refused(409, "another command active")
        claim = str(uuid4())
        changed = conn.execute("""UPDATE commands SET state='Running',claim_digest=%s,updated_at=%s
            WHERE id=%s AND state='Pending' AND expires_at>%s RETURNING *""",
            (digest(claim), now, command_id, now)).fetchone()
        if not changed:
            return {"accepted": False}
        claim_event = self.event(conn, changed, "claimed", now)
        return {"accepted": True, "claim_token": claim, "claim_event": claim_event, "claim_time": now,
                "command": {**row["payload"], "command": command_id, "attempt": row["attempt"],
                            "session": row["session"], "assignment": row["assignment"]}}

    def result(self, conn, command_id, data, now):
        row = self.command(conn, command_id)
        if (row["state"] != "Running" or not isinstance(data.get("claim_token"), str)
                or not hmac.compare_digest(row["claim_digest"], digest(data["claim_token"]))):
            raise Refused(409)
        state, result = data["state"], data["result"]
        if state not in ("Succeeded", "Failed") or not isinstance(result, dict):
            raise Refused(400)
        if state == "Succeeded" and (result.get("state") != "completed"
                or result.get("challenge") != row["payload"]["challenge"]
                or not all(result.get(k) for k in ("thread", "turn", "output"))
                or result.get("error") is not None
                or result.get("model") not in (None, MODEL)
                or result.get("effort") not in (None, "high")):
            raise Refused(400)
        safe = sanitize_event(result)
        conn.execute("UPDATE commands SET state=%s,result=%s,updated_at=%s WHERE id=%s",
                     (state, Jsonb(safe), now, command_id))
        self.event(conn, row, "persisted", now, {"state": state})
        return {"command": command_id, "state": state}

    def revoke_consent(self, reference):
        with self.connection() as conn:
            conn.execute("UPDATE consent_records SET revoked=true WHERE reference=%s", (reference,))

    def close(self, drop=False):
        if drop:
            with self.connection() as conn:
                conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(self.namespace)))


class Trial:
    """DEV-owned test adapter; dispatch alone is synthetic, all service paths are real."""
    defaults = DEFAULTS

    def __init__(self, service, dispatch):
        from s0_daemon import Poller
        self.service = service
        self.poller = Poller(service.request, service.token, service.scope["daemon"], dispatch, service.clock)

    def request(self, *args, **kwargs):
        return self.service.request(*args, **kwargs)

    def poll_once(self, deliveries=None):
        return self.poller.poll_once(deliveries)

    def revoke_consent(self, reference):
        self.service.revoke_consent(reference)

    def close(self, drop=False):
        self.service.close(drop)


def open_trial(*, database_url, namespace, clock, dispatch, verify_oauth, daemon_token, scope):
    return Trial(CommandService(database_url, namespace, clock, verify_oauth, daemon_token, scope), dispatch)


# Preserve the small executable QA contract without making the daemon import storage.
from s0_daemon import UncertainDispatch  # noqa: E402
from s0_evidence import assess_trial  # noqa: E402

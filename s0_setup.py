"""Opt-in first-consent startup. The operator handle is never an HTTP endpoint.

Only discovery/handshake is available before private founder confirmation. No
credential is persisted as evidence; a bounded volatile credential permits a
fresh provider check at confirmation, without asking the client to export it.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass
import json
import math
import re
import threading
import time
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from starlette.responses import JSONResponse

from s0_control import BINDINGS, CommandService, canonical, digest
from s0_gateway import JWTClaimsVerifier, create_gateway, https_url
from s0_workos import WorkOSClaimsVerifier, WorkOSClientConfig, WorkOSIntrospection, issuer_origin

_entered_bound = ContextVar("first_consent_entered_bound", default=False)
_GRANT = ("iss", "aud", "sub", "sid", "client_id")


@dataclass(frozen=True, repr=False)
class PreparedGateway:
    app: object
    operator: object


class FirstConsent:
    """Private host object: never register its methods as tools or REST routes."""
    def __init__(self, *, database_url, namespace, daemon_token, scope, public_url,
                 authorization_server, jwks_uri, introspection_client_id, client_mode,
                 introspection_client_secret, introspection_timeout=3.0, clock=time.time):
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", namespace):
            raise ValueError("invalid schema namespace")
        if not isinstance(daemon_token, str) or not daemon_token:
            raise ValueError("dedicated daemon credential required")
        required = (set(BINDINGS) - {"consent"}) | {"issuer", "audience"}
        if set(scope) != required or any(not isinstance(scope[k], str) or not scope[k] for k in required):
            raise ValueError("setup requires the fixed trial scope without invented identity or grant")
        origin = issuer_origin(scope["issuer"])
        public_url = https_url(public_url)
        if (scope["audience"] != public_url + "/mcp" or authorization_server != scope["issuer"]
                or jwks_uri != origin + "/oauth2/jwks"):
            raise ValueError("exact issuer, discovery and resource binding required")
        # Token-client ID does not exist yet. Only the operator's explicit
        # introspection application selects this fixed provider credential.
        if client_mode not in ("first_party_public", "own_confidential"):
            raise ValueError("explicit supported client mode required")
        self.http = WorkOSIntrospection(issuer=scope["issuer"],
            introspection_client_id=introspection_client_id,
            client_secret=introspection_client_secret, timeout=introspection_timeout)
        self.signed = JWTClaimsVerifier(jwks_uri=jwks_uri, issuer=scope["issuer"], audience=scope["audience"])
        self.dsn, self.namespace, self.token, self.clock = database_url, namespace, daemon_token, clock
        self.base = deepcopy(scope)
        self.plan = {"scope": self.base, "public_url": public_url,
            "authorization_server": authorization_server, "jwks_uri": jwks_uri,
            "introspection_client_id": introspection_client_id, "client_mode": client_mode}
        self.backend = None
        self._credentials, self._credential_lock = {}, threading.Lock()
        with self.connection() as conn:
            self.lock(conn)
            conn.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(namespace)))
            self.path(conn)
            existing = conn.execute("SELECT to_regclass('first_consent') AS setup, to_regclass('consent_records') AS normal").fetchone()
            if existing["normal"] and not existing["setup"]:
                raise ValueError("normal namespaces cannot be silently converted to setup")
            conn.execute("""CREATE TABLE IF NOT EXISTS first_consent (
                singleton boolean PRIMARY KEY CHECK(singleton), plan jsonb NOT NULL,
                pending jsonb NOT NULL, binding jsonb, approval_reference text, activated_at double precision)""")
            conn.execute("INSERT INTO first_consent VALUES (true,%s,'[]',NULL,NULL,NULL) ON CONFLICT DO NOTHING", (Jsonb(self.plan),))
            row = self.row(conn)
            if row["plan"] != self.plan:
                raise ValueError("persisted setup plan drift")
            if row["binding"]:
                self.backend = self.service(row["binding"], conn)

    def path(self, conn):
        conn.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(self.namespace)))

    @contextmanager
    def connection(self):
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5) as conn:
            self.path(conn)
            yield conn

    def lock(self, conn):
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (self.namespace,))

    def row(self, conn):
        return conn.execute("SELECT * FROM first_consent WHERE singleton FOR UPDATE").fetchone()

    def now(self):
        now = self.clock()
        if type(now) not in (int, float) or not math.isfinite(now):
            raise ValueError("valid setup clock required")
        return now

    def verifier(self, grant):
        clients = WorkOSClientConfig(grant["client_id"], self.plan["introspection_client_id"], self.plan["client_mode"])
        bound = {**self.base, "founder": grant["sub"], "consent": grant["sid"], "client_id": grant["client_id"]}
        return WorkOSClaimsVerifier(self.signed, self.http, scope=bound, clients=clients, clock=self.clock)

    def verified(self, token):
        if not isinstance(token, str) or not 1 <= len(token) <= 16384 or token == self.token:
            raise ValueError("eligible access token required")
        signed = self.signed(token)
        grant = {k: signed.get(k) for k in _GRANT}
        if any(not isinstance(v, str) or not v or len(v) > 2048 for v in grant.values()):
            raise ValueError("complete signed grant required")
        claims = self.verifier(grant)(token)
        if (claims.get("role") != "founder" or not {"start_dt", "get_status"} <= set(claims["scopes"])
                or claims.get("nbf", self.now()) > self.now()):
            raise ValueError("founder role and both trial scopes required")
        return grant, claims

    def service(self, grant, conn):
        scope = {**self.base, "founder": grant["sub"], "consent": grant["sid"], "client_id": grant["client_id"]}
        return CommandService(self.dsn, self.namespace, self.clock, self.verifier(grant), self.token,
                              scope, _initialization_connection=conn)

    @staticmethod
    def proof(claims):
        return {"jti": claims["jti"], "exp": claims["exp"], "role": claims["role"],
                "scopes": sorted(claims["scopes"])}

    def forget_credentials(self):
        with self._credential_lock:
            for entry in self._credentials.values():
                entry[3].cancel()
            self._credentials.clear()

    def remember(self, key, token, evidence, now):
        # Timers erase idle credentials too; expiry never relies on another call.
        with self._credential_lock:
            for old_key, old in list(self._credentials.items()):
                if old[1] <= now or old_key == key:
                    old[3].cancel()
                    del self._credentials[old_key]
            entry = [token, evidence["deadline"], evidence["id"], None]
            def erase():
                with self._credential_lock:
                    if self._credentials.get(key) is entry:
                        del self._credentials[key]
            timer = threading.Timer(max(0, evidence["deadline"] - now), erase)
            timer.daemon = True
            entry[3] = timer
            self._credentials[key] = entry
            timer.start()

    def verify_oauth(self, token):
        if self.backend:
            return self.backend.verify_oauth(token)
        grant, claims = self.verified(token)
        fingerprint = digest(canonical(grant))
        with self.connection() as conn:
            row = self.row(conn)
            if row["binding"]:
                # A concurrent approval does not upgrade this setup request.
                raise ValueError("fresh authorized request required")
            pending = row["pending"]
            old = next((p for p in pending if p["grant"] == grant), None)
            if old and old["state"] == "Rejected":
                raise ValueError("grant rejected by operator")
            now = self.now()
            proof = self.proof(claims)
            if old and old["proof"] == proof:
                if old["deadline"] <= now:
                    raise ValueError("fresh grant evidence required")
                evidence = old
            else:
                if old:
                    pending.remove(old)
                if len(pending) >= 8:
                    raise ValueError("private pending evidence limit reached; hold")
                evidence = {"id": uuid4().hex, "grant": grant, "proof": proof, "state": "Pending",
                            "observed_at": now, "deadline": min(now + 45, claims["exp"])}
                pending.append(evidence)
                conn.execute("UPDATE first_consent SET pending=%s WHERE singleton", (Jsonb(pending),))
            # The credential is transient input to a fresh check, never evidence.
            self.remember(fingerprint, token, evidence, now)
        return claims

    def oauth(self, token, operation, now):
        if self.backend:
            return self.backend.oauth(token, operation, now)
        return self.verify_oauth(token)  # Authenticates handshake, grants no operation.

    def request(self, *args, **kwargs):
        if not self.backend or not _entered_bound.get():
            return {"status": 403, "body": {"error": "setup locked; fresh authorized request required"}}
        return self.backend.request(*args, **kwargs)

    def pending_evidence(self):
        with self.connection() as conn:
            evidence = deepcopy(self.row(conn)["pending"])
        now = self.now()
        for item in evidence:
            if item["state"] == "Pending" and item["deadline"] <= now:
                item["state"] = "Stale"
        return evidence

    def reject(self, evidence):
        with self.connection() as conn:
            row = self.row(conn)
            if row["binding"] or evidence not in row["pending"]:
                raise ValueError("pending evidence changed or scope already bound")
            pending = row["pending"]
            pending[pending.index(evidence)] = {**evidence, "state": "Rejected"}
            conn.execute("UPDATE first_consent SET pending=%s WHERE singleton", (Jsonb(pending),))
        with self._credential_lock:
            entry = self._credentials.pop(digest(canonical(evidence["grant"])), None)
            if entry:
                entry[3].cancel()

    def approve(self, evidence, *, founder_approved=False, registration_confirmed=False, approval_reference=None):
        """Trusted private operator only, after out-of-band exact-grant approval.

        registration_confirmed attests the configured client mode and same-env
        relationship were independently verified. These flags are not public auth.
        """
        if (founder_approved is not True or registration_confirmed is not True
                or not isinstance(approval_reference, str) or not 1 <= len(approval_reference) <= 256):
            raise ValueError("explicit founder and registration confirmation required")
        with self.connection() as conn:
            # Same order as normal schema initialization; one atomic activation.
            self.lock(conn)
            row = self.row(conn)
            if row["binding"] or evidence not in row["pending"] or evidence["state"] != "Pending":
                raise ValueError("pending evidence changed or scope already bound")
            with self._credential_lock:
                credential = self._credentials.get(digest(canonical(evidence["grant"])))
            if (not credential or credential[1] <= self.now() or credential[2] != evidence["id"]
                    or evidence["deadline"] <= self.now()):
                raise ValueError("fresh eligible handshake required")
            grant, claims = self.verified(credential[0])  # Fresh current check under activation lock.
            if (grant != evidence["grant"] or self.proof(claims) != evidence["proof"]
                    or evidence["deadline"] <= self.now()):
                raise ValueError("stale or conflicting approval evidence")
            service = self.service(grant, conn)
            if evidence["deadline"] <= self.now():
                raise ValueError("approval evidence expired during activation")
            conn.execute("""UPDATE first_consent SET binding=%s, pending='[]',
                approval_reference=%s, activated_at=%s WHERE singleton AND binding IS NULL""",
                (Jsonb(grant), approval_reference, self.now()))
        # Publish only after commit; in-flight setup requests remain locked.
        self.backend = service
        self.forget_credentials()
        return deepcopy(grant)


class SetupBoundary:
    def __init__(self, app, operator):
        self.app, self.operator = app, operator

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            async def lifecycle_send(message):
                if message["type"] in ("lifespan.shutdown.complete", "lifespan.shutdown.failed"):
                    self.operator.forget_credentials()
                await send(message)
            return await self.app(scope, receive, lifecycle_send)
        bound = self.operator.backend is not None
        context = _entered_bound.set(bound)
        try:
            if not bound and scope["path"] == "/mcp" and scope["method"] == "POST":
                body = bytearray()
                while True:
                    message = await receive()
                    if message["type"] != "http.request":
                        return
                    body.extend(message.get("body", b""))
                    if len(body) > 32768:
                        break
                    if not message.get("more_body"):
                        break
                try:
                    data = json.loads(body)
                    method = data["method"]
                    # Preserve native OAuth challenges/version fallback and the
                    # metadata lists this fixed gateway's MCP stack advertises.
                    # No resource reads, prompt execution or operational calls.
                    allowed = method in ("server/discover", "initialize", "notifications/initialized", "ping",
                                         "tools/list", "resources/list", "resources/templates/list", "prompts/list")
                    # Only a separately authorized read-only setup attempt may be
                    # needed to trigger sign-in. It can disclose no command data.
                    readonly = method == "tools/call" and data.get("params", {}).get("name") == "get_status"
                    if not (allowed or readonly) or len(body) > 32768:
                        raise ValueError()
                except (ValueError, KeyError, TypeError, AttributeError):
                    await JSONResponse({"error": "setup locked"}, status_code=403)(scope, receive, send)
                    return
                delivered = False
                async def replay():
                    nonlocal delivered
                    if not delivered:
                        delivered = True
                        return {"type": "http.request", "body": bytes(body), "more_body": False}
                    return await receive()
                await self.app(scope, replay, send)
            else:
                await self.app(scope, receive, send)
        finally:
            _entered_bound.reset(context)


def prepare_first_consent_gateway(**configuration):
    """Explicit alternative to strict normal startup; returns app + private handle."""
    operator = FirstConsent(**configuration)
    app = create_gateway(operator, public_url=configuration["public_url"],
                         authorization_server=configuration["authorization_server"])
    return PreparedGateway(SetupBoundary(app, operator), operator)

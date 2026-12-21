"""First-consent regressions: synthetic provider, real disposable PostgreSQL."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
import time
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import rsa
import httpx
import jwt
import psycopg
from psycopg import sql
from starlette.testclient import TestClient

from s0_control import CommandService
from s0_daemon import Poller
from s0_gateway import build_approved_gateway
from s0_setup import FirstConsent, prepare_first_consent_gateway
from s0_workos import WorkOSClientConfig
from support import PAYLOAD, SCOPE


class FirstConsentChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.foreign_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.dsn = os.environ.get("S0_QA_DATABASE_URL", "")
        parsed = urlsplit(self.dsn)
        if (os.environ.get("S0_QA_DISPOSABLE") != "1" or parsed.hostname not in ("127.0.0.1", "localhost", "postgres")
                or parsed.path != "/s0_qa" or parsed.scheme not in ("postgresql", "postgres")):
            raise ValueError("explicit disposable PostgreSQL required")
        self.namespace = "dev_" + uuid4().hex
        self.addCleanup(self.drop)
        self.now, self.calls, self.starts = time.time(), [], []
        self.base = {k: v for k, v in SCOPE.items() if k not in ("founder", "consent")}
        self.base.update(issuer="https://identity.invalid/", audience="https://control.invalid/mcp")
        self.config = dict(database_url=self.dsn, namespace=self.namespace, daemon_token="daemon-token",
            scope=self.base, public_url="https://control.invalid", authorization_server=self.base["issuer"],
            jwks_uri="https://identity.invalid/oauth2/jwks", introspection_client_id="synthetic-first-party",
            client_mode="first_party_public", introspection_client_secret="synthetic-secret", clock=lambda: self.now)
        self.prepared = prepare_first_consent_gateway(**self.config)
        self.op = self.prepared.operator
        self.configure_provider(self.op)
        self.client = TestClient(self.prepared.app, base_url="https://control.invalid")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.native = dict(iss=self.base["issuer"], aud=self.base["audience"], sub="synthetic-founder",
            sid="synthetic-first-consent", client_id="synthetic-public-client", jti="synthetic-token",
            scope="start_dt get_status", role="founder", iat=int(self.now) - 1, exp=int(self.now) + 600)
        self.overrides, self.delay, self.failure = {}, 0, None
        self.token = self.sign()

    def drop(self):
        with psycopg.connect(self.dsn) as conn:
            conn.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(self.namespace)))

    def configure_provider(self, op):
        resolver = patch.object(op.signed.jwks, "get_signing_key_from_jwt",
            return_value=SimpleNamespace(key=self.key.public_key()))
        resolver.start()
        self.addCleanup(resolver.stop)
        op.http.transport = httpx.MockTransport(self.provider)
        self.addCleanup(op.forget_credentials)

    async def provider(self, request):
        fields = parse_qs(request.content.decode())
        self.calls.append(fields)
        if self.failure:
            raise self.failure
        if self.delay:
            await asyncio.sleep(self.delay)
        # Synthetic provider only: echo the fixture's claims as its current record.
        claims = jwt.decode(fields["token"][0], options={"verify_signature": False})
        current = {k: claims[k] for k in ("iss", "aud", "sub", "sid", "client_id", "jti", "exp") if k in claims}
        current.update(active=True, token_type="access_token")
        current.update(self.overrides)
        current = {k: v for k, v in current.items() if v is not None}
        return httpx.Response(200, json=current)

    def sign(self, changes=None, key=None):
        return jwt.encode({**self.native, **(changes or {})}, key or self.key, algorithm="RS256")

    def rpc(self, method="initialize", params=None, token=True, client=None):
        headers = {"Accept": "application/json, text/event-stream"}
        if token:
            headers["Authorization"] = "Bearer " + (self.token if token is True else token)
        return (client or self.client).post("/mcp", json={"jsonrpc": "2.0", "id": 1,
            "method": method, "params": params or {"protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "synthetic-client", "version": "1"}}}, headers=headers)

    def tool(self, name, arguments, **kwargs):
        return self.rpc("tools/call", {"name": name, "arguments": arguments}, **kwargs)

    def observe(self, token=True):
        response = self.rpc(token=token)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("result", response.json())
        return self.op.pending_evidence()[-1]

    def approve(self, evidence=None, **changes):
        args = dict(founder_approved=True, registration_confirmed=True, approval_reference="synthetic-private-approval")
        args.update(changes)
        return self.op.approve(evidence or self.op.pending_evidence()[-1], **args)

    def tables(self):
        with self.op.connection() as conn:
            return {r["tablename"] for r in conn.execute("SELECT tablename FROM pg_tables WHERE schemaname=%s", (self.namespace,))}

    def assert_locked(self):
        self.assertIsNone(self.op.backend)
        self.assertEqual(self.tables(), {"first_consent"})
        self.assertEqual(self.starts, [])

    def test_empty_namespace_can_discover_and_challenge_without_inventing_a_grant(self):
        self.assert_locked()
        for path in ("/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/mcp"):
            metadata = self.client.get(path).json()
            self.assertEqual(metadata["authorization_servers"], [self.base["issuer"]])
            self.assertEqual(metadata["resource"], self.base["audience"])
        response = self.rpc("tools/list", token=False)
        self.assertEqual(response.status_code, 401)
        self.assertIn('resource_metadata="https://control.invalid/.well-known/oauth-protected-resource/mcp"', response.headers["www-authenticate"])
        self.assertEqual(self.op.pending_evidence(), [])
        self.assertEqual(self.calls, [])
        self.assert_locked()

    def test_handshake_pending_and_readonly_setup_attempt_disclose_no_status_or_effects(self):
        evidence = self.observe()
        notification = self.client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"},
            headers={"Authorization": "Bearer " + self.token, "Accept": "application/json, text/event-stream"})
        self.assertEqual(notification.status_code, 202)
        self.assertEqual(self.rpc("ping").json()["result"], {})
        listing = self.rpc("tools/list").json()["result"]["tools"]
        self.assertEqual({t["name"] for t in listing}, {"start_dt", "get_status"})
        response = self.tool("get_status", {"command": "synthetic-unknown"})
        self.assertTrue(response.json()["result"]["isError"])
        self.assertNotIn("observed_at", response.text)
        self.assertEqual(self.tool("start_dt", {"key": "never-setup", "payload": PAYLOAD}).status_code, 403)
        for route in ("/v1/daemons/heartbeat", "/v1/commands/poll", "/v1/setup/approve", "/activate"):
            response = self.client.post(route, json={"daemon": "daemon-a"}, headers={"Authorization": "Bearer daemon-token"})
            self.assertIn(response.status_code, (403, 404))
        self.assertEqual(self.op.pending_evidence(), [evidence])
        self.assert_locked()
        with self.op.connection() as conn:
            stored = json.dumps(conn.execute("SELECT * FROM first_consent").fetchall())
        self.assertNotIn(self.token, stored)
        self.assertNotIn("synthetic-secret", stored)
        self.assertNotIn("synthetic-secret", repr(self.prepared))
        self.assertEqual(set(evidence["grant"]), {"iss", "aud", "sub", "sid", "client_id"})

    def test_start_is_never_an_oauth_setup_trigger(self):
        response = self.tool("start_dt", {"key": "never-setup", "payload": PAYLOAD}, token=False)
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("www-authenticate", response.headers)
        self.assertEqual(self.op.pending_evidence(), [])
        self.assert_locked()

    def test_explicit_exact_founder_and_registration_confirmation_required(self):
        evidence = self.observe()
        for changes in ({"founder_approved": False}, {"registration_confirmed": False}, {"approval_reference": None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.approve(evidence, **changes)
            self.assert_locked()
        for field in ("sub", "sid", "client_id", "iss", "aud"):
            wrong = deepcopy(evidence)
            wrong["grant"][field] = "synthetic-foreign"
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.approve(wrong)
            self.assert_locked()

    def test_wrong_signature_role_scopes_issuer_audience_and_daemon_have_zero_effects(self):
        for change in ({"role": "agent"}, {"scope": "get_status"}, {"exp": 1},
                       {"aud": "synthetic-other"}, {"iss": "https://identity.invalid"},
                       {"sid": None}, {"client_id": "synthetic-first-party"}, {"sub": None}):
            with self.subTest(change=change):
                self.assertEqual(self.rpc(token=self.sign(change)).status_code, 401)
                self.assertEqual(self.op.pending_evidence(), [])
                self.assert_locked()
        for token in (self.sign(key=self.foreign_key), "daemon-token"):
            self.assertEqual(self.rpc(token=token).status_code, 401)
            self.assert_locked()

    def test_missing_conflicting_revoked_and_timeout_provider_evidence_stays_locked(self):
        for field in ("iss", "aud", "sub", "sid", "client_id", "jti", "exp", "active", "token_type"):
            for value in (None, False if field == "active" else "synthetic-foreign"):
                self.overrides = {field: value}
                with self.subTest(field=field, value=value):
                    self.assertEqual(self.rpc().status_code, 401)
                    self.assert_locked()
        self.overrides = {}
        self.op.http.timeout, self.delay = .02, 60
        started = time.monotonic()
        self.assertEqual(self.rpc().status_code, 401)
        self.assertLess(time.monotonic() - started, 1)
        self.assertEqual(self.op.pending_evidence(), [])
        self.assert_locked()

    def test_rejection_persists_and_is_never_adopted_again(self):
        evidence = self.observe()
        self.op.reject(evidence)
        self.assertEqual(self.op.pending_evidence()[0]["state"], "Rejected")
        with self.assertRaises(ValueError):
            self.approve(evidence)
        self.assertEqual(self.rpc().status_code, 401)
        reopened = FirstConsent(**self.config)
        self.configure_provider(reopened)
        with self.assertRaises(ValueError):
            reopened.verify_oauth(self.token)
        self.assert_locked()

    def test_stale_evidence_or_lost_volatile_credential_requires_fresh_handshake(self):
        evidence = self.observe()
        reopened = FirstConsent(**self.config)
        self.configure_provider(reopened)
        with self.assertRaises(ValueError):
            reopened.approve(evidence, founder_approved=True, registration_confirmed=True, approval_reference="synthetic")
        self.now += 45
        with self.assertRaises(ValueError):
            self.approve(evidence)
        self.assertEqual(self.op.pending_evidence()[0]["state"], "Stale")
        self.assertEqual(self.rpc().status_code, 401)
        self.assert_locked()
        self.token = self.sign({"jti": "synthetic-fresh-token"})
        fresh = self.observe()
        self.assertNotEqual(fresh["id"], evidence["id"])
        self.approve(fresh)

    def test_confirmation_rechecks_revoked_conflicting_and_timed_out_grant(self):
        evidence = self.observe()
        for override in ({"active": False}, {"sid": "synthetic-foreign"}, {"client_id": None}):
            self.overrides = override
            with self.subTest(override=override), self.assertRaises(ValueError):
                self.approve(evidence)
            self.assert_locked()
        self.overrides, self.op.http.timeout, self.delay = {}, .02, 60
        with self.assertRaises(ValueError):
            self.approve(evidence)
        self.assert_locked()

    def test_multiple_candidates_are_never_automatically_selected(self):
        first = self.observe()
        second = self.observe(self.sign({"sub": "synthetic-other-founder", "sid": "synthetic-other-consent"}))
        self.assertEqual(len(self.op.pending_evidence()), 2)
        self.assert_locked()
        self.approve(first)
        self.assertEqual(self.op.backend.scope["founder"], first["grant"]["sub"])
        with self.assertRaises(ValueError):
            self.approve(second)
        self.assertEqual(self.rpc(token=self.sign({"sub": second["grant"]["sub"], "sid": second["grant"]["sid"]})).status_code, 401)

    def test_pending_storage_and_volatile_credentials_are_bounded(self):
        for i in range(8):
            self.observe(self.sign({"sid": "synthetic-consent-" + str(i)}))
        self.assertEqual(self.rpc(token=self.sign({"sid": "synthetic-over-limit"})).status_code, 401)
        self.assertEqual(len(self.op.pending_evidence()), 8)
        self.assertLessEqual(len(self.op._credentials), 8)
        self.assert_locked()

    def test_atomic_confirmation_and_storage_rollback(self):
        evidence = self.observe()
        initialize = CommandService.initialize
        def fail_after_schema(service, conn):
            initialize(service, conn)
            raise ValueError("synthetic initialization failure")
        with patch.object(CommandService, "initialize", fail_after_schema), self.assertRaises(ValueError):
            self.approve(evidence)
        self.assert_locked()
        with ThreadPoolExecutor(max_workers=2) as pool:
            def approve_once(_):
                try:
                    self.approve(evidence)
                    return True
                except ValueError:
                    return False
            self.assertEqual(sorted(pool.map(approve_once, range(2))), [False, True])
        with self.op.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM consent_records").fetchone()["n"], 1)
            row = self.op.row(conn)
            self.assertEqual(row["binding"], evidence["grant"])
            self.assertEqual(row["pending"], [])
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM commands").fetchone()["n"], 0)

    def test_no_setup_request_replay_when_confirmation_races_handshake(self):
        evidence = self.observe()
        original = self.op.verify_oauth
        activated = False
        def racing(token):
            nonlocal activated
            claims = original(token)
            if not activated:
                activated = True
                self.approve(evidence)
            return claims
        with patch.object(self.op, "verify_oauth", side_effect=racing):
            response = self.tool("get_status", {"command": "synthetic-secret-command"})
        self.assertTrue(response.json()["result"]["isError"])
        with self.op.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM commands").fetchone()["n"], 0)
            self.assertEqual(conn.execute("SELECT heartbeat FROM daemons").fetchone()["heartbeat"], None)

    def test_one_running_gateway_activates_without_restart_and_persists_both_operations(self):
        evidence = self.observe()
        self.approve(evidence)
        response = self.client.post("/v1/daemons/heartbeat", json={"daemon": "daemon-a"},
            headers={"Authorization": "Bearer daemon-token"})
        self.assertEqual(response.status_code, 200)
        payload = {**PAYLOAD, "consent": evidence["grant"]["sid"]}
        started = self.tool("start_dt", {"key": "synthetic-key", "payload": payload}).json()["result"]
        self.assertNotEqual(started.get("isError"), True)
        command = started["structuredContent"]["command"]
        def dispatch(data):
            self.starts.append(data)
            return {"thread": "synthetic-thread", "turn": "synthetic-turn", "state": "completed",
                "challenge": data["challenge"], "output": data["challenge"] + ": 2", "model": None,
                "effort": None, "usage": None, "duration": None}
        daemon_routes = []
        def gateway_request(method, path, json=None, bearer=None, tls=True):
            daemon_routes.append(path)
            response = self.client.request(method, path, json=json,
                headers={"Authorization": "Bearer " + bearer})
            return {"status": response.status_code, "body": response.json()}
        poller = Poller(gateway_request, "daemon-token", "daemon-a", dispatch, lambda: self.now)
        poller.poll_once()
        poller.poll_once([command, command])
        self.assertIn("/v1/commands/pending", daemon_routes)
        self.assertIn("/v1/commands/" + command + "/accept", daemon_routes)
        self.assertIn("/v1/commands/" + command + "/result", daemon_routes)
        self.assertEqual(len(self.starts), 1)
        status = self.tool("get_status", {"command": command}).json()["result"]["structuredContent"]
        self.assertEqual(status["state"], "Succeeded")
        again = self.tool("start_dt", {"key": "synthetic-key", "payload": payload}).json()["result"]["structuredContent"]
        self.assertEqual(again["command"], command)
        self.assertEqual(len(self.starts), 1)
        reopened = prepare_first_consent_gateway(**self.config)
        self.configure_provider(reopened.operator)
        with TestClient(reopened.app, base_url="https://control.invalid") as client:
            persisted = self.tool("get_status", {"command": command}, client=client).json()["result"]["structuredContent"]
            self.assertEqual(persisted["state"], "Succeeded")
        with self.assertRaises(ValueError):
            self.approve(evidence)
        def effects():
            with self.op.connection() as conn:
                return tuple(conn.execute("SELECT row_to_json(t) AS row FROM " + table + " t ORDER BY 1::text").fetchall()
                             for table in ("commands", "events", "daemons"))
        before = effects()
        for field in ("sub", "sid", "client_id"):
            self.assertEqual(self.rpc(token=self.sign({field: "synthetic-foreign"})).status_code, 401)
            self.assertEqual(effects(), before)
        self.overrides = {"active": False}
        for name, args in (("start_dt", {"key": "synthetic-other", "payload": payload}), ("get_status", {"command": command})):
            self.assertEqual(self.tool(name, args).status_code, 401)
            self.assertEqual(effects(), before)
        self.overrides = {}
        self.op.backend.revoke_consent(evidence["grant"]["sid"])
        for name, args in (("start_dt", {"key": "synthetic-other", "payload": payload}), ("get_status", {"command": command})):
            self.assertTrue(self.tool(name, args).json()["result"]["isError"])
            self.assertEqual(effects(), before)
        self.assertEqual(len(self.starts), 1)
        with self.op.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM commands").fetchone()["n"], 1)

    def test_new_proof_conflicts_with_pending_confirmation_and_expiry_during_recheck(self):
        evidence = self.observe()
        self.token = self.sign({"jti": "synthetic-new-proof"})
        fresh = self.observe()
        with self.assertRaises(ValueError):
            self.approve(evidence)
        provider = self.provider
        async def expiring(request):
            response = await provider(request)
            self.now += 45
            return response
        self.op.http.transport = httpx.MockTransport(expiring)
        with self.assertRaises(ValueError):
            self.approve(fresh)
        self.assert_locked()

    def test_own_confidential_configuration_never_uses_another_apps_credential(self):
        self.client.__exit__(None, None, None)
        self.drop()
        self.config["client_mode"] = "own_confidential"
        prepared = prepare_first_consent_gateway(**self.config)
        self.op = prepared.operator
        self.configure_provider(self.op)
        self.client = TestClient(prepared.app, base_url="https://control.invalid")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.assertEqual(self.rpc().status_code, 401)
        self.token = self.sign({"client_id": "synthetic-first-party"})
        evidence = self.observe()
        self.approve(evidence)
        self.assertEqual(self.op.backend.scope["client_id"], "synthetic-first-party")
        self.assertEqual(self.calls[-1]["client_id"], ["synthetic-first-party"])

    def test_setup_refuses_to_convert_an_existing_normal_namespace(self):
        self.client.__exit__(None, None, None)
        self.drop()
        scope = {**SCOPE, "client_id": "synthetic-public-client"}
        CommandService(self.dsn, self.namespace, lambda: self.now, lambda _: {}, "daemon-token", scope)
        with self.assertRaises(ValueError):
            prepare_first_consent_gateway(**self.config)

    def modern_probe(self, token=True):
        headers = {"Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "server/discover"}
        if token:
            headers["Authorization"] = "Bearer " + (self.token if token is True else token)
        return self.client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1,
            "method": "server/discover", "params": {"_meta": {
                "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientInfo": {"name": "synthetic-client", "version": "1"},
                "io.modelcontextprotocol/clientCapabilities": {}}}})

    def test_modern_probe_retains_native_auth_version_refusal_and_legacy_fallback(self):
        self.assertEqual(self.modern_probe(token=False).status_code, 401)
        self.assertEqual(self.modern_probe(token="synthetic-invalid").status_code, 401)
        self.assertEqual(self.op.pending_evidence(), [])
        response = self.modern_probe()
        self.assertEqual(response.status_code, 400)
        # The installed legacy SDK owns version handling. Do not invent modern
        # discovery/capabilities or convert its refusal into a successful result.
        self.assertEqual(response.json()["error"]["code"], -32600)
        self.assertIn("Unsupported protocol version", response.json()["error"]["message"])
        self.assertNotIn("result", response.json())
        evidence = self.op.pending_evidence()
        self.assertEqual(len(evidence), 1)
        fallback = self.rpc("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
            "clientInfo": {"name": "synthetic-client", "version": "1"}})
        self.assertEqual(fallback.status_code, 200)
        self.assertEqual(fallback.json()["result"]["protocolVersion"], "2025-11-25")
        capabilities = fallback.json()["result"]["capabilities"]
        for capability in ("tools", "resources", "prompts"):
            self.assertIn(capability, capabilities)
        self.assertEqual(self.op.pending_evidence(), evidence)
        self.assert_locked()

    def test_unversioned_discovery_retains_native_error_without_inventing_capabilities(self):
        response = self.rpc("server/discover")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["error"]["code"], -32602)
        self.assertNotIn("result", response.json())
        self.assertEqual(len(self.op.pending_evidence()), 1)
        self.assert_locked()

    def test_advertised_enumeration_is_authenticated_empty_metadata_before_approval(self):
        listings = (("resources/list", "resources"), ("resources/templates/list", "resourceTemplates"),
                    ("prompts/list", "prompts"))
        for method, field in listings:
            with self.subTest(method=method):
                with patch.object(self.op, "verify_oauth", wraps=self.op.verify_oauth) as verify:
                    self.assertEqual(self.rpc(method, token=False).status_code, 401)
                    self.assertEqual(verify.call_count, 0)
                    self.assertEqual(self.rpc(method, token="synthetic-invalid").status_code, 401)
                    self.assertGreater(verify.call_count, 0)
                self.assertEqual(self.op.pending_evidence(), [])
                response = self.rpc(method)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["result"], {field: []})
                evidence = self.op.pending_evidence()[0]
                self.assertEqual(evidence["grant"]["sid"], self.native["sid"])
                self.assertEqual(evidence["deadline"], min(self.now + 45, self.native["exp"]))
                self.assert_locked()
                # Use a fresh empty namespace for the next enumeration-first case.
                self.client.__exit__(None, None, None)
                self.drop()
                self.prepared = prepare_first_consent_gateway(**self.config)
                self.op = self.prepared.operator
                self.configure_provider(self.op)
                self.client = TestClient(self.prepared.app, base_url="https://control.invalid")
                self.client.__enter__()
                self.addCleanup(self.client.__exit__, None, None, None)

    def test_enumeration_keeps_signature_role_scope_expiry_revocation_and_timeout_gates(self):
        for token in (self.sign(key=self.foreign_key), self.sign({"role": "agent"}),
                      self.sign({"scope": "get_status"}), self.sign({"exp": 1}),
                      self.sign({"aud": "synthetic-foreign"}), self.sign({"iss": "https://identity.invalid"})):
            self.assertEqual(self.rpc("resources/list", token=token).status_code, 401)
            self.assertEqual(self.op.pending_evidence(), [])
            self.assert_locked()
        for override in ({"active": False}, {"sid": "synthetic-foreign"}, {"client_id": None}):
            self.overrides = override
            self.assertEqual(self.rpc("resources/list").status_code, 401)
            self.assertEqual(self.op.pending_evidence(), [])
            self.assert_locked()
        self.overrides, self.op.http.timeout, self.delay = {}, .02, 60
        started = time.monotonic()
        self.assertEqual(self.rpc("resources/list").status_code, 401)
        self.assertLess(time.monotonic() - started, 1)
        self.assertEqual(self.op.pending_evidence(), [])
        self.assert_locked()

    def test_metadata_requests_do_not_extend_pending_deadline_or_unlock_any_operation(self):
        self.assertEqual(self.modern_probe().status_code, 400)
        evidence = self.op.pending_evidence()[0]
        self.now += 44
        for method in ("tools/list", "resources/list", "resources/templates/list", "prompts/list"):
            self.assertEqual(self.rpc(method).status_code, 200)
            self.assertEqual(self.op.pending_evidence(), [evidence])
        self.assertTrue(self.tool("get_status", {"command": "synthetic-unknown"}).json()["result"]["isError"])
        self.assertEqual(self.tool("start_dt", {"key": "never-setup", "payload": PAYLOAD}).status_code, 403)
        for path in ("/v1/daemons/heartbeat", "/v1/commands/pending"):
            for token in (self.token, "daemon-token"):
                self.assertEqual(self.client.post(path, json={"daemon": "daemon-a"},
                    headers={"Authorization": "Bearer " + token}).status_code, 403)
        self.now += 1
        self.assertEqual(self.rpc("resources/list").status_code, 401)
        self.assertEqual(self.modern_probe().status_code, 401)
        with self.assertRaises(ValueError):
            self.approve(evidence)
        self.assert_locked()

    def test_enumeration_cannot_reopen_rejected_evidence(self):
        self.assertEqual(self.rpc("resources/list").status_code, 200)
        evidence = self.op.pending_evidence()[0]
        self.op.reject(evidence)
        self.assertEqual(self.rpc("resources/list").status_code, 401)
        self.assertEqual(self.modern_probe().status_code, 401)
        with self.assertRaises(ValueError):
            self.approve(evidence)
        self.assert_locked()

    def test_malformed_and_unsafe_setup_requests_still_refuse_before_token_verification(self):
        headers = {"Authorization": "Bearer " + self.token, "Accept": "application/json, text/event-stream",
                   "Content-Type": "application/json"}
        bodies = [b"", b"not-json", b"null", b"[]", b"true", b"1", b"{}",
                  b'{"jsonrpc":"2.0","id":1}', b'{"method":null}', b'{"method":[]}',
                  b'{"method":"resources/read","params":{"uri":"synthetic-resource"}}',
                  b'{"method":"resources/subscribe","params":{"uri":"synthetic-resource"}}',
                  b'{"method":"prompts/get","params":{"name":"synthetic-prompt"}}',
                  b'{"method":"tools/call","params":{"name":"start_dt"}}',
                  b'{"method":"synthetic-unknown"}',
                  b'{"method":"resources/list","padding":"' + b'x' * 32769 + b'"}']
        with patch.object(self.op, "verify_oauth", wraps=self.op.verify_oauth) as verify:
            for body in bodies:
                self.assertEqual(self.client.post("/mcp", content=body, headers=headers).status_code, 403)
                self.assertEqual(self.op.pending_evidence(), [])
                self.assert_locked()
            self.assertEqual(verify.call_count, 0)

    def test_strict_normal_startup_and_drift_still_hold(self):
        with self.assertRaises(ValueError):
            build_approved_gateway(database_url=self.dsn, namespace=self.namespace, daemon_token="daemon-token",
                scope=self.base, public_url=self.config["public_url"], authorization_server=self.base["issuer"],
                jwks_uri=self.config["jwks_uri"])
        clients = WorkOSClientConfig("synthetic-public-client", "synthetic-first-party", "first_party_public")
        with self.assertRaises(ValueError):
            build_approved_gateway(database_url=self.dsn, namespace=self.namespace, daemon_token="daemon-token",
                scope={**self.base, "founder": "synthetic-founder", "client_id": "synthetic-public-client"},
                public_url=self.config["public_url"], authorization_server=self.base["issuer"],
                jwks_uri=self.config["jwks_uri"], workos_clients=clients,
                introspection_client_secret="synthetic-secret")
        for change in ({"authorization_server": "https://identity.invalid"},
                       {"scope": {**self.base, "audience": "synthetic-other"}},
                       {"scope": {**self.base, "consent": "invented"}},
                       {"client_mode": "unknown"}, {"introspection_client_secret": None},
                       {"scope": {**self.base, "permission_digest": "synthetic-drift"}}):
            with self.subTest(fields=list(change)), self.assertRaises(ValueError):
                prepare_first_consent_gateway(**{**self.config, **change})
        self.assert_locked()

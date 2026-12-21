"""Synthetic WorkOS HTTP/JWT evidence through real PostgreSQL service paths."""

import asyncio
from copy import deepcopy
import json
import time
from types import SimpleNamespace
from urllib.parse import parse_qs
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import rsa
import httpx
import jwt

from s0_gateway import FounderVerifier, JWTClaimsVerifier, build_approved_gateway
from s0_workos import WorkOSClaimsVerifier, WorkOSClientConfig, WorkOSIntrospection
from support import Harness, PAYLOAD, SCOPE


class WorkOSChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.h = Harness()
        self.addCleanup(self.h.close)
        self.h.trial.close(drop=True)
        self.h.now = time.time()
        self.scope = {**SCOPE, "client_id": "synthetic-chatgpt-client"}
        self.clients = WorkOSClientConfig(self.scope["client_id"], "synthetic-first-party", "first_party_public")
        self.native = {"iss": self.scope["issuer"], "aud": self.scope["audience"],
                       "sub": self.scope["founder"], "role": "founder", "sid": self.scope["consent"],
                       "client_id": self.clients.token_client_id, "scope": "start_dt get_status",
                       "jti": "synthetic-access-token-id", "iat": int(self.h.now) - 1,
                       "exp": int(self.h.now) + 600}
        self.current = {k: self.native[k] for k in ("iss", "aud", "sub", "sid", "client_id", "jti", "iat", "exp")}
        self.current.update(active=True, token_type="access_token")
        self.requests, self.delay, self.failure, self.raw = [], 0, None, None
        self.status_code, self.cancelled = 200, False
        self.http = WorkOSIntrospection(issuer=self.scope["issuer"], clients=self.clients,
            client_secret="synthetic-introspection-secret", transport=httpx.MockTransport(self.provider))
        self.signed = JWTClaimsVerifier(jwks_uri=self.scope["issuer"] + "/oauth2/jwks",
                                       issuer=self.scope["issuer"], audience=self.scope["audience"])
        key_lookup = patch.object(self.signed.jwks, "get_signing_key_from_jwt",
                                  return_value=SimpleNamespace(key=self.key.public_key()))
        key_lookup.start()
        self.addCleanup(key_lookup.stop)
        self.guard = WorkOSClaimsVerifier(self.signed, self.http, scope=self.scope,
                                          clients=self.clients, clock=lambda: self.h.now)
        self.h.trial = self.h.open(scope=self.scope, verify_oauth=self.guard)
        self.token = self.sign()
        self.h.call("/v1/daemons/heartbeat", {"daemon": "daemon-a"})

    async def provider(self, request):
        self.requests.append(request)
        if self.failure:
            raise self.failure
        if self.delay:
            try:
                await asyncio.sleep(self.delay)
            except asyncio.CancelledError:
                self.cancelled = True
                raise
        if self.raw is not None:
            return httpx.Response(self.status_code, content=self.raw, headers={"content-type": "application/json"})
        return httpx.Response(self.status_code, json=deepcopy(self.current),
                              headers={"location": "https://foreign.invalid/collect"})

    def sign(self, native=None, key=None):
        return jwt.encode(self.native if native is None else native, key or self.key, algorithm="RS256")

    def request(self, operation, command=None, token=None):
        body = {"key": "synthetic-key", "payload": deepcopy(PAYLOAD)} if operation == "start_dt" else {"command": command}
        return self.h.trial.request("POST", "/mcp/" + operation, json=body,
                                    bearer=self.token if token is None else token)

    def create(self):
        response = self.request("start_dt")
        self.assertEqual(response["status"], 200)
        return response["body"]["command"]

    def effects(self):
        with self.h.trial.service.connection() as conn:
            commands = conn.execute("SELECT row_to_json(t) AS row FROM commands t ORDER BY id").fetchall()
            events = conn.execute("SELECT row_to_json(t) AS row FROM events t ORDER BY id").fetchall()
        return commands, events, deepcopy(self.h.starts)

    def refused_both(self, command, token=None):
        before = self.effects()
        for operation in ("start_dt", "get_status"):
            with self.subTest(operation=operation):
                self.assertEqual(self.request(operation, command, token)["status"], 403)
                self.assertEqual(self.effects(), before, "refusal must not mutate commands/events or dispatch")

    def test_signed_sid_and_current_grant_authorize_without_template_consent_or_revoked(self):
        self.assertNotIn("consent", self.native)
        self.assertNotIn("revoked", self.native)
        cid = self.create()
        self.h.trial.poll_once([cid, cid])
        response = self.request("get_status", cid)
        self.assertEqual(response["status"], 200)
        self.assertEqual(response["body"]["state"], "Succeeded")
        self.assertEqual(len(self.h.starts), 1)
        normalized = self.guard(self.token)
        self.assertEqual(normalized["consent"], self.native["sid"])
        self.assertFalse(normalized["revoked"])
        self.assertEqual(normalized["role"], self.native["role"])
        for request in self.requests:
            self.assertEqual(str(request.url), self.scope["issuer"] + "/oauth2/introspection")
            fields = parse_qs(request.content.decode())
            self.assertEqual(request.method, "POST")
            self.assertEqual(fields, {"client_id": [self.clients.introspection_client_id],
                "client_secret": ["synthetic-introspection-secret"], "token": [self.token],
                "token_type_hint": ["access_token"]})
        stored = json.dumps(self.effects())
        self.assertNotIn(self.token, stored)
        self.assertNotIn("synthetic-introspection-secret", stored)

    def test_revocation_is_fresh_for_both_operations_without_positive_cache(self):
        cid = self.create()
        self.assertEqual(self.request("get_status", cid)["status"], 200)
        self.current = {"active": False}
        count = len(self.requests)
        self.refused_both(cid)
        self.assertEqual(len(self.requests) - count, 2)

    def test_missing_and_conflicting_current_evidence_refuses_without_effects(self):
        cid = self.create()
        original = deepcopy(self.current)
        for field in ("active", "token_type", "iss", "aud", "sub", "sid", "client_id", "jti", "exp"):
            for missing in (True, False):
                self.current = deepcopy(original)
                if missing:
                    del self.current[field]
                else:
                    self.current[field] = 1 if field == "active" else original[field] + 1 if field == "exp" else "foreign"
                with self.subTest(field=field, missing=missing):
                    self.refused_both(cid)

    def test_conflicting_optional_provider_evidence_refuses_without_effects(self):
        cid = self.create()
        original = deepcopy(self.current)
        for field, value in (("role", "agent"), ("org_id", "foreign"), ("scope", "other"),
                             ("iat", self.native["iat"] - 1), ("consent", "foreign"), ("revoked", True)):
            self.current = {**original, field: value}
            with self.subTest(field=field):
                self.refused_both(cid)

    def test_missing_wrong_or_conflicting_signed_binding_refuses_without_effects(self):
        cid = self.create()
        for field in ("sid", "client_id", "sub", "iss", "aud", "jti", "scope"):
            for missing in (True, False):
                claims = deepcopy(self.native)
                if missing:
                    del claims[field]
                else:
                    claims[field] = "foreign"
                with self.subTest(field=field, missing=missing):
                    self.refused_both(cid, self.sign(claims))
        for extra in ({"consent": "foreign"}, {"revoked": True}, {"scopes": ["other"]}):
            self.refused_both(cid, self.sign({**self.native, **extra}))

    def test_signature_role_scopes_and_expiry_are_not_synthesized_or_bypassed(self):
        cid = self.create()
        self.refused_both(cid, self.sign(key=self.other_key))
        for extra in ({"role": "agent"}, {"role": None}, {"exp": 1}, {"scope": "openid"}):
            self.refused_both(cid, self.sign({**self.native, **extra}))

    def test_locked_postgres_consent_remains_authoritative(self):
        cid = self.create()
        self.h.trial.revoke_consent(self.scope["consent"])
        self.refused_both(cid)
        self.assertTrue(self.current["active"])

    def test_daemon_credential_never_uses_or_grants_founder_authority(self):
        count = len(self.requests)
        response = self.h.call("/v1/daemons/heartbeat", {"daemon": "daemon-a"})
        self.assertEqual(response["status"], 200)
        self.assertEqual(len(self.requests), count)
        self.assertEqual(self.request("start_dt", token="daemon-token")["status"], 401)
        self.assertEqual(len(self.requests), count)
        self.assertEqual(self.effects(), ([], [], []))

    def test_timeout_cancels_the_check_and_refuses_both_operations(self):
        cid = self.create()
        self.http.timeout, self.delay = .02, 60
        count, start = len(self.requests), time.monotonic()
        self.refused_both(cid)
        self.assertLess(time.monotonic() - start, 1)
        self.assertTrue(self.cancelled)
        self.assertEqual(len(self.requests) - count, 2)

    def test_transport_status_errors_and_redirects_do_not_retry_or_grant(self):
        cid = self.create()
        for status in (302, 401, 403, 429, 500):
            self.status_code = status
            count = len(self.requests)
            self.refused_both(cid)
            self.assertEqual(len(self.requests) - count, 2)
        self.status_code = 200
        self.failure = OSError("synthetic-introspection-secret private provider failure")
        self.refused_both(cid)
        with self.assertRaises(ValueError) as caught:
            self.http(self.token)
        self.assertNotIn("synthetic-introspection-secret", str(caught.exception))
        self.assertIsNone(caught.exception.__cause__)

    def test_missing_malformed_duplicate_and_oversized_http_evidence_refuses(self):
        cid = self.create()
        for raw in (b"", b"not-json", b"[]", b"null", b'{"active":false,"active":true}', b"x" * 32769):
            self.raw = raw
            with self.subTest(kind=raw[:12]):
                self.refused_both(cid)

    def test_expiring_during_the_current_check_refuses(self):
        cid = self.create()
        async def expiring(request):
            self.h.now = self.native["exp"]
            return httpx.Response(200, json=self.current)
        self.http.transport = httpx.MockTransport(expiring)
        self.refused_both(cid)

    def test_async_mcp_edge_checks_current_validity_without_blocking_its_loop(self):
        edge = FounderVerifier(self.h.trial.service)
        self.assertIsNotNone(asyncio.run(edge.verify_token(self.token)))
        self.current = {"active": False}
        self.assertIsNone(asyncio.run(edge.verify_token(self.token)))

    def test_own_confidential_client_checks_its_own_tokens(self):
        clients = WorkOSClientConfig(self.clients.token_client_id, self.clients.token_client_id, "own_confidential")
        checker = WorkOSIntrospection(issuer=self.scope["issuer"], clients=clients,
            client_secret="synthetic-own-secret", transport=httpx.MockTransport(self.provider))
        verifier = WorkOSClaimsVerifier(self.signed, checker, scope=self.scope, clients=clients)
        self.assertEqual(verifier(self.token)["consent"], self.native["sid"])
        self.assertEqual(parse_qs(self.requests[-1].content.decode())["client_id"], [self.clients.token_client_id])

    def test_factory_installs_verified_workos_path_with_real_storage(self):
        with patch("s0_workos.WorkOSIntrospection", return_value=self.http), \
             patch("s0_gateway.JWTClaimsVerifier", return_value=self.signed), \
             patch("s0_gateway.create_gateway", side_effect=lambda service, **kwargs: service):
            service = build_approved_gateway(database_url=self.h.dsn, namespace=self.h.namespace,
                daemon_token="daemon-token", scope=self.scope, public_url="https://control.invalid",
                authorization_server=self.scope["issuer"], jwks_uri=self.scope["issuer"] + "/oauth2/jwks",
                workos_clients=self.clients, introspection_client_secret="synthetic-introspection-secret")
        self.assertIsInstance(service.verify_oauth, WorkOSClaimsVerifier)
        response = service.request("POST", "/mcp/start_dt", json={"key": "synthetic-key", "payload": PAYLOAD}, bearer=self.token)
        self.assertEqual(response["status"], 200)


class ConfigurationChecks(unittest.TestCase):
    def test_unknown_and_unsupported_client_modes_hold(self):
        for mode, token_id, caller_id in ((None, "synthetic-a", "synthetic-b"),
                ("unknown", "synthetic-a", "synthetic-b"),
                ("own_confidential", "synthetic-a", "synthetic-b"),
                ("first_party_public", "synthetic-a", "synthetic-a")):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                WorkOSClientConfig(token_id, caller_id, mode)

    def test_factory_missing_configuration_fails_before_storage_or_provider_use(self):
        with patch("s0_gateway.CommandService") as database, self.assertRaises(ValueError):
            build_approved_gateway(database_url="unused", namespace="synthetic", daemon_token="synthetic-token",
                scope=SCOPE, public_url="https://control.invalid", authorization_server=SCOPE["issuer"],
                jwks_uri=SCOPE["issuer"] + "/oauth2/jwks")
        database.assert_not_called()

    def test_secret_deadline_and_issuer_constraints(self):
        clients = WorkOSClientConfig("synthetic-a", "synthetic-b", "first_party_public")
        for change in ({"client_secret": None}, {"timeout": 0}, {"timeout": 6}, {"timeout": float("nan")},
                       {"issuer": "http://identity.invalid"}, {"issuer": "https://identity.invalid/foreign"},
                       {"issuer": "https://user:password@identity.invalid"}):
            args = dict(issuer=SCOPE["issuer"], clients=clients, client_secret="synthetic-secret")
            args.update(change)
            with self.subTest(keys=list(change)), self.assertRaises(ValueError):
                WorkOSIntrospection(**args)

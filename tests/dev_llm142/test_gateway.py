import asyncio
from copy import deepcopy
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import rsa
import jwt
from starlette.testclient import TestClient

from s0_gateway import create_gateway, FounderVerifier, JWTClaimsVerifier
from s0_daemon import HTTPSControl, NoRedirect
from support import CLAIMS, Harness


class GatewayChecks(unittest.TestCase):
    def setUp(self):
        self.h = Harness()
        self.addCleanup(self.h.close)
        # FastMCP independently enforces wall-clock token expiry at its HTTP edge.
        self.h.now = time.time()
        self.h.claims["exp"] = int(self.h.now) + 600
        self.app = create_gateway(self.h.trial.service, public_url="https://control.invalid",
                                  authorization_server="https://identity.invalid")

    def test_rest_heartbeat_requires_service_token_and_tls(self):
        with TestClient(self.app, base_url="https://control.invalid") as client:
            self.assertEqual(client.post("/v1/daemons/heartbeat", json={"daemon": "daemon-a"}).status_code, 401)
            response = client.post("/v1/daemons/heartbeat", json={"daemon": "daemon-a"}, headers={"Authorization": "Bearer daemon-token"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(client.post("/v1/daemons/heartbeat", json={"daemon": "daemon-a"}, headers={"Authorization": "Bearer founder-token"}).status_code, 401)
        with TestClient(self.app, base_url="http://control.invalid") as client:
            response = client.post("/v1/daemons/heartbeat", headers={"X-Forwarded-Proto": "https", "Authorization": "Bearer daemon-token"}, json={"daemon": "daemon-a"})
            self.assertEqual(response.status_code, 400)

    def test_mcp_discovery_and_unauthenticated_tool_transport(self):
        with TestClient(self.app, base_url="https://control.invalid") as client:
            metadata = client.get("/.well-known/oauth-protected-resource/mcp")
            self.assertEqual(metadata.status_code, 200)
            self.assertEqual(metadata.json()["authorization_servers"], ["https://identity.invalid/"])
            response = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                                   headers={"Accept": "application/json, text/event-stream"})
            self.assertEqual(response.status_code, 401)

    def test_read_only_oauth_scope_is_valid_but_cannot_start(self):
        self.h.claims["scopes"] = ["get_status"]
        token = asyncio.run(FounderVerifier(self.h.trial.service).verify_token("founder-token"))
        self.assertIsNotNone(token)
        self.assertEqual(token.scopes, ["get_status"])
        self.h.call("/v1/daemons/heartbeat", {"daemon": "daemon-a"})
        self.assertEqual(self.h.start()["status"], 403)

    def test_mcp_real_protocol_start_and_readback_use_service(self):
        from support import PAYLOAD
        with TestClient(self.app, base_url="https://control.invalid") as client:
            client.post("/v1/daemons/heartbeat", json={"daemon": "daemon-a"}, headers={"Authorization": "Bearer daemon-token"})
            headers = {"Authorization": "Bearer founder-token", "Accept": "application/json, text/event-stream"}
            def rpc(method, params=None, number=1):
                return client.post("/mcp", json={"jsonrpc": "2.0", "id": number, "method": method, "params": params or {}}, headers=headers)
            initialized = rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "synthetic-client", "version": "1"}})
            self.assertEqual(initialized.status_code, 200)
            tools = rpc("tools/list").json()["result"]["tools"]
            self.assertEqual({tool["name"] for tool in tools}, {"start_dt", "get_status"})
            response = rpc("tools/call", {"name": "start_dt", "arguments": {"key": "synthetic-mcp-key", "payload": PAYLOAD}}).json()["result"]
            self.assertNotEqual(response.get("isError"), True)
            command = response["structuredContent"]["command"]
            self.h.trial.poll_once([command, command])
            status = rpc("tools/call", {"name": "get_status", "arguments": {"command": command}}).json()["result"]["structuredContent"]
            self.assertEqual(status["state"], "Succeeded")
            self.assertEqual(status["result"]["output"], "synthetic-challenge: 2")
            self.assertEqual(len(self.h.starts), 1)


class SignatureChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.other = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def test_real_signature_issuer_audience_expiry_and_algorithm_are_checked(self):
        verifier = JWTClaimsVerifier(jwks_uri="https://identity.invalid/jwks", issuer=CLAIMS["iss"], audience=CLAIMS["aud"])
        claims = deepcopy(CLAIMS)
        claims["exp"] = int(time.time()) + 60
        with patch.object(verifier.jwks, "get_signing_key_from_jwt", return_value=SimpleNamespace(key=self.private.public_key())):
            self.assertEqual(verifier(jwt.encode(claims, self.private, algorithm="RS256"))["sub"], "founder-a")
            for field, value in (("iss", "https://wrong.invalid"), ("aud", "wrong"), ("exp", 1)):
                bad = {**claims, field: value}
                with self.subTest(field=field), self.assertRaises(jwt.PyJWTError):
                    verifier(jwt.encode(bad, self.private, algorithm="RS256"))
            with self.assertRaises(jwt.PyJWTError):
                verifier(jwt.encode(claims, self.other, algorithm="RS256"))
            with self.assertRaises(jwt.PyJWTError):
                verifier(jwt.encode(claims, key="", algorithm="none"))

    def test_no_http_endpoints_or_redirects(self):
        with self.assertRaises(ValueError):
            HTTPSControl("http://control.invalid")
        with self.assertRaises(OSError):
            NoRedirect().redirect_request(None, None, None, None, None, None)

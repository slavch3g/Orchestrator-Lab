"""WorkOS grant checks: signed sid plus fresh, bound token introspection.

No account discovery, provider mutation or credential acquisition. The operator
must verify the client registration before selecting either supported mode.
"""

import asyncio
from copy import deepcopy
from dataclasses import dataclass
import json
import math
import time
from urllib.parse import urlsplit

import httpx


@dataclass(frozen=True, repr=False)
class WorkOSClientConfig:
    token_client_id: str
    introspection_client_id: str
    mode: str

    def __post_init__(self):
        for value in (self.token_client_id, self.introspection_client_id):
            if not isinstance(value, str) or not value.strip() or len(value) > 2048:
                raise ValueError("explicit WorkOS client identifiers required")
        own = self.token_client_id == self.introspection_client_id
        if not ((self.mode == "first_party_public" and not own)
                or (self.mode == "own_confidential" and own)):
            raise ValueError("verify a supported WorkOS client registration and introspection mode")


def issuer_origin(issuer):
    parsed = urlsplit(issuer)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.path not in ("", "/")
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment):
        raise ValueError("approved WorkOS HTTPS issuer origin required")
    return issuer.rstrip("/")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("conflicting introspection response")
        result[key] = value
    return result


class WorkOSIntrospection:
    """One TLS POST, no redirects/retries/cache, bounded time and response size."""
    def __init__(self, *, issuer, clients=None, client_secret, timeout=3.0, transport=None,
                 introspection_client_id=None):
        if isinstance(clients, WorkOSClientConfig) and introspection_client_id is None:
            introspection_client_id = clients.introspection_client_id
        elif clients is not None:
            raise ValueError("conflicting WorkOS introspection configuration")
        if (not isinstance(introspection_client_id, str) or not introspection_client_id.strip()
                or len(introspection_client_id) > 2048):
            raise ValueError("explicit WorkOS introspection client required")
        if not isinstance(client_secret, str) or not client_secret.strip() or len(client_secret) > 8192:
            raise ValueError("securely injected introspection credential required")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 5:
            raise ValueError("introspection deadline must be between zero and five seconds")
        self.endpoint = issuer_origin(issuer) + "/oauth2/introspection"
        self.clients, self._client_secret = clients, client_secret
        self.introspection_client_id = introspection_client_id
        self.timeout, self.transport = timeout, transport

    async def query(self, token):
        async with asyncio.timeout(self.timeout):
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=False,
                                         trust_env=False, transport=self.transport) as client:
                async with client.stream("POST", self.endpoint,
                    data={"client_id": self.introspection_client_id,
                          "client_secret": self._client_secret, "token": token,
                          "token_type_hint": "access_token"},
                    headers={"Accept": "application/json"}) as response:
                    if response.status_code != 200 or response.headers.get("content-type", "").split(";")[0] != "application/json":
                        raise ValueError("introspection refused")
                    body = bytearray()
                    async for chunk in response.aiter_bytes(chunk_size=4096):
                        body.extend(chunk)
                        if len(body) > 32768:
                            raise ValueError("introspection response too large")
                    return json.loads(body, object_pairs_hook=unique_object)

    def __call__(self, token):
        try:
            if not isinstance(token, str) or not 1 <= len(token) <= 16384:
                raise ValueError()
            return asyncio.run(self.query(token))
        except Exception:
            # Never include credentials, tokens, provider bodies or raw exceptions.
            raise ValueError("WorkOS introspection unavailable or invalid") from None


class WorkOSClaimsVerifier:
    """Derive the service's consent/revocation fields only from verified evidence."""
    def __init__(self, verify_jwt, introspect, *, scope, clients, clock=time.time):
        if not isinstance(clients, WorkOSClientConfig) or scope.get("client_id") != clients.token_client_id:
            raise ValueError("approved WorkOS token client must be bound in the trial scope")
        for field in ("issuer", "audience", "founder", "consent"):
            if not isinstance(scope.get(field), str) or not scope[field]:
                raise ValueError("explicit WorkOS trial binding required")
        self.verify_jwt, self.introspect, self.clients = verify_jwt, introspect, clients
        self.scope, self.clock = deepcopy(scope), clock

    def __call__(self, token):
        try:
            # This callback performs the existing RS256/issuer/audience/expiry
            # checks first. Unverified JWT data never selects the provider URL.
            signed = self.verify_jwt(token)
            expected = {"iss": self.scope["issuer"], "aud": self.scope["audience"],
                        "sub": self.scope["founder"], "sid": self.scope["consent"],
                        "client_id": self.clients.token_client_id}
            if any(signed.get(k) != v for k, v in expected.items()):
                raise ValueError()
            if not isinstance(signed.get("jti"), str) or not signed["jti"]:
                raise ValueError()
            if (signed.get("token_type", "access_token") != "access_token"
                    or ("consent" in signed and signed["consent"] != signed["sid"])
                    or ("revoked" in signed and signed["revoked"] is not False)):
                raise ValueError()
            if not isinstance(signed.get("scope"), str) or not signed["scope"].split():
                raise ValueError()
            scopes = signed["scope"].split()
            if "scopes" in signed and (not isinstance(signed["scopes"], list)
                    or any(not isinstance(s, str) for s in signed["scopes"])
                    or set(signed["scopes"]) != set(scopes)):
                raise ValueError()
            current = self.introspect(token)
            if (not isinstance(current, dict) or current.get("active") is not True
                    or current.get("token_type") != "access_token"):
                raise ValueError()
            for key in (*expected, "jti", "exp"):
                if key not in signed or key not in current or current[key] != signed[key]:
                    raise ValueError()
            if (type(current["exp"]) not in (int, float) or not math.isfinite(current["exp"])
                    or current["exp"] <= self.clock()):
                raise ValueError()
            if "iat" in current and current["iat"] != signed.get("iat"):
                raise ValueError()
            if "scope" in current and (not isinstance(current["scope"], str)
                    or set(current["scope"].split()) != set(scopes)):
                raise ValueError()
            for key in ("org_id", "role"):
                if key in current and current[key] != signed.get(key):
                    raise ValueError()
            if ("consent" in current and current["consent"] != signed["sid"]
                    or "revoked" in current and current["revoked"] is not False):
                raise ValueError()
            # No role, founder identity, scope or client authority is synthesized.
            # These compatibility fields derive from the same currently active,
            # signed and bound consent; missing evidence never defaults to active.
            return {**signed, "scopes": scopes, "consent": current["sid"],
                    "revoked": not current["active"]}
        except Exception:
            raise ValueError("WorkOS grant is unavailable, inactive or conflicting") from None

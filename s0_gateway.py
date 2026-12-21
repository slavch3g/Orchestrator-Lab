"""One ASGI process: OAuth FastMCP tools and explicitly authenticated REST.

No provider, client registration, secret or endpoint is chosen automatically.
Only the separately approved deployment supplies those values.
"""

import asyncio
import time
from urllib.parse import urlsplit

import jwt
from fastmcp import FastMCP
from fastmcp.server.auth import AccessToken, RemoteAuthProvider, TokenVerifier
from fastmcp.server.dependencies import get_access_token
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from s0_control import CommandService


def https_url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.query or parsed.fragment:
        raise ValueError("approved HTTPS URL required")
    return value.rstrip("/")


class JWTClaimsVerifier:
    def __init__(self, *, jwks_uri, issuer, audience):
        https_url(issuer)
        self.issuer, self.audience = issuer, audience
        self.jwks = jwt.PyJWKClient(https_url(jwks_uri), timeout=5)

    def __call__(self, token):
        key = self.jwks.get_signing_key_from_jwt(token).key
        claims = jwt.decode(token, key, algorithms=["RS256"], audience=self.audience,
                            issuer=self.issuer, options={"require": ["exp", "iss", "aud", "sub"]})
        # Provider-specific role/consent/revocation claims are explicit contract
        # requirements. Never infer founder authority from possession alone.
        if "scopes" not in claims and isinstance(claims.get("scope"), str):
            claims["scopes"] = claims["scope"].split()
        return claims


class FounderVerifier(TokenVerifier):
    def __init__(self, service):
        super().__init__()
        self.service = service

    async def verify_token(self, token):
        try:
            claims = await asyncio.to_thread(self.service.verify_oauth, token)
            allowed = [op for op in ("start_dt", "get_status") if op in claims.get("scopes", [])]
            if not allowed:
                return None
            # Provider validity checks may perform bounded network I/O.
            claims = await asyncio.to_thread(self.service.oauth, token, allowed[0], self.service.clock())
            return AccessToken(token=token, client_id=claims.get("client_id", "founder-client"),
                               scopes=claims["scopes"], expires_at=int(claims["exp"]),
                               subject=claims["sub"], claims=claims)
        except Exception:
            return None


class TLSOnly:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("scheme") != "https":
            # Do not trust caller-controlled X-Forwarded-Proto here. The approved
            # edge must set ASGI scheme through an explicitly trusted proxy config.
            await JSONResponse({"error": "TLS required"}, status_code=400)(scope, receive, send)
            return
        await self.app(scope, receive, send)


def create_gateway(service, *, public_url, authorization_server):
    public_url = https_url(public_url)
    https_url(authorization_server)  # Validate without normalizing the issuer identifier.
    auth = RemoteAuthProvider(token_verifier=FounderVerifier(service),
                              authorization_servers=[authorization_server], base_url=public_url,
                              scopes_supported=["start_dt", "get_status"])
    mcp = FastMCP("S0 control trial", auth=auth, mask_error_details=True)

    def invoke(path, body):
        token = get_access_token()
        if token is None:
            raise ValueError("authenticated founder required")
        response = service.request("POST", path, json=body, bearer=token.token)
        if response["status"] >= 300:
            raise ValueError(response["body"]["error"])
        return response["body"]

    @mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True})
    def start_dt(key: str, payload: dict) -> dict:
        """Authorize the one approved harmless QA fixture for the configured trial scope."""
        return invoke("/mcp/start_dt", {"key": key, "payload": payload})

    @mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False})
    def get_status(command: str) -> dict:
        """Read the correlated persisted result and observation timestamp."""
        return invoke("/mcp/get_status", {"command": command})

    async def rest(request):
        try:
            raw = await request.body()
            if len(raw) > 1024 * 1024:
                return JSONResponse({"error": "request too large"}, status_code=400)
            data = await request.json() if raw else None
            header = request.headers.get("authorization", "")
            token = header[7:] if header.startswith("Bearer ") else None
            response = await asyncio.to_thread(service.request, request.method, request.url.path,
                                               json=data, bearer=token, tls=request.url.scheme == "https")
            return JSONResponse(response["body"], status_code=response["status"])
        except Exception:
            return JSONResponse({"error": "request failed; hold"}, status_code=400)

    mcp_app = mcp.http_app(path="/mcp", stateless_http=True, json_response=True,
                           allowed_hosts=[urlsplit(public_url).netloc])
    async def resource_metadata(request):
        # Pydantic URL serialization adds a slash to origin-only issuers. OAuth
        # identifiers are exact strings; publish the approved identifier verbatim.
        return JSONResponse({"resource": public_url + "/mcp",
            "authorization_servers": [authorization_server],
            "scopes_supported": ["start_dt", "get_status"],
            "bearer_methods_supported": ["header"]})

    app = Starlette(routes=[
                            Route("/.well-known/oauth-protected-resource/mcp", resource_metadata),
                            Route("/.well-known/oauth-protected-resource", resource_metadata),
                            Route("/v1/{path:path}", rest, methods=["GET", "POST"]),
                            Mount("/", app=mcp_app)], lifespan=mcp_app.lifespan)
    app.add_middleware(TLSOnly)
    return app


def build_approved_gateway(*, database_url, namespace, daemon_token, scope, public_url,
                           authorization_server, jwks_uri, workos_clients=None,
                           introspection_client_secret=None, introspection_timeout=3.0):
    """Explicit host factory; call only under an approved environment assignment."""
    from s0_workos import WorkOSClaimsVerifier, WorkOSIntrospection, issuer_origin
    origin = issuer_origin(scope["issuer"])
    if jwks_uri != origin + "/oauth2/jwks" or authorization_server != scope["issuer"]:
        raise ValueError("WorkOS discovery, signature and introspection issuers must agree")
    introspect = WorkOSIntrospection(issuer=scope["issuer"], clients=workos_clients,
        client_secret=introspection_client_secret, timeout=introspection_timeout)
    signed = JWTClaimsVerifier(jwks_uri=jwks_uri, issuer=scope["issuer"], audience=scope["audience"])
    verifier = WorkOSClaimsVerifier(signed, introspect, scope=scope, clients=workos_clients)
    service = CommandService(database_url, namespace, time.time, verifier, daemon_token, scope)
    return create_gateway(service, public_url=public_url, authorization_server=authorization_server)

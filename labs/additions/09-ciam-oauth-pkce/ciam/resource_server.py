"""An OAuth-protected MCP-style resource server.

Implements the MCP authorization pattern: on a missing/invalid token, return 401 with a
WWW-Authenticate header pointing at the Protected Resource Metadata document (RFC 9728), which
tells the client which authorisation server to use. Tokens are validated offline against JWKS.
"""
from __future__ import annotations

from typing import Callable

import jwt
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

from .idp import ISSUER

RESOURCE = "https://mcp.lab.example/mcp"


def create_resource_server(jwks_fetcher: Callable[[], dict]) -> FastAPI:
    app = FastAPI(title="Protected MCP resource")
    metadata_url = "https://mcp.lab.example/.well-known/oauth-protected-resource"

    def unauthorised(error: str, status: int = 401, scope: str | None = None):
        params = f'Bearer resource_metadata="{metadata_url}"'
        if status == 401 and error != "missing_token":
            params += f', error="invalid_token", error_description="{error}"'
        if status == 403:
            params = f'Bearer error="insufficient_scope", scope="{scope}", resource_metadata="{metadata_url}"'
        return JSONResponse({"error": error}, status_code=status, headers={"WWW-Authenticate": params})

    def validate(auth: str | None) -> dict | JSONResponse:
        if not auth or not auth.lower().startswith("bearer "):
            return unauthorised("missing_token")
        token = auth.split(" ", 1)[1]
        try:
            kid = jwt.get_unverified_header(token).get("kid")
            jwk = next(k for k in jwks_fetcher()["keys"] if k["kid"] == kid)
            key = jwt.algorithms.RSAAlgorithm.from_jwk(jwk)
            # Pin the algorithm, issuer and audience: an access token minted for another API must fail here.
            return jwt.decode(token, key, algorithms=["RS256"], issuer=ISSUER, audience=RESOURCE, options={"require": ["exp", "iat", "sub", "scope"]})
        except StopIteration:
            return unauthorised("unknown signing key")
        except jwt.ExpiredSignatureError:
            return unauthorised("token expired")
        except jwt.InvalidAudienceError:
            return unauthorised("token not issued for this resource")
        except jwt.PyJWTError as e:
            return unauthorised(f"invalid token: {e}")

    @app.get("/.well-known/oauth-protected-resource")
    def protected_resource_metadata():
        return {"resource": RESOURCE, "authorization_servers": [ISSUER], "scopes_supported": ["campaigns:read", "campaigns:write"], "bearer_methods_supported": ["header"]}

    def require(scope: str, auth: str | None):
        claims = validate(auth)
        if isinstance(claims, JSONResponse):
            return claims
        if scope not in claims["scope"].split():
            return unauthorised("insufficient_scope", 403, scope)
        return claims

    @app.post("/mcp/tools/campaign_performance")
    def campaign_performance(authorization: str | None = Header(None)):
        claims = require("campaigns:read", authorization)
        if isinstance(claims, JSONResponse):
            return claims
        return {"caller": claims["sub"], "campaigns": [{"id": "cmp_1", "name": "Winter sale", "revenue_gbp": 18250.0}]}

    @app.post("/mcp/tools/send_campaign")
    def send_campaign(request: Request, authorization: str | None = Header(None)):
        claims = require("campaigns:write", authorization)
        if isinstance(claims, JSONResponse):
            return claims
        return {"status": "queued", "by": claims["sub"]}

    return app

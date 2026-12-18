"""A mock CIAM authorisation server (think Auth0 / Okta / Entra External ID) implementing the
pieces an SA needs to reason about:

  * OIDC discovery + JWKS (public keys for offline JWT validation)
  * Authorization Code + PKCE (S256 only; plain and implicit are refused, per OAuth 2.1)
  * exact redirect URI matching, single-use short-lived codes
  * RS256 access tokens audience-bound to a resource (RFC 8707 `resource` parameter)
  * ID tokens with nonce, refresh-token rotation with reuse detection
"""
from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from urllib.parse import urlencode

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import RedirectResponse

from .pkce import challenge

ISSUER = "https://idp.lab.example"
ACCESS_TTL = 600
CODE_TTL = 60


@dataclass
class Client:
    client_id: str
    redirect_uris: list[str]
    allowed_scopes: set[str]


@dataclass
class IdPState:
    key: rsa.RSAPrivateKey = field(default_factory=lambda: rsa.generate_private_key(public_exponent=65537, key_size=2048))
    kid: str = field(default_factory=lambda: secrets.token_hex(8))
    clients: dict[str, Client] = field(default_factory=dict)
    codes: dict[str, dict] = field(default_factory=dict)
    refresh_tokens: dict[str, dict] = field(default_factory=dict)
    revoked_families: set[str] = field(default_factory=set)
    users: dict[str, dict] = field(default_factory=lambda: {"u_123": {"email": "sam@example.com", "email_verified": True, "name": "Sam Shopper", "marketing_consent": True}})


def create_idp(state: IdPState | None = None) -> tuple[FastAPI, IdPState]:
    s = state or IdPState()
    s.clients.setdefault(
        "mcp-desktop-client",
        Client("mcp-desktop-client", ["http://127.0.0.1:33418/callback"], {"openid", "email", "profile", "offline_access", "campaigns:read", "campaigns:write"}),
    )
    app = FastAPI(title="Mock CIAM")

    def sign(claims: dict) -> str:
        return jwt.encode(claims, s.key, algorithm="RS256", headers={"kid": s.kid})

    @app.get("/.well-known/openid-configuration")
    def discovery():
        return {
            "issuer": ISSUER,
            "authorization_endpoint": f"{ISSUER}/authorize",
            "token_endpoint": f"{ISSUER}/token",
            "jwks_uri": f"{ISSUER}/jwks.json",
            "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code", "refresh_token"],
            "code_challenge_methods_supported": ["S256"],
            "id_token_signing_alg_values_supported": ["RS256"],
            "scopes_supported": ["openid", "email", "profile", "offline_access", "campaigns:read", "campaigns:write"],
        }

    @app.get("/jwks.json")
    def jwks():
        jwk = jwt.algorithms.RSAAlgorithm.to_jwk(s.key.public_key(), as_dict=True)
        return {"keys": [{**jwk, "kid": s.kid, "use": "sig", "alg": "RS256"}]}

    @app.get("/authorize")
    def authorize(response_type: str, client_id: str, redirect_uri: str, scope: str, state: str, code_challenge: str | None = None, code_challenge_method: str | None = None, nonce: str | None = None, resource: str | None = None, user: str = "u_123"):
        client = s.clients.get(client_id)
        # Never redirect to an unregistered URI: show an error instead (open-redirect protection).
        if not client or redirect_uri not in client.redirect_uris:
            raise HTTPException(400, "invalid client_id or redirect_uri")
        err = None
        if response_type != "code":
            err = "unsupported_response_type"
        elif not code_challenge or code_challenge_method != "S256":
            err = "invalid_request"  # PKCE with S256 is mandatory
        elif not set(scope.split()) <= client.allowed_scopes:
            err = "invalid_scope"
        if err:
            return RedirectResponse(f"{redirect_uri}?{urlencode({'error': err, 'state': state})}", 302)
        # (A real IdP shows login + consent here. The lab auto-authenticates the demo user.)
        code = secrets.token_urlsafe(24)
        s.codes[code] = {"client_id": client_id, "redirect_uri": redirect_uri, "scope": scope, "challenge": code_challenge, "nonce": nonce, "sub": user, "resource": resource, "exp": time.time() + CODE_TTL}
        return RedirectResponse(f"{redirect_uri}?{urlencode({'code': code, 'state': state})}", 302)

    def issue(sub: str, client_id: str, scope: str, resource: str | None, nonce: str | None, family: str | None = None) -> dict:
        now = int(time.time())
        access = sign({"iss": ISSUER, "sub": sub, "aud": resource or client_id, "client_id": client_id, "scope": scope, "iat": now, "exp": now + ACCESS_TTL, "jti": secrets.token_hex(8)})
        out = {"access_token": access, "token_type": "Bearer", "expires_in": ACCESS_TTL, "scope": scope}
        if "openid" in scope.split():
            u = s.users[sub]
            claims = {"iss": ISSUER, "sub": sub, "aud": client_id, "iat": now, "exp": now + ACCESS_TTL, "nonce": nonce}
            if "email" in scope.split():
                claims |= {"email": u["email"], "email_verified": u["email_verified"]}
            if "profile" in scope.split():
                claims |= {"name": u["name"]}
            out["id_token"] = sign(claims)
        if "offline_access" in scope.split():
            rt = secrets.token_urlsafe(32)
            s.refresh_tokens[rt] = {"sub": sub, "client_id": client_id, "scope": scope, "resource": resource, "family": family or secrets.token_hex(6), "used": False}
            out["refresh_token"] = rt
        return out

    @app.post("/token")
    def token(grant_type: str = Form(...), client_id: str = Form(...), code: str | None = Form(None), redirect_uri: str | None = Form(None), code_verifier: str | None = Form(None), refresh_token: str | None = Form(None)):
        if grant_type == "authorization_code":
            entry = s.codes.pop(code or "", None)  # single use
            if not entry or entry["exp"] < time.time():
                raise HTTPException(400, "invalid_grant: code unknown, used or expired")
            if entry["client_id"] != client_id or entry["redirect_uri"] != redirect_uri:
                raise HTTPException(400, "invalid_grant: client or redirect_uri mismatch")
            if not code_verifier or challenge(code_verifier) != entry["challenge"]:
                raise HTTPException(400, "invalid_grant: PKCE verification failed")
            return issue(entry["sub"], client_id, entry["scope"], entry["resource"], entry["nonce"])
        if grant_type == "refresh_token":
            rt = s.refresh_tokens.get(refresh_token or "")
            if not rt or rt["client_id"] != client_id or rt["family"] in s.revoked_families:
                raise HTTPException(400, "invalid_grant")
            if rt["used"]:
                # Reuse of a rotated token = likely theft: revoke the whole family.
                s.revoked_families.add(rt["family"])
                raise HTTPException(400, "invalid_grant: refresh token reuse detected; session revoked")
            rt["used"] = True
            return issue(rt["sub"], client_id, rt["scope"], rt["resource"], None, family=rt["family"])
        raise HTTPException(400, "unsupported_grant_type")

    return app, s

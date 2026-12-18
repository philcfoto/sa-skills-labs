import secrets
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ciam.idp import ISSUER, create_idp  # noqa: E402
from ciam.pkce import challenge, new_verifier  # noqa: E402
from ciam.resource_server import RESOURCE, create_resource_server  # noqa: E402

CLIENT = "mcp-desktop-client"
REDIRECT = "http://127.0.0.1:33418/callback"


@pytest.fixture
def env():
    idp_app, state = create_idp()
    idp = TestClient(idp_app, follow_redirects=False)
    rs = TestClient(create_resource_server(lambda: idp.get("/jwks.json").json()))
    return idp, rs, state


def login(idp, scope="openid email offline_access campaigns:read", verifier=None, **extra):
    verifier = verifier or new_verifier()
    st, nonce = secrets.token_hex(8), secrets.token_hex(8)
    params = {"response_type": "code", "client_id": CLIENT, "redirect_uri": REDIRECT, "scope": scope, "state": st, "nonce": nonce, "code_challenge": challenge(verifier), "code_challenge_method": "S256", "resource": RESOURCE, **extra}
    r = idp.get("/authorize", params=params)
    q = parse_qs(urlparse(r.headers["location"]).query)
    assert q["state"] == [st]  # CSRF protection: state round-trips
    return q, verifier, nonce


def exchange(idp, code, verifier):
    return idp.post("/token", data={"grant_type": "authorization_code", "client_id": CLIENT, "code": code, "redirect_uri": REDIRECT, "code_verifier": verifier})


def test_mcp_discovery_flow_starts_with_a_401(env):
    idp, rs, _ = env
    r = rs.post("/mcp/tools/campaign_performance")
    assert r.status_code == 401 and "resource_metadata=" in r.headers["www-authenticate"]
    meta = rs.get("/.well-known/oauth-protected-resource").json()
    assert meta["authorization_servers"] == [ISSUER]
    assert "S256" in idp.get("/.well-known/openid-configuration").json()["code_challenge_methods_supported"]


def test_full_authorization_code_pkce_flow(env):
    idp, rs, _ = env
    q, verifier, nonce = login(idp)
    tokens = exchange(idp, q["code"][0], verifier).json()
    id_claims = jwt.decode(tokens["id_token"], options={"verify_signature": False})
    assert id_claims["nonce"] == nonce and id_claims["email"] == "sam@example.com"
    r = rs.post("/mcp/tools/campaign_performance", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert r.status_code == 200 and r.json()["caller"] == "u_123"


def test_pkce_is_mandatory_and_verified(env):
    idp, _, _ = env
    r = idp.get("/authorize", params={"response_type": "code", "client_id": CLIENT, "redirect_uri": REDIRECT, "scope": "openid", "state": "s"})
    assert "error=invalid_request" in r.headers["location"]
    q, _, _ = login(idp)
    assert exchange(idp, q["code"][0], new_verifier()).status_code == 400  # stolen code, wrong verifier


def test_codes_are_single_use_and_redirects_exact(env):
    idp, _, _ = env
    q, verifier, _ = login(idp)
    assert exchange(idp, q["code"][0], verifier).status_code == 200
    assert exchange(idp, q["code"][0], verifier).status_code == 400
    r = idp.get("/authorize", params={"response_type": "code", "client_id": CLIENT, "redirect_uri": "https://evil.example/cb", "scope": "openid", "state": "s", "code_challenge": "x", "code_challenge_method": "S256"})
    assert r.status_code == 400  # no redirect to an unregistered URI


def test_scopes_enforced_by_resource_server(env):
    idp, rs, _ = env
    q, verifier, _ = login(idp, scope="openid campaigns:read")
    token = exchange(idp, q["code"][0], verifier).json()["access_token"]
    r = rs.post("/mcp/tools/send_campaign", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403 and 'scope="campaigns:write"' in r.headers["www-authenticate"]


def test_audience_binding_rejects_tokens_for_other_apis(env):
    idp, rs, _ = env
    q, verifier, _ = login(idp, resource="https://other-api.example")
    token = exchange(idp, q["code"][0], verifier).json()["access_token"]
    r = rs.post("/mcp/tools/campaign_performance", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401 and "not issued for this resource" in r.json()["error"]


def test_forged_and_expired_tokens_rejected(env):
    idp, rs, state = env
    from cryptography.hazmat.primitives.asymmetric import rsa

    attacker = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    forged = jwt.encode({"iss": ISSUER, "aud": RESOURCE, "sub": "u_123", "scope": "campaigns:write", "iat": now, "exp": now + 60}, attacker, algorithm="RS256", headers={"kid": state.kid})
    assert rs.post("/mcp/tools/send_campaign", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    expired = jwt.encode({"iss": ISSUER, "aud": RESOURCE, "sub": "u_123", "scope": "campaigns:read", "iat": now - 1000, "exp": now - 10}, state.key, algorithm="RS256", headers={"kid": state.kid})
    r = rs.post("/mcp/tools/campaign_performance", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401 and "expired" in r.json()["error"]


def test_refresh_rotation_and_reuse_detection(env):
    idp, _, _ = env
    q, verifier, _ = login(idp)
    rt1 = exchange(idp, q["code"][0], verifier).json()["refresh_token"]
    refresh = lambda rt: idp.post("/token", data={"grant_type": "refresh_token", "client_id": CLIENT, "refresh_token": rt})  # noqa: E731
    rt2 = refresh(rt1).json()["refresh_token"]
    assert rt2 != rt1
    assert "reuse detected" in refresh(rt1).json()["detail"]  # attacker replays the old token
    assert refresh(rt2).status_code == 400  # whole family revoked, legitimate client must log in again

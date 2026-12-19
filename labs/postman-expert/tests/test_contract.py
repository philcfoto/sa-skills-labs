"""
The same OpenAPI contract, checked from Python: proves the spec, the mock and the Postman
collection agree, and that the collection is generated from the current spec.

    pytest labs/postman-expert -q
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from labs.shared.mock_api.app import app

ROOT = Path(__file__).resolve().parents[1]
SPEC = yaml.safe_load((ROOT / "openapi" / "esp-v2.openapi.yaml").read_text())
REGISTRY = Registry().with_resource("urn:esp-v2", Resource.opaque(SPEC))
METHODS = {"get", "post", "put", "patch", "delete"}


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator({"$ref": f"urn:esp-v2#/components/schemas/{name}"}, registry=REGISTRY)


def assert_valid(name: str, instance) -> None:
    errors = sorted(validator(name).iter_errors(instance), key=str)
    assert not errors, f"{name}: " + "; ".join(e.message for e in errors)


@pytest.fixture()
def client():
    c = TestClient(app)
    c.post("/v2/_lab/reset")
    return c


def token(c: TestClient, cid="lab-client", secret="lab-secret", scope=None) -> dict:
    form = {"grant_type": "client_credentials", "client_id": cid, "client_secret": secret}
    if scope:
        form["scope"] = scope
    r = c.post("/oauth/token", data=form)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ----------------------------------------------------------------------------- spec ↔ implementation
def implemented_operations() -> set[tuple[str, str]]:
    paths = app.openapi()["paths"]
    return {(p, m) for p, ops in paths.items() for m in ops if m in METHODS
            and (p.startswith("/v2/") or p.startswith("/oauth"))}


def spec_operations() -> set[tuple[str, str]]:
    def norm(p):  # FastAPI names path params after the function args
        return p.replace("{audienceId}", "{aud_id}").replace("{exportId}", "{exp_id}")
    return {(norm(p), m) for p, ops in SPEC["paths"].items() for m in ops if m in METHODS}


def test_every_spec_operation_is_implemented():
    assert spec_operations() - implemented_operations() == set()


def test_no_undocumented_v2_operations():
    assert implemented_operations() - spec_operations() == set()


def test_operation_ids_unique():
    ids = [op["operationId"] for ops in SPEC["paths"].values() for m, op in ops.items() if m in METHODS]
    assert len(ids) == len(set(ids))


# ----------------------------------------------------------------------------- responses match schemas
def test_token_and_oauth_errors(client):
    r = client.post("/oauth/token", data={"grant_type": "client_credentials", "client_id": "lab-client",
                                          "client_secret": "lab-secret"})
    assert_valid("Token", r.json())
    r = client.post("/oauth/token", data={"grant_type": "password"})
    assert r.status_code == 400
    assert_valid("OAuthError", r.json())


def test_audience_lifecycle_matches_contract(client):
    h = token(client)
    r = client.post("/v2/audiences", headers=h,
                    json={"name": "GB buyers", "brand_id": 1, "rules": {"countries": ["GB"], "min_orders": 1}})
    assert r.status_code == 201
    assert_valid("Audience", r.json())
    aud, etag = r.json(), r.headers["etag"]
    assert r.headers["location"] == f"/v2/audiences/{aud['id']}"

    assert client.get(f"/v2/audiences/{aud['id']}", headers={**h, "If-None-Match": etag}).status_code == 304
    r = client.patch(f"/v2/audiences/{aud['id']}", content=json.dumps({"rules": {"min_orders": 3}}),
                     headers={**h, "If-Match": etag, "Content-Type": "application/merge-patch+json"})
    assert r.status_code == 200
    assert_valid("Audience", r.json())
    assert r.json()["rules"] == {"countries": ["GB"], "min_orders": 3}
    assert r.json()["size"] < aud["size"]

    assert_valid("AudienceList", client.get("/v2/audiences", headers=h).json())
    assert client.delete(f"/v2/audiences/{aud['id']}", headers=h).status_code == 204


@pytest.mark.parametrize("body,pointer", [
    ({"name": "", "brand_id": 1}, "/name"),
    ({"name": "x", "brand_id": 999}, "/brand_id"),
    ({"name": "x", "brand_id": 1, "rules": {"countries": ["XX"]}}, "/rules/countries"),
    ({"name": "x", "brand_id": 1, "extra": True}, "/extra"),
])
def test_validation_problems(client, body, pointer):
    r = client.post("/v2/audiences", headers=token(client), json=body)
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    assert_valid("ValidationProblem", r.json())
    assert pointer in [e["pointer"] for e in r.json()["errors"]]


def test_auth_errors_are_problems(client):
    r = client.get("/v2/audiences")
    assert r.status_code == 401 and "WWW-Authenticate" in r.headers
    assert_valid("Problem", r.json())
    r = client.post("/v2/audiences", json={"name": "x", "brand_id": 1},
                    headers=token(client, "readonly-client", "readonly-secret"))
    assert r.status_code == 403 and "insufficient_scope" in r.headers["WWW-Authenticate"]


def test_async_export(client):
    h = token(client)
    aud = client.post("/v2/audiences", headers=h, json={"name": "All", "brand_id": 2}).json()
    r = client.post("/v2/exports", headers=h, json={"audience_id": aud["id"], "format": "csv"})
    assert r.status_code == 202 and r.headers["location"].startswith("/v2/exports/")
    assert_valid("Export", r.json())
    for _ in range(10):
        e = client.get(r.headers["location"], headers=h)
        assert_valid("Export", e.json())
        if e.json()["status"] == "succeeded":
            break
        assert "retry-after" in e.headers
    body = client.get(e.json()["download_url"], headers=h).text.strip().splitlines()
    assert body[0] == "contact_id,country,orders,email_sha256"
    assert len(body) - 1 == e.json()["row_count"] == aud["size"]
    assert "@" not in "".join(body)


# ----------------------------------------------------------------------------- generated files are current
def test_collection_is_generated_from_current_spec():
    spec = importlib.util.spec_from_file_location("build", ROOT / "scripts" / "build_collection.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    for path, text in build.build().items():
        assert path.read_text() == text, f"{path.name} is stale: run build_collection.py"


def test_environment_has_no_real_secrets():
    env = json.loads((ROOT / "postman" / "local.postman_environment.json").read_text())
    for v in env["values"]:
        if v["type"] == "secret":
            assert v["value"] in {"lab-secret", "readonly-secret"}, "only lab-only secrets may be committed"

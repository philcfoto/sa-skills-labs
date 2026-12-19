"""Postman API sync, tested against a fake Postman API (no network, no key)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("postman_sync", ROOT / "scripts" / "postman_sync.py")
sync_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_mod)


def fake_postman(existing_collection: bool):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, dict(request.url.params),
                      json.loads(request.content) if request.content else None))
        assert request.headers["X-Api-Key"] == "PMAK-test"
        if request.method == "GET" and request.url.path == "/collections":
            items = [{"uid": "123-abc", "name": "SA Labs: Postman expert (ESP API v2)"}] if existing_collection else []
            return httpx.Response(200, json={"collections": items})
        if request.method == "GET" and request.url.path == "/environments":
            return httpx.Response(200, json={"environments": []})
        return httpx.Response(200, json={"ok": True})

    client = httpx.Client(base_url="https://api.getpostman.com", headers={"X-Api-Key": "PMAK-test"},
                          transport=httpx.MockTransport(handler))
    return client, calls


def test_dry_run_makes_no_writes():
    client, calls = fake_postman(existing_collection=True)
    plan = sync_mod.sync(client, "ws-1", apply=False)
    assert plan[0].startswith("update collection") and plan[1].startswith("create environment")
    assert all(m == "GET" for m, *_ in calls)


def test_apply_updates_existing_and_creates_missing():
    client, calls = fake_postman(existing_collection=True)
    sync_mod.sync(client, "ws-1", apply=True)
    writes = [(m, p, q) for m, p, q, _ in calls if m != "GET"]
    assert writes == [("PUT", "/collections/123-abc", {}), ("POST", "/environments", {"workspace": "ws-1"})]


def test_secrets_never_uploaded():
    client, calls = fake_postman(existing_collection=False)
    sync_mod.sync(client, "ws-1", apply=True)
    env_body = next(b for m, p, _, b in calls if m == "POST" and p == "/environments")
    secrets = [v for v in env_body["environment"]["values"] if v["type"] == "secret"]
    assert secrets and all(v["value"] == "" for v in secrets)
    assert "lab-secret" not in json.dumps(env_body)

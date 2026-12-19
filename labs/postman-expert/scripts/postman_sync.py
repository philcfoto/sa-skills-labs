"""
Publish the generated collection and environment to a Postman workspace with the Postman API.

Git stays the source of truth: CI regenerates the collection from the OpenAPI spec, tests it,
then upserts it into a (public or team) workspace so people browse the same thing in Postman.

    export POSTMAN_API_KEY=PMAK-...          # Postman → Settings → API keys (never commit it)
    export POSTMAN_WORKSPACE_ID=...          # from the workspace URL or GET /workspaces
    python labs/postman-expert/scripts/postman_sync.py            # dry run: prints the plan
    python labs/postman-expert/scripts/postman_sync.py --apply    # create or update

Upsert by name: GET the workspace's collections/environments, PUT /collections/{uid} if one
with the same name exists, else POST /collections?workspace=... . Secret-typed environment
values are blanked before upload, so only placeholders reach Postman.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx

API = "https://api.getpostman.com"
ROOT = Path(__file__).resolve().parents[1] / "postman"


def load() -> tuple[dict, dict]:
    collection = json.loads((ROOT / "postman-expert.postman_collection.json").read_text())
    env = json.loads((ROOT / "local.postman_environment.json").read_text())
    return collection, env


def scrub(env: dict) -> dict:
    """Never publish secret values, even lab ones: the published copy holds placeholders."""
    out = {"name": env["name"], "values": []}
    for v in env["values"]:
        v = dict(v)
        if v.get("type") == "secret":
            v["value"] = ""
        out["values"].append(v)
    return out


def _find(items: list[dict], name: str) -> str | None:
    return next((i["uid"] for i in items if i.get("name") == name), None)


def sync(client: httpx.Client, workspace: str, apply: bool) -> list[str]:
    collection, env = load()
    env = scrub(env)
    plan: list[str] = []

    r = client.get("/collections", params={"workspace": workspace})
    r.raise_for_status()
    uid = _find(r.json().get("collections", []), collection["info"]["name"])
    plan.append(f"{'update' if uid else 'create'} collection '{collection['info']['name']}'")
    if apply:
        body = {"collection": collection}
        r = (client.put(f"/collections/{uid}", json=body) if uid
             else client.post("/collections", params={"workspace": workspace}, json=body))
        r.raise_for_status()

    r = client.get("/environments", params={"workspace": workspace})
    r.raise_for_status()
    euid = _find(r.json().get("environments", []), env["name"])
    plan.append(f"{'update' if euid else 'create'} environment '{env['name']}' (secrets blanked)")
    if apply:
        body = {"environment": env}
        r = (client.put(f"/environments/{euid}", json=body) if euid
             else client.post("/environments", params={"workspace": workspace}, json=body))
        r.raise_for_status()
    return plan


def main() -> int:
    key, workspace = os.getenv("POSTMAN_API_KEY"), os.getenv("POSTMAN_WORKSPACE_ID")
    apply = "--apply" in sys.argv
    if not key or not workspace:
        print("POSTMAN_API_KEY and POSTMAN_WORKSPACE_ID are not set: nothing to sync.")
        print("Would upsert:", load()[0]["info"]["name"], "+", load()[1]["name"])
        return 0
    with httpx.Client(base_url=API, headers={"X-Api-Key": key}, timeout=30) as client:
        for step in sync(client, workspace, apply):
            print(("APPLIED: " if apply else "DRY RUN: ") + step)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

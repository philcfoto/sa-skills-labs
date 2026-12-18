"""Reverse ETL, the Hightouch / Census pattern, in ~100 lines.

Reads the dbt audience model, diffs it against the last successful sync, and sends only
adds and removes to destinations:
  * Klaviyo-style profile bulk import (email, first name, properties)
  * Meta Custom Audience-style payload (SHA-256 hashed, normalised emails only)

Run after `dbt build`:
    python reverse_etl/sync_audience.py --db dbt/cdp.duckdb --dry-run
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

import duckdb

AUDIENCE_MODEL = "audience_lapsing_vip_email"
BATCH_SIZE = 100


def normalise_email(email: str) -> str:
    return email.strip().lower()


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass
class SyncPlan:
    adds: list[dict] = field(default_factory=list)
    removes: list[str] = field(default_factory=list)  # contact_ids
    unchanged: int = 0


def load_audience(db_path: str | Path) -> list[dict]:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        cur = con.execute(f"select contact_id, email, first_name, country, lifetime_revenue_gbp from {AUDIENCE_MODEL} order by contact_id")
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        con.close()


def plan_sync(current: list[dict], previous_ids: set[str]) -> SyncPlan:
    current_ids = {str(r["contact_id"]) for r in current}
    plan = SyncPlan()
    plan.adds = [r for r in current if str(r["contact_id"]) not in previous_ids]
    plan.removes = sorted(previous_ids - current_ids, key=int)
    plan.unchanged = len(current_ids & previous_ids)
    return plan


def batched(items: list, size: int = BATCH_SIZE) -> Iterable[list]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def klaviyo_payload(rows: list[dict], list_id: str) -> dict:
    """Shape of Klaviyo's profile-bulk-import-job request (JSON:API)."""
    return {
        "data": {
            "type": "profile-bulk-import-job",
            "attributes": {
                "profiles": {
                    "data": [
                        {
                            "type": "profile",
                            "attributes": {
                                "email": normalise_email(r["email"]),
                                "first_name": r["first_name"],
                                "location": {"country": r["country"]},
                                "properties": {"ltv_gbp": float(r["lifetime_revenue_gbp"]), "segment": "high_value_lapsing"},
                            },
                        }
                        for r in rows
                    ]
                }
            },
            "relationships": {"lists": {"data": [{"type": "list", "id": list_id}]}},
        }
    }


def meta_audience_payload(rows: list[dict]) -> dict:
    """Shape of a Meta Custom Audience users edit: hashed identifiers only, never plaintext."""
    return {"payload": {"schema": ["EMAIL_SHA256"], "data": [[sha256(normalise_email(r["email"]))] for r in rows]}}


def run_sync(
    db_path: str | Path,
    state_path: str | Path,
    send: Callable[[str, dict], None],
    list_id: str = "LAPSING_VIP",
) -> SyncPlan:
    state_path = Path(state_path)
    previous = set(json.loads(state_path.read_text())["contact_ids"]) if state_path.exists() else set()
    current = load_audience(db_path)
    plan = plan_sync(current, previous)
    for batch in batched(plan.adds):
        send("klaviyo.profile_bulk_import", klaviyo_payload(batch, list_id))
        send("meta.custom_audience.add", meta_audience_payload(batch))
    by_id = {str(r["contact_id"]): r for r in current}
    if plan.removes:
        send("klaviyo.list_remove", {"contact_ids": plan.removes})
        send("meta.custom_audience.remove_by_contact_id", {"contact_ids": plan.removes})
    # Only persist state after every send succeeded (at-least-once delivery, safe to retry).
    state_path.write_text(json.dumps({"contact_ids": sorted(by_id, key=int)}))
    return plan


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="dbt/cdp.duckdb")
    ap.add_argument("--state", default="reverse_etl/.sync_state.json")
    ap.add_argument("--out", default="reverse_etl/output")
    ap.add_argument("--dry-run", action="store_true", help="write payloads to --out instead of calling APIs")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    counter = {"n": 0}

    def send(destination: str, payload: dict) -> None:
        counter["n"] += 1
        (out / f"{counter['n']:03d}_{destination}.json").write_text(json.dumps(payload, indent=2, default=str))

    plan = run_sync(args.db, args.state, send)
    print(f"adds={len(plan.adds)} removes={len(plan.removes)} unchanged={plan.unchanged} payloads={counter['n']} → {out}/")


if __name__ == "__main__":
    main()

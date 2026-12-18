"""
N3 · Transform: map a vendor payload to a canonical event, and flatten nested JSON for a warehouse.

The order webhook is Shopify-shaped (synthetic). The mapping is *declarative*: a dict of
target field -> source path or function, the same idea as a CDP's mapping UI
(Segment Functions, Hightouch, Tealium EventStream, AEP data prep). Keeping it as data
makes it reviewable by the customer and testable in CI.

Run:  python labs/json/src/transform.py
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

from pitfalls import strict_loads, to_utc_rfc3339

LAB = Path(__file__).resolve().parents[1]
_SEG = re.compile(r"([^.\[\]]+)|\[(\d+)\]")


def get(obj: Any, path: str, default: Any = None) -> Any:
    """Tiny path reader: 'customer.default_address.city', 'line_items[0].sku'."""
    cur = obj
    for name, idx in _SEG.findall(path):
        try:
            cur = cur[int(idx)] if idx else cur[name]
        except (KeyError, IndexError, TypeError):
            return default
    return cur


def sha256_email(email: str | None) -> str | None:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest() if email else None


def id_from_gid(gid: str) -> str:
    """'gid://shopify/Order/820982911946154508' -> '820982911946154508' (string-safe, unlike the numeric id)."""
    return gid.rsplit("/", 1)[-1]


def note_attr(order: dict, name: str) -> str | None:
    return next((a["value"] for a in order.get("note_attributes", []) if a.get("name") == name), None)


def utm(order: dict) -> dict:
    qs = parse_qs(urlparse(order.get("landing_site") or "").query)
    return {k: v[0] for k, v in qs.items() if k.startswith("utm_")}


Rule = str | Callable[[dict], Any]

PURCHASE_MAPPING: dict[str, Rule] = {
    "schema_version": lambda o: "1.0",
    "event_name": lambda o: "purchase",
    "event_id": lambda o: f"order-{id_from_gid(o['admin_graphql_api_id'])}",
    "event_time": lambda o: to_utc_rfc3339(o["created_at"]),
    "source": lambda o: "shopify",
    "order_id": lambda o: id_from_gid(o["admin_graphql_api_id"]),
    "currency": "currency",
    "value": lambda o: str(o["total_price"]),
    "consent": lambda o: {"marketing": bool(o.get("buyer_accepts_marketing"))},
    "user": lambda o: {
        # Python ints are exact, so str() is safe here; in JavaScript this id would already be corrupted
        "customer_id": str(o["customer"]["id"]) if o.get("customer") else None,
        "email_sha256": sha256_email(o.get("email")),
    },
    "items": lambda o: [
        {"item_id": li["sku"], "item_name": li["title"], "quantity": li["quantity"], "price": str(li["price"])}
        for li in o.get("line_items", [])
    ],
}


def apply_mapping(src: dict, mapping: dict[str, Rule]) -> dict:
    out: dict[str, Any] = {}
    for target, rule in mapping.items():
        value = rule(src) if callable(rule) else get(src, rule)
        if isinstance(value, dict):
            value = {k: v for k, v in value.items() if v is not None}
        if value is not None:
            out[target] = value
    return out


def flatten(obj: Any, prefix: str = "", sep: str = ".") -> dict[str, Any]:
    """Nested object -> one flat row. Arrays of scalars are joined; arrays of objects are left to explode()."""
    row: dict[str, Any] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}{sep}{k}" if prefix else k
            if isinstance(v, dict):
                row.update(flatten(v, key, sep))
            elif isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                continue
            elif isinstance(v, list):
                row[key] = "|".join(map(str, v)) if v else None
            else:
                row[key] = v
    return row


def explode(obj: dict, array_path: str, keep: list[str]) -> list[dict]:
    """One row per array element, carrying parent keys (order_id on every line item, like UNNEST / OPENJSON)."""
    parent = {k.replace(".", "_"): get(obj, k) for k in keep}
    return [{**parent, **{f"{array_path}_{k}": v for k, v in flatten(el).items()}} for el in get(obj, array_path, [])]


def load_order() -> dict:
    return strict_loads((LAB / "samples" / "order_webhook.json").read_text())


if __name__ == "__main__":
    from contracts import load_schema, validate
    from pitfalls import safe_dumps

    order = load_order()
    event = apply_mapping(order, PURCHASE_MAPPING)
    print(json.dumps(json.loads(safe_dumps(event)), indent=2))
    errs = validate(json.loads(safe_dumps(event)), load_schema("purchase-event.v1.schema.json"))
    print("valid against v1 contract:", not errs, errs or "")
    print("UTMs:", utm(order), "| fbp:", note_attr(order, "fbp"))
    print("\nflat order row:", flatten(order))
    for r in explode(order, "line_items", ["admin_graphql_api_id", "currency"]):
        print("line row:", r)

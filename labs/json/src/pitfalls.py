"""
N2 · Pitfalls: the JSON bugs that actually cost money in martech and commerce integrations.

  * money as floats             -> parse decimals as Decimal, send strings or minor units
  * IDs above 2^53              -> JavaScript silently rounds them; send IDs as strings
  * NaN / Infinity              -> not valid JSON, but Python emits them by default
  * duplicate keys              -> legal-ish, parsers disagree on which one wins
  * naive timestamps            -> always RFC 3339 with an offset, store UTC
  * huge / deeply nested bodies -> cap size and depth before you parse (DoS)

Run:  python labs/json/src/pitfalls.py
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

JS_MAX_SAFE_INTEGER = 2**53 - 1
# ISO 4217 minor-unit exponents (sample; use a maintained table in production)
CURRENCY_EXPONENT = {"GBP": 2, "EUR": 2, "USD": 2, "JPY": 0, "KRW": 0, "KWD": 3, "BHD": 3}


class JSONContractError(ValueError):
    pass


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict:
    seen: dict[str, Any] = {}
    for k, v in pairs:
        if k in seen:
            raise JSONContractError(f"duplicate key {k!r}")
        seen[k] = v
    return seen


def _no_constants(name: str) -> Any:
    raise JSONContractError(f"{name} is not valid JSON")


def strict_loads(text: str | bytes) -> Any:
    """Parse JSON the way an integration boundary should: Decimal money, no NaN, no duplicate keys."""
    return json.loads(text, parse_float=Decimal, object_pairs_hook=_no_duplicates, parse_constant=_no_constants)


def guarded_loads(text: str | bytes, max_bytes: int = 1_000_000, max_depth: int = 32) -> Any:
    """Reject oversized or over-nested bodies *before* parsing them (cheap single pass, string-aware)."""
    raw = text.encode() if isinstance(text, str) else text
    if len(raw) > max_bytes:
        raise JSONContractError(f"body is {len(raw)} bytes; limit is {max_bytes}")
    depth = 0
    in_str = escaped = False
    for ch in raw.decode("utf-8"):
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "[{":
            depth += 1
            if depth > max_depth:
                raise JSONContractError(f"nesting deeper than {max_depth}")
        elif ch in "]}":
            depth -= 1
    return strict_loads(raw)


def unsafe_integers(obj: Any, path: str = "$") -> list[str]:
    """Paths of integers a JavaScript consumer (browser, Node, many low-code tools) would corrupt."""
    found: list[str] = []
    if isinstance(obj, bool):
        return found
    if isinstance(obj, int) and abs(obj) > JS_MAX_SAFE_INTEGER:
        found.append(path)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            found += unsafe_integers(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found += unsafe_integers(v, f"{path}[{i}]")
    return found


def as_js_would_see(n: int) -> int:
    """What JSON.parse in a browser does to a big integer (IEEE-754 double)."""
    return int(float(n))


def to_minor_units(amount: str | Decimal, currency: str) -> int:
    """'217.99' GBP -> 21799 ; '1500' JPY -> 1500 ; '1.234' KWD -> 1234. Stripe/Adyen style."""
    exp = CURRENCY_EXPONENT[currency.upper()]
    q = Decimal(amount).quantize(Decimal(1).scaleb(-exp), rounding=ROUND_HALF_UP)
    return int(q.scaleb(exp))


def from_minor_units(minor: int, currency: str) -> str:
    exp = CURRENCY_EXPONENT[currency.upper()]
    return str(Decimal(minor).scaleb(-exp).quantize(Decimal(1).scaleb(-exp)))


def to_utc_rfc3339(value: str) -> str:
    """Normalise any offset timestamp to 'YYYY-MM-DDTHH:MM:SSZ'. Naive input is an error, not a guess."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise JSONContractError(f"{value!r} has no offset; refusing to guess a time zone")
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class SafeEncoder(json.JSONEncoder):
    """Decimal -> string (no float drift), datetime -> RFC 3339 UTC."""

    def default(self, o: Any) -> Any:
        if isinstance(o, Decimal):
            return str(o)
        if isinstance(o, datetime):
            return to_utc_rfc3339(o.isoformat())
        return super().default(o)


def safe_dumps(obj: Any) -> str:
    return json.dumps(obj, cls=SafeEncoder, allow_nan=False, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    print("float maths:          0.1 + 0.2 =", 0.1 + 0.2)
    print("Decimal maths:        ", strict_loads('{"a":0.1}')["a"] + strict_loads('{"b":0.2}')["b"])
    order_id = 820982911946154508
    print(f"order id {order_id} in a browser becomes {as_js_would_see(order_id)}")
    print("Python default dumps NaN:", json.dumps({"v": float("nan")}), " <- invalid JSON")
    for bad in ('{"value": 1, "value": 2}', '{"v": NaN}'):
        try:
            strict_loads(bad)
        except JSONContractError as e:
            print(f"strict_loads rejected {bad!r}: {e}")
    print("217.99 GBP ->", to_minor_units("217.99", "GBP"), "| 1500 JPY ->", to_minor_units("1500", "JPY"))
    print("2026-11-28T09:14:03+01:00 ->", to_utc_rfc3339("2026-11-28T09:14:03+01:00"))

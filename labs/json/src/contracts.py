"""
N1 · Contracts: validate payloads against JSON Schema and catch breaking schema changes.

An SA's job on an integration is to agree the contract *before* anyone writes code, then
enforce it at the edge so bad data never reaches the CDP, ad platforms or the ESP.

Run:  python labs/json/src/contracts.py
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

LAB = Path(__file__).resolve().parents[1]
SCHEMAS = LAB / "schemas"

_formats = FormatChecker()


@_formats.checks("date-time", raises=ValueError)
def _rfc3339(value: object) -> bool:
    """RFC 3339 date-time with an explicit offset (Z or +hh:mm). Naive timestamps are rejected."""
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("not an RFC 3339 date-time")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("date-time has no time zone offset")
    return True


def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text())


def validate(instance: Any, schema: dict) -> list[str]:
    """Return every error as 'path: message' (empty list = valid). Reports all errors, not just the first."""
    validator = Draft202012Validator(schema, format_checker=_formats)
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    out = []
    for e in errors:
        path = "$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in e.absolute_path)
        out.append(f"{path}: {e.message}")
    return out


def breaking_changes(old: dict, new: dict, path: str = "$") -> list[str]:
    """
    Compare two object schemas from a *producer still sending old-shaped data* point of view.
    Breaking = data valid under `old` could now be rejected. Additive optional fields are fine.
    """
    issues: list[str] = []
    old_props, new_props = old.get("properties", {}), new.get("properties", {})

    for name in sorted(set(new.get("required", [])) - set(old.get("required", []))):
        issues.append(f"{path}.{name}: newly required")
    for name, spec in old_props.items():
        if name not in new_props:
            closed = new.get("additionalProperties") is False
            issues.append(f"{path}.{name}: removed" + (" (and additionalProperties is false, so old payloads now fail)" if closed else ""))
            continue
        nspec = new_props[name]
        if "type" in spec and "type" in nspec and spec["type"] != nspec["type"]:
            issues.append(f"{path}.{name}: type changed {spec['type']} -> {nspec['type']}")
        if "enum" in spec and "enum" in nspec:
            dropped = [v for v in spec["enum"] if v not in nspec["enum"]]
            if dropped:
                issues.append(f"{path}.{name}: enum values removed {dropped}")
        if spec.get("type") == "object" or "properties" in spec:
            issues.extend(breaking_changes(spec, nspec, f"{path}.{name}"))
        if spec.get("type") == "array" and isinstance(spec.get("items"), dict) and isinstance(nspec.get("items"), dict):
            issues.extend(breaking_changes(spec["items"], nspec["items"], f"{path}.{name}[]"))
    if old.get("additionalProperties") is not False and new.get("additionalProperties") is False:
        issues.append(f"{path}: additionalProperties tightened to false")
    return issues


if __name__ == "__main__":
    v1 = load_schema("purchase-event.v1.schema.json")
    for sample in ("purchase_valid.json", "purchase_invalid.json"):
        payload = json.loads((LAB / "samples" / sample).read_text())
        errs = validate(payload, v1)
        print(f"\n{sample}: {'VALID' if not errs else f'{len(errs)} errors'}")
        for e in errs:
            print("  -", e)
    for newer in ("purchase-event.v1_1.schema.json", "purchase-event.v2-breaking.schema.json"):
        issues = breaking_changes(v1, load_schema(newer))
        print(f"\nv1 -> {newer}: {'compatible' if not issues else 'BREAKING'}")
        for i in issues:
            print("  -", i)

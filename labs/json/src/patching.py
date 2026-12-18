"""
N4 · Partial updates: JSON Merge Patch (RFC 7396) vs JSON Patch (RFC 6902) with JSON Pointer (RFC 6901).

Profile updates to a CDP / CRM / ESP are where "null vs missing" turns into a data-loss bug:
  * Merge Patch: send only what changed; `null` DELETES the field; arrays are replaced whole.
  * JSON Patch:  explicit ops (add/remove/replace/move/copy/test); can touch one array element and
                 can `test` first for optimistic concurrency.

Run:  python labs/json/src/patching.py
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

LAB = Path(__file__).resolve().parents[1]


class PatchError(ValueError):
    pass


# ---------------------------------------------------------------- RFC 7396
def merge_patch(target: Any, patch: Any) -> Any:
    if not isinstance(patch, dict):
        return copy.deepcopy(patch)
    result = copy.deepcopy(target) if isinstance(target, dict) else {}
    for k, v in patch.items():
        if v is None:
            result.pop(k, None)
        else:
            result[k] = merge_patch(result.get(k), v)
    return result


def make_merge_patch(old: dict, new: dict) -> dict:
    """Smallest merge patch that turns old into new (removed keys become null)."""
    patch: dict[str, Any] = {}
    for k in old.keys() - new.keys():
        patch[k] = None
    for k, v in new.items():
        if k not in old:
            patch[k] = v
        elif isinstance(v, dict) and isinstance(old[k], dict):
            sub = make_merge_patch(old[k], v)
            if sub:
                patch[k] = sub
        elif v != old[k]:
            patch[k] = v
    return patch


# ---------------------------------------------------------------- RFC 6901 + 6902
def _tokens(pointer: str) -> list[str]:
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PatchError(f"bad pointer {pointer!r}")
    return [t.replace("~1", "/").replace("~0", "~") for t in pointer[1:].split("/")]


def resolve(doc: Any, pointer: str) -> Any:
    cur = doc
    for t in _tokens(pointer):
        cur = cur[int(t)] if isinstance(cur, list) else cur[t]
    return cur


def _parent(doc: Any, pointer: str) -> tuple[Any, str]:
    toks = _tokens(pointer)
    if not toks:
        raise PatchError("cannot target the document root here")
    cur = doc
    for t in toks[:-1]:
        cur = cur[int(t)] if isinstance(cur, list) else cur[t]
    return cur, toks[-1]


def json_patch(doc: Any, ops: list[dict]) -> Any:
    """Apply ops atomically: on any failure the original is untouched."""
    out = copy.deepcopy(doc)
    for op in ops:
        kind, path = op["op"], op["path"]
        try:
            if kind == "test":
                if resolve(out, path) != op["value"]:
                    raise PatchError(f"test failed at {path}")
                continue
            if kind in ("move", "copy"):
                value = copy.deepcopy(resolve(out, op["from"]))
                if kind == "move":
                    json_patch_inplace_remove(out, op["from"])
                kind, op = "add", {**op, "value": value}
            parent, key = _parent(out, path)
            if kind == "add":
                if isinstance(parent, list):
                    parent.insert(len(parent) if key == "-" else int(key), copy.deepcopy(op["value"]))
                else:
                    parent[key] = copy.deepcopy(op["value"])
            elif kind == "remove":
                json_patch_inplace_remove(out, path)
            elif kind == "replace":
                resolve(out, path)  # must exist
                if isinstance(parent, list):
                    parent[int(key)] = copy.deepcopy(op["value"])
                else:
                    parent[key] = copy.deepcopy(op["value"])
            else:
                raise PatchError(f"unknown op {kind}")
        except (KeyError, IndexError, ValueError, TypeError) as e:
            if isinstance(e, PatchError):
                raise
            raise PatchError(f"{kind} {path}: {e!r}") from e
    return out


def json_patch_inplace_remove(doc: Any, path: str) -> None:
    parent, key = _parent(doc, path)
    if isinstance(parent, list):
        del parent[int(key)]
    else:
        del parent[key]


if __name__ == "__main__":
    profile = json.loads((LAB / "samples" / "profile.json").read_text())
    print("merge patch {loyalty:{tier:gold}, phone_sha256:null}:")
    print(" ", merge_patch(profile, {"loyalty": {"tier": "gold"}, "phone_sha256": None}))
    print("merge patch replaces arrays whole -> channels:",
          merge_patch(profile, {"preferences": {"channels": ["push"]}})["preferences"]["channels"])
    ops = [{"op": "test", "path": "/loyalty/points", "value": 1200},
           {"op": "replace", "path": "/loyalty/points", "value": 1450},
           {"op": "add", "path": "/preferences/channels/-", "value": "push"}]
    print("json patch with test-then-replace:", json_patch(profile, ops)["loyalty"], json_patch(profile, ops)["preferences"])
    try:
        json_patch(profile, [{"op": "test", "path": "/loyalty/points", "value": 999}])
    except PatchError as e:
        print("stale write blocked:", e)

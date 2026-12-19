"""
ESP Lab mock API, v2: the "enterprise" surface used by the Postman expert lab.

It adds what senior API conversations are about, on top of v1's API-key basics:

* OAuth 2.0 client credentials (`POST /oauth/token`) with scopes and short-lived tokens
* Bearer auth with RFC 6750 errors: 401 `invalid_token`, 403 `insufficient_scope`
* RFC 9457 problem details (`application/problem+json`) for every v2 error
* Audiences CRUD: 201 + Location, ETag / If-None-Match (304), If-Match (412),
  JSON Merge Patch (RFC 7396), 409 conflicts, 422 validation with JSON Pointers
* Async export jobs: 202 + Location, poll with Retry-After, then download NDJSON or CSV

The contract lives in labs/postman-expert/openapi/esp-v2.openapi.yaml (design-first).

Test clients (override nothing, they're lab-only):
    lab-client / lab-secret             scopes: audiences:read audiences:write exports:run
    readonly-client / readonly-secret   scopes: audiences:read
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import secrets
import time
from urllib.parse import parse_qsl
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse

DATA = Path(__file__).resolve().parents[2] / "sql" / "data"
TOKEN_TTL = int(os.getenv("MOCK_TOKEN_TTL", "300"))
POLLS_TO_FINISH = int(os.getenv("MOCK_EXPORT_POLLS", "2"))

CLIENTS = {
    "lab-client": ("lab-secret", {"audiences:read", "audiences:write", "exports:run"}),
    "readonly-client": ("readonly-secret", {"audiences:read"}),
}
CHANNELS = {"email", "sms"}
COUNTRIES = {"GB", "IE", "FR", "DE", "NL", "US"}


def _csv(name: str) -> list[dict]:
    with (DATA / f"{name}.csv").open() as fh:
        return list(csv.DictReader(fh))


CONTACTS = _csv("contacts")
ORDER_COUNTS = Counter(int(o["contact_id"]) for o in _csv("orders"))
OPTED_IN = {(int(c["contact_id"]), c["channel"]) for c in _csv("consents") if c["status"] == "opted_in"}
BRANDS = {int(b["brand_id"]) for b in _csv("brands")}

router = APIRouter()


# ----------------------------------------------------------------------------- problem details
class Problem(Exception):
    def __init__(self, status: int, title: str, detail: str = "", *, type_: str = "about:blank",
                 headers: dict | None = None, **extra: Any):
        self.status, self.title, self.detail, self.type_ = status, title, detail, type_
        self.headers, self.extra = headers or {}, extra


def problem_response(request: Request, exc: Problem) -> JSONResponse:
    body = {"type": exc.type_, "title": exc.title, "status": exc.status, "instance": request.url.path}
    if exc.detail:
        body["detail"] = exc.detail
    body.update(exc.extra)
    return JSONResponse(body, status_code=exc.status, headers=exc.headers,
                        media_type="application/problem+json")


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# ----------------------------------------------------------------------------- OAuth 2.0
_tokens: dict[str, tuple[float, set[str], str]] = {}  # token -> (expires_at, scopes, client_id)


@router.post("/oauth/token", tags=["auth"])
async def token(request: Request) -> JSONResponse:
    """OAuth 2.0 client credentials grant (RFC 6749 §4.4). Form-encoded body; client
    credentials in the body or HTTP Basic. Errors use RFC 6749 §5.2 JSON, not problem+json."""
    form = dict(parse_qsl((await request.body()).decode()))  # no python-multipart dependency
    client_id, client_secret = form.get("client_id"), form.get("client_secret")
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("basic "):
        import base64
        try:
            client_id, client_secret = base64.b64decode(auth[6:]).decode().split(":", 1)
        except Exception:  # noqa: BLE001
            pass
    if form.get("grant_type") != "client_credentials":
        return JSONResponse({"error": "unsupported_grant_type"}, status_code=400)
    if client_id not in CLIENTS or not secrets.compare_digest(CLIENTS[client_id][0], client_secret or ""):
        return JSONResponse({"error": "invalid_client"}, status_code=401,
                            headers={"WWW-Authenticate": 'Basic realm="esp-lab"'})
    allowed = CLIENTS[client_id][1]
    asked = set((form.get("scope") or " ".join(sorted(allowed))).split())
    if not asked <= allowed:
        return JSONResponse({"error": "invalid_scope",
                             "error_description": f"not allowed: {' '.join(sorted(asked - allowed))}"},
                            status_code=400)
    tok = "at_" + secrets.token_urlsafe(24)
    _tokens[tok] = (time.time() + TOKEN_TTL, asked, client_id)
    return JSONResponse({"access_token": tok, "token_type": "Bearer", "expires_in": TOKEN_TTL,
                         "scope": " ".join(sorted(asked))},
                        headers={"Cache-Control": "no-store"})


def bearer(scope: str):
    def check(authorization: str | None = Header(default=None)) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise Problem(401, "Unauthorized", "Send Authorization: Bearer <access_token>",
                          headers={"WWW-Authenticate": 'Bearer realm="esp-lab"'})
        tok = authorization[7:]
        entry = _tokens.get(tok)
        if not entry or entry[0] < time.time():
            raise Problem(401, "Unauthorized", "The access token is invalid or has expired",
                          headers={"WWW-Authenticate": 'Bearer realm="esp-lab", error="invalid_token"'})
        if scope not in entry[1]:
            raise Problem(403, "Forbidden", f"This token lacks the '{scope}' scope",
                          headers={"WWW-Authenticate": f'Bearer error="insufficient_scope", scope="{scope}"'})
        return entry[2]
    return check


# ----------------------------------------------------------------------------- audiences
_audiences: dict[str, dict] = {}
_seq = {"aud": 0, "exp": 0}


def _size(brand_id: int, rules: dict) -> int:
    n = 0
    for c in CONTACTS:
        cid = int(c["contact_id"])
        if int(c["brand_id"]) != brand_id:
            continue
        if rules.get("countries") and c["country"] not in rules["countries"]:
            continue
        if ORDER_COUNTS[cid] < rules.get("min_orders", 0):
            continue
        if rules.get("consent_channel") and (cid, rules["consent_channel"]) not in OPTED_IN:
            continue
        n += 1
    return n


def _validate(body: Any, partial: bool = False) -> list[dict]:
    errs: list[dict] = []
    if not isinstance(body, dict):
        return [{"pointer": "", "detail": "body must be a JSON object"}]
    allowed = {"name", "brand_id", "rules", "description"}
    for k in body.keys() - allowed:
        errs.append({"pointer": f"/{k}", "detail": "unknown property"})
    if not partial or "name" in body:
        name = body.get("name")
        if not isinstance(name, str) or not (1 <= len(name.strip()) <= 80):
            errs.append({"pointer": "/name", "detail": "required string, 1-80 characters"})
    if not partial:
        b = body.get("brand_id")
        if not isinstance(b, int) or isinstance(b, bool) or b not in BRANDS:
            errs.append({"pointer": "/brand_id", "detail": f"must be one of {sorted(BRANDS)}"})
    elif "brand_id" in body:
        errs.append({"pointer": "/brand_id", "detail": "brand_id is immutable"})
    if "description" in body and body["description"] is not None and not isinstance(body["description"], str):
        errs.append({"pointer": "/description", "detail": "must be a string or null"})
    rules = body.get("rules", {})
    if "rules" in body:
        if not isinstance(rules, dict):
            errs.append({"pointer": "/rules", "detail": "must be an object"})
            rules = {}
        for k in rules.keys() - {"countries", "min_orders", "consent_channel"}:
            errs.append({"pointer": f"/rules/{k}", "detail": "unknown rule"})
        c = rules.get("countries")
        if c is not None and (not isinstance(c, list) or not set(c) <= COUNTRIES):
            errs.append({"pointer": "/rules/countries", "detail": f"array of {sorted(COUNTRIES)}"})
        m = rules.get("min_orders")
        if m is not None and (not isinstance(m, int) or isinstance(m, bool) or not 0 <= m <= 100):
            errs.append({"pointer": "/rules/min_orders", "detail": "integer 0-100"})
        ch = rules.get("consent_channel")
        if ch is not None and ch not in CHANNELS:
            errs.append({"pointer": "/rules/consent_channel", "detail": "email or sms"})
    return errs


def _etag(a: dict) -> str:
    return '"' + hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest()[:16] + '"'


def _merge_patch(target: Any, patch: Any) -> Any:
    """RFC 7396: objects merge recursively, null deletes, anything else replaces."""
    if not isinstance(patch, dict):
        return patch
    out = dict(target) if isinstance(target, dict) else {}
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = _merge_patch(out.get(k), v)
    return out


def _get(aud_id: str) -> dict:
    if aud_id not in _audiences:
        raise Problem(404, "Not Found", f"Audience {aud_id} does not exist")
    return _audiences[aud_id]


async def _json(request: Request) -> Any:
    try:
        return json.loads(await request.body() or b"null")
    except json.JSONDecodeError as e:
        raise Problem(400, "Bad Request", f"Malformed JSON: {e.msg}")


@router.post("/v2/audiences", status_code=201, tags=["audiences"])
async def create_audience(request: Request, _c: str = Depends(bearer("audiences:write"))) -> JSONResponse:
    body = await _json(request)
    errs = _validate(body)
    if errs:
        raise Problem(422, "Validation failed", f"{len(errs)} problem(s) in the request body",
                      type_="https://esp-lab.example/problems/validation", errors=errs)
    if any(a["brand_id"] == body["brand_id"] and a["name"].lower() == body["name"].strip().lower()
           for a in _audiences.values()):
        raise Problem(409, "Conflict", f"An audience named '{body['name']}' already exists for this brand")
    _seq["aud"] += 1
    aud_id = f"aud_{_seq['aud']:05d}"
    rules = body.get("rules", {})
    a = {"id": aud_id, "name": body["name"].strip(), "brand_id": body["brand_id"],
         "description": body.get("description"), "rules": rules, "size": _size(body["brand_id"], rules),
         "created_at": _now(), "updated_at": _now()}
    _audiences[aud_id] = a
    return JSONResponse(a, status_code=201, headers={"Location": f"/v2/audiences/{aud_id}", "ETag": _etag(a)})


@router.get("/v2/audiences", tags=["audiences"])
def list_audiences(brand_id: int | None = None, limit: int = 20, cursor: str | None = None,
                   _c: str = Depends(bearer("audiences:read"))) -> dict:
    if not 1 <= limit <= 100:
        raise Problem(422, "Validation failed", "limit must be 1-100",
                      type_="https://esp-lab.example/problems/validation",
                      errors=[{"pointer": "#/query/limit", "detail": "1-100"}])
    rows = sorted((a for a in _audiences.values() if brand_id is None or a["brand_id"] == brand_id),
                  key=lambda a: a["id"])
    if cursor:
        rows = [a for a in rows if a["id"] > cursor]
    page = rows[:limit]
    more = len(rows) > limit
    return {"data": page, "has_more": more, "next_cursor": page[-1]["id"] if more else None}


@router.get("/v2/audiences/{aud_id}", tags=["audiences"])
def get_audience(aud_id: str, if_none_match: str | None = Header(default=None),
                 _c: str = Depends(bearer("audiences:read"))) -> Response:
    a = _get(aud_id)
    tag = _etag(a)
    if if_none_match and tag in [t.strip() for t in if_none_match.split(",")]:
        return Response(status_code=304, headers={"ETag": tag})
    return JSONResponse(a, headers={"ETag": tag, "Cache-Control": "private, max-age=0, must-revalidate"})


@router.patch("/v2/audiences/{aud_id}", tags=["audiences"])
async def patch_audience(aud_id: str, request: Request, if_match: str | None = Header(default=None),
                         _c: str = Depends(bearer("audiences:write"))) -> JSONResponse:
    a = _get(aud_id)
    ctype = request.headers.get("content-type", "").split(";")[0].strip()
    if ctype != "application/merge-patch+json":
        raise Problem(415, "Unsupported Media Type", "Use Content-Type: application/merge-patch+json",
                      headers={"Accept-Patch": "application/merge-patch+json"})
    if if_match is None:
        raise Problem(428, "Precondition Required", "Send If-Match with the ETag you last read")
    if if_match.strip() != _etag(a):
        raise Problem(412, "Precondition Failed", "The audience changed since you read it; GET it again")
    patch = await _json(request)
    errs = _validate(patch, partial=True)
    if errs:
        raise Problem(422, "Validation failed", f"{len(errs)} problem(s) in the patch",
                      type_="https://esp-lab.example/problems/validation", errors=errs)
    merged = _merge_patch({k: a[k] for k in ("name", "description", "rules")}, patch)
    a.update({"name": merged.get("name", a["name"]), "description": merged.get("description"),
              "rules": merged.get("rules", {}), "updated_at": _now()})
    a["size"] = _size(a["brand_id"], a["rules"])
    return JSONResponse(a, headers={"ETag": _etag(a)})


@router.delete("/v2/audiences/{aud_id}", status_code=204, tags=["audiences"])
def delete_audience(aud_id: str, _c: str = Depends(bearer("audiences:write"))) -> Response:
    _get(aud_id)
    del _audiences[aud_id]
    return Response(status_code=204)


# ----------------------------------------------------------------------------- async exports
_exports: dict[str, dict] = {}


def _export_view(e: dict) -> dict:
    view = {k: e[k] for k in ("id", "audience_id", "format", "status", "created_at")}
    if e["status"] == "succeeded":
        view.update({"row_count": e["row_count"], "download_url": f"/v2/exports/{e['id']}/download",
                     "completed_at": e["completed_at"]})
    return view


@router.post("/v2/exports", status_code=202, tags=["exports"])
async def create_export(request: Request, _c: str = Depends(bearer("exports:run"))) -> JSONResponse:
    body = await _json(request)
    if not isinstance(body, dict):
        body = {}
    errs = []
    if body.get("audience_id") not in _audiences:
        errs.append({"pointer": "/audience_id", "detail": "must be an existing audience id"})
    if body.get("format", "ndjson") not in {"ndjson", "csv"}:
        errs.append({"pointer": "/format", "detail": "ndjson or csv"})
    if errs:
        raise Problem(422, "Validation failed", "Invalid export request",
                      type_="https://esp-lab.example/problems/validation", errors=errs)
    _seq["exp"] += 1
    e = {"id": f"exp_{_seq['exp']:05d}", "audience_id": body["audience_id"],
         "format": body.get("format", "ndjson"), "status": "queued", "polls": 0, "created_at": _now()}
    _exports[e["id"]] = e
    return JSONResponse(_export_view(e), status_code=202,
                        headers={"Location": f"/v2/exports/{e['id']}", "Retry-After": "1"})


@router.get("/v2/exports/{exp_id}", tags=["exports"])
def get_export(exp_id: str, _c: str = Depends(bearer("exports:run"))) -> JSONResponse:
    e = _exports.get(exp_id)
    if not e:
        raise Problem(404, "Not Found", f"Export {exp_id} does not exist")
    if e["status"] != "succeeded":
        e["polls"] += 1
        e["status"] = "running" if e["polls"] <= POLLS_TO_FINISH else "succeeded"
        if e["status"] == "succeeded":
            e["row_count"] = len(_rows(e))
            e["completed_at"] = _now()
    headers = {} if e["status"] == "succeeded" else {"Retry-After": "1"}
    return JSONResponse(_export_view(e), headers=headers)


def _rows(e: dict) -> list[dict]:
    a = _audiences.get(e["audience_id"])
    if not a:
        return []
    out = []
    for c in CONTACTS:
        cid = int(c["contact_id"])
        r = a["rules"]
        if int(c["brand_id"]) != a["brand_id"]:
            continue
        if r.get("countries") and c["country"] not in r["countries"]:
            continue
        if ORDER_COUNTS[cid] < r.get("min_orders", 0):
            continue
        if r.get("consent_channel") and (cid, r["consent_channel"]) not in OPTED_IN:
            continue
        email_sha = hashlib.sha256(c["email"].strip().lower().encode()).hexdigest()
        out.append({"contact_id": cid, "country": c["country"], "orders": ORDER_COUNTS[cid],
                    "email_sha256": email_sha})
    return out


@router.get("/v2/exports/{exp_id}/download", tags=["exports"])
def download_export(exp_id: str, _c: str = Depends(bearer("exports:run"))) -> Response:
    e = _exports.get(exp_id)
    if not e:
        raise Problem(404, "Not Found", f"Export {exp_id} does not exist")
    if e["status"] != "succeeded":
        raise Problem(409, "Conflict", "Export is not finished; poll GET /v2/exports/{id}",
                      headers={"Retry-After": "1"})
    rows = _rows(e)
    if e["format"] == "csv":
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=["contact_id", "country", "orders", "email_sha256"])
        w.writeheader()
        w.writerows(rows)
        return PlainTextResponse(buf.getvalue(), media_type="text/csv")
    return PlainTextResponse("".join(json.dumps(r) + "\n" for r in rows), media_type="application/x-ndjson")


# ----------------------------------------------------------------------------- lab helpers
@router.post("/v2/_lab/reset", tags=["lab"], include_in_schema=False)
def reset() -> dict:
    """Clears audiences, exports and tokens so collection runs are repeatable."""
    _audiences.clear()
    _exports.clear()
    _tokens.clear()
    _seq.update(aud=0, exp=0)
    return {"reset": True}


@router.post("/v2/_lab/expire-tokens", tags=["lab"], include_in_schema=False)
def expire_tokens() -> dict:
    """Expires every issued token, to practise refresh handling in Postman."""
    for t, (exp, scopes, cid) in list(_tokens.items()):
        _tokens[t] = (0, scopes, cid)
    return {"expired": len(_tokens)}

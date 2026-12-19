"""
A small local stand-in for the Databricks REST APIs the lab's clients call, so they can be tested
without a workspace. It follows the public request/response shapes:

* SQL Statement Execution API 2.0: POST /api/2.0/sql/statements, GET /api/2.0/sql/statements/{id},
  GET .../result/chunks/{n}, POST .../cancel. Results are INLINE JSON_ARRAY with string values,
  split into chunks so clients must follow `next_chunk_internal_link`.
* Jobs API 2.2: POST /api/2.2/jobs/run-now, GET /api/2.2/jobs/runs/get.

Queries run in DuckDB over the ESP CSVs. Behaviour switches for testing: `wait_timeout: "0s"`
returns PENDING first; POST /mock/rate-limit?n=2 makes the next 2 calls return 429 + Retry-After.

    uvicorn labs.databricks.src.mock_databricks:app --port 8090
"""
from __future__ import annotations

import itertools
import re
import threading
import uuid
from pathlib import Path

import duckdb
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

DATA = Path(__file__).resolve().parents[2] / "sql" / "data"
TOKEN = "dapi-local-test-token"
CHUNK_ROWS = 100

app = FastAPI(title="Mock Databricks REST API")
_lock = threading.Lock()
_db = duckdb.connect()
for f in sorted(DATA.glob("*.csv")):
    _db.execute(f"CREATE TABLE {f.stem} AS SELECT * FROM read_csv_auto('{f.as_posix()}', header=true)")
_statements: dict[str, dict] = {}
_runs: dict[int, dict] = {}
_run_ids = itertools.count(1001)
_state = {"rate_limit": 0}

DUCK_TO_DBX = {"BIGINT": "LONG", "INTEGER": "INT", "DOUBLE": "DOUBLE", "VARCHAR": "STRING", "BOOLEAN": "BOOLEAN",
               "TIMESTAMP": "TIMESTAMP", "DATE": "DATE", "HUGEINT": "LONG", "FLOAT": "FLOAT"}


@app.middleware("http")
async def auth_and_limits(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        if request.headers.get("authorization") != f"Bearer {TOKEN}":
            return JSONResponse({"error_code": "UNAUTHENTICATED", "message": "Invalid access token."}, 401)
        with _lock:
            if _state["rate_limit"] > 0:
                _state["rate_limit"] -= 1
                return JSONResponse({"error_code": "REQUEST_LIMIT_EXCEEDED", "message": "Too many requests"},
                                    429, headers={"Retry-After": "1"})
    return await call_next(request)


@app.post("/mock/rate-limit")
def set_rate_limit(n: int = 1):
    _state["rate_limit"] = n
    return {"rate_limit": n}


def _type_name(duck_type: str) -> str:
    base = duck_type.split("(")[0].upper()
    return "DECIMAL" if base == "DECIMAL" else DUCK_TO_DBX.get(base, "STRING")


def _run_sql(sql: str, params: list[dict]) -> dict:
    named = {p["name"]: p.get("value") for p in params or []}
    duck_sql = re.sub(r"(?<!:):([A-Za-z_]\w*)", r"$\1", sql)         # :name → $name, leave :: casts alone
    duck_sql = re.sub(r"\b\w+\.esp_(?:bronze|silver|gold)\.", "", duck_sql)   # ignore catalog.schema prefixes
    try:
        with _lock:
            rel = _db.execute(duck_sql, named) if named else _db.execute(duck_sql)
            rows = rel.fetchall()
            desc = rel.description
    except duckdb.Error as e:
        return {"status": {"state": "FAILED", "error": {"error_code": "BAD_REQUEST", "message": str(e)}}}
    cols = [{"name": d[0], "type_name": _type_name(str(d[1])), "type_text": str(d[1]), "position": i}
            for i, d in enumerate(desc)]
    data = [[None if v is None else str(v) for v in r] for r in rows]
    chunks = [data[i:i + CHUNK_ROWS] for i in range(0, len(data), CHUNK_ROWS)] or [[]]
    return {"status": {"state": "SUCCEEDED"}, "cols": cols, "chunks": chunks, "total": len(data)}


def _chunk_payload(sid: str, st: dict, n: int) -> dict:
    rows = st["chunks"][n]
    out = {"chunk_index": n, "row_offset": n * CHUNK_ROWS, "row_count": len(rows), "data_array": rows}
    if n + 1 < len(st["chunks"]):
        out["next_chunk_index"] = n + 1
        out["next_chunk_internal_link"] = f"/api/2.0/sql/statements/{sid}/result/chunks/{n + 1}"
    return out


def _statement_view(sid: str) -> dict:
    st = _statements[sid]
    if st["status"]["state"] != "SUCCEEDED":
        return {"statement_id": sid, "status": st["status"]}
    manifest = {"format": "JSON_ARRAY", "schema": {"column_count": len(st["cols"]), "columns": st["cols"]},
                "total_chunk_count": len(st["chunks"]), "total_row_count": st["total"], "truncated": False,
                "chunks": [{"chunk_index": i, "row_offset": i * CHUNK_ROWS, "row_count": len(c)}
                           for i, c in enumerate(st["chunks"])]}
    return {"statement_id": sid, "status": st["status"], "manifest": manifest, "result": _chunk_payload(sid, st, 0)}


@app.post("/api/2.0/sql/statements")
async def execute(request: Request):
    body = await request.json()
    if not body.get("warehouse_id"):
        raise HTTPException(400, {"error_code": "INVALID_PARAMETER_VALUE", "message": "warehouse_id is required"})
    if body.get("disposition", "INLINE") != "INLINE" or body.get("format", "JSON_ARRAY") != "JSON_ARRAY":
        raise HTTPException(400, {"error_code": "INVALID_PARAMETER_VALUE",
                                  "message": "mock supports INLINE + JSON_ARRAY only"})
    sid = f"01f0{uuid.uuid4().hex[:28]}"
    result = _run_sql(body["statement"], body.get("parameters", []))
    if body.get("wait_timeout", "10s") == "0s" and result["status"]["state"] == "SUCCEEDED":
        result["_final_status"] = result["status"]     # simulate a warehouse that's still working:
        result["_stages"] = [{"state": "RUNNING"}]       # PENDING now, RUNNING on the next poll, then done
        result["status"] = {"state": "PENDING"}
    _statements[sid] = result
    return _statement_view(sid)


@app.get("/api/2.0/sql/statements/{sid}")
def get_statement(sid: str):
    st = _statements.get(sid) or {}
    if not st:
        raise HTTPException(404, {"error_code": "NOT_FOUND", "message": "statement not found"})
    if st.get("_stages"):
        st["status"] = st["_stages"].pop(0)
    elif "_final_status" in st:
        st["status"] = st.pop("_final_status")
    return _statement_view(sid)


@app.get("/api/2.0/sql/statements/{sid}/result/chunks/{n}")
def get_chunk(sid: str, n: int):
    st = _statements.get(sid)
    if not st or st["status"]["state"] != "SUCCEEDED" or n >= len(st["chunks"]):
        raise HTTPException(404, {"error_code": "NOT_FOUND", "message": "chunk not found"})
    return _chunk_payload(sid, st, n)


@app.post("/api/2.0/sql/statements/{sid}/cancel")
def cancel(sid: str):
    if sid in _statements:
        _statements[sid]["status"] = {"state": "CANCELED"}
    return {}


# ---------------------------------------------------------------- Jobs API 2.2
LIFECYCLE = ["QUEUED", "PENDING", "RUNNING", "TERMINATED"]


@app.post("/api/2.2/jobs/run-now")
async def run_now(request: Request):
    body = await request.json()
    run_id = next(_run_ids)
    _runs[run_id] = {"job_id": body["job_id"], "polls": 0, "job_parameters": body.get("job_parameters", {})}
    return {"run_id": run_id, "number_in_job": run_id}


@app.get("/api/2.2/jobs/runs/get")
def runs_get(run_id: int):
    r = _runs.get(run_id)
    if r is None:
        raise HTTPException(404, {"error_code": "RESOURCE_DOES_NOT_EXIST", "message": f"Run {run_id} does not exist."})
    stage = LIFECYCLE[min(r["polls"], len(LIFECYCLE) - 1)]
    r["polls"] += 1
    state = {"life_cycle_state": stage, "state_message": ""}
    if stage == "TERMINATED":
        failed = r["job_id"] == 666                     # a job id that always fails, for tests
        state["result_state"] = "FAILED" if failed else "SUCCESS"
        state["state_message"] = "Task gold failed: AnalysisException" if failed else ""
    return {"run_id": run_id, "job_id": r["job_id"], "state": state,
            "run_page_url": f"https://example.cloud.databricks.com/jobs/{r['job_id']}/runs/{run_id}",
            "job_parameters": [{"name": k, "value": v} for k, v in r["job_parameters"].items()]}

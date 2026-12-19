"""
D6: Calling Databricks from outside the platform over REST, the way an app, a reverse-ETL tool
or an orchestrator does.

* `SqlClient` runs SQL on a SQL warehouse with the Statement Execution API 2.0: named parameters
  (never string-concatenated values), hybrid wait (`wait_timeout` then polling), chunked results
  via `next_chunk_internal_link`, typed values (the API returns every value as a string), cancel
  on timeout, and retry with back-off on 429/503 honouring `Retry-After`.
* `JobsClient` triggers a Lakeflow Job with Jobs API 2.2 and waits for a terminal state.

Auth: a bearer token. Locally that's the mock's token; for a real workspace use OAuth (U2M for
people, M2M with a service principal for apps) rather than a personal access token, ideally via
the Databricks SDK, which does all of this for you:

    from databricks.sdk import WorkspaceClient
    w = WorkspaceClient()                      # reads DATABRICKS_HOST + auth from env / ~/.databrickscfg
    r = w.statement_execution.execute_statement(warehouse_id=..., statement="SELECT 1", wait_timeout="30s")
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import requests

TERMINAL_SQL = {"SUCCEEDED", "FAILED", "CANCELED", "CLOSED"}
TERMINAL_RUN = {"TERMINATED", "SKIPPED", "INTERNAL_ERROR"}


class DatabricksError(RuntimeError):
    def __init__(self, message: str, error_code: str | None = None, status: int | None = None):
        super().__init__(message)
        self.error_code, self.status = error_code, status


@dataclass
class _Http:
    host: str
    token: str
    max_retries: int = 5
    timeout: float = 30.0

    def __post_init__(self):
        self.host = self.host.rstrip("/")
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {self.token}", "User-Agent": "sa-skills-labs/1.0"})

    def call(self, method: str, path: str, **kw) -> dict:
        for attempt in range(self.max_retries + 1):
            r = self.s.request(method, f"{self.host}{path}", timeout=self.timeout, **kw)
            if r.status_code in (429, 503) and attempt < self.max_retries:
                wait = float(r.headers.get("Retry-After", 2 ** attempt))
                time.sleep(min(wait, 30))
                continue
            if r.status_code >= 400:
                try:
                    body = r.json()
                    detail = body.get("detail", body)
                except ValueError:
                    detail = {"message": r.text}
                raise DatabricksError(detail.get("message", str(detail)), detail.get("error_code"), r.status_code)
            return r.json() if r.content else {}
        raise DatabricksError("retries exhausted", "REQUEST_LIMIT_EXCEEDED", 429)   # pragma: no cover


def _param(name: str, value: Any) -> dict:
    """Statement Execution API parameter. Values travel as strings with an explicit SQL type."""
    if isinstance(value, bool):
        return {"name": name, "value": str(value).lower(), "type": "BOOLEAN"}
    if isinstance(value, int):
        return {"name": name, "value": str(value), "type": "BIGINT"}
    if isinstance(value, float):
        return {"name": name, "value": repr(value), "type": "DOUBLE"}
    if isinstance(value, Decimal):
        return {"name": name, "value": str(value), "type": "DECIMAL(38,6)"}
    if value is None:
        return {"name": name, "value": None, "type": "STRING"}
    return {"name": name, "value": str(value), "type": "STRING"}


def _convert(value: str | None, type_name: str) -> Any:
    if value is None:
        return None
    t = type_name.upper()
    if t in ("INT", "LONG", "SHORT", "BYTE", "BIGINT"):
        return int(value)
    if t in ("DOUBLE", "FLOAT"):
        return float(value)
    if t == "DECIMAL":
        return Decimal(value)
    if t == "BOOLEAN":
        return value.lower() == "true"
    return value                                         # STRING, DATE, TIMESTAMP stay ISO strings


class SqlClient:
    def __init__(self, host: str, token: str, warehouse_id: str, catalog: str | None = None,
                 schema: str | None = None, poll_interval: float = 0.5, max_wait: float = 300):
        self.http = _Http(host, token)
        self.warehouse_id, self.catalog, self.schema = warehouse_id, catalog, schema
        self.poll_interval, self.max_wait = poll_interval, max_wait

    @classmethod
    def from_env(cls) -> "SqlClient":
        return cls(os.environ["DATABRICKS_HOST"], os.environ["DATABRICKS_TOKEN"], os.environ["DATABRICKS_WAREHOUSE_ID"],
                   os.environ.get("ESP_CATALOG"), os.environ.get("ESP_SCHEMA"))

    def query(self, sql: str, params: dict[str, Any] | None = None, wait_timeout: str = "10s") -> list[dict]:
        body = {"warehouse_id": self.warehouse_id, "statement": sql, "wait_timeout": wait_timeout,
                "on_wait_timeout": "CONTINUE", "disposition": "INLINE", "format": "JSON_ARRAY",
                "parameters": [_param(k, v) for k, v in (params or {}).items()]}
        if self.catalog:
            body["catalog"] = self.catalog
        if self.schema:
            body["schema"] = self.schema
        resp = self.http.call("POST", "/api/2.0/sql/statements", json=body)
        resp = self._wait(resp)
        return self._rows(resp)

    def _wait(self, resp: dict) -> dict:
        sid, deadline, delay = resp["statement_id"], time.monotonic() + self.max_wait, self.poll_interval
        while resp["status"]["state"] not in TERMINAL_SQL:
            if time.monotonic() > deadline:
                self.http.call("POST", f"/api/2.0/sql/statements/{sid}/cancel")
                raise DatabricksError(f"statement {sid} timed out and was cancelled", "TIMEOUT")
            time.sleep(delay)
            delay = min(delay * 2, 5)
            resp = self.http.call("GET", f"/api/2.0/sql/statements/{sid}")
        state = resp["status"]["state"]
        if state != "SUCCEEDED":
            err = resp["status"].get("error", {})
            raise DatabricksError(err.get("message", state), err.get("error_code", state))
        return resp

    def _rows(self, resp: dict) -> list[dict]:
        cols = resp["manifest"]["schema"]["columns"]
        names, types = [c["name"] for c in cols], [c["type_name"] for c in cols]
        out, chunk = [], resp.get("result", {})
        while True:
            for row in chunk.get("data_array", []) or []:
                out.append({n: _convert(v, t) for n, v, t in zip(names, row, types)})
            link = chunk.get("next_chunk_internal_link")
            if not link:
                break
            chunk = self.http.call("GET", link)
        expected = resp["manifest"].get("total_row_count")
        if expected is not None and expected != len(out):
            raise DatabricksError(f"expected {expected} rows, got {len(out)}", "INCOMPLETE_RESULT")
        return out


class JobsClient:
    def __init__(self, host: str, token: str, poll_interval: float = 0.5, max_wait: float = 3600):
        self.http = _Http(host, token)
        self.poll_interval, self.max_wait = poll_interval, max_wait

    def run_and_wait(self, job_id: int, job_parameters: dict[str, str] | None = None) -> dict:
        run = self.http.call("POST", "/api/2.2/jobs/run-now",
                             json={"job_id": job_id, "job_parameters": job_parameters or {}})
        deadline, delay = time.monotonic() + self.max_wait, self.poll_interval
        seen = []
        while True:
            r = self.http.call("GET", "/api/2.2/jobs/runs/get", params={"run_id": run["run_id"]})
            st = r["state"]
            if not seen or seen[-1] != st["life_cycle_state"]:
                seen.append(st["life_cycle_state"])
            if st["life_cycle_state"] in TERMINAL_RUN:
                break
            if time.monotonic() > deadline:
                raise DatabricksError(f"run {run['run_id']} still {st['life_cycle_state']}", "TIMEOUT")
            time.sleep(delay)
            delay = min(delay * 1.5, 30)
        result = st.get("result_state")
        if result != "SUCCESS":
            raise DatabricksError(f"run {run['run_id']} {result}: {st.get('state_message')} ({r.get('run_page_url')})",
                                  result)
        return {"run_id": run["run_id"], "result_state": result, "lifecycle": seen, "url": r.get("run_page_url")}


if __name__ == "__main__":
    import threading

    import uvicorn

    from mock_databricks import TOKEN, app
    server = uvicorn.Server(uvicorn.Config(app, port=8090, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.1)
    sql = SqlClient("http://127.0.0.1:8090", TOKEN, warehouse_id="2xs-free", poll_interval=0.1)
    rows = sql.query("""SELECT b.name AS brand, COUNT(*) AS orders, ROUND(SUM(o.revenue_gbp), 2) AS revenue
                        FROM orders o JOIN contacts c USING (contact_id) JOIN brands b USING (brand_id)
                        WHERE b.brand_id = :brand GROUP BY ALL""", {"brand": 3})
    print("parameterised query:", rows)
    many = sql.query("SELECT * FROM events", wait_timeout="0s")
    print(f"async + chunked: {len(many)} rows across {-(-len(many) // 100)} chunks; first: {many[0]}")
    print("job run:", JobsClient("http://127.0.0.1:8090", TOKEN, poll_interval=0.1).run_and_wait(
        123, {"as_of": "2026-12-01"}))
    server.should_exit = True

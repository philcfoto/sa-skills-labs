"""
Lab A4: Amazon Ads: the Sponsored Ads reporting API (v3, async) and Amazon Marketing Cloud (AMC).

Two halves, because SAs get asked about both:

  1. Reporting API v3. You POST /reporting/reports, get a reportId with status PENDING, poll
     GET /reporting/reports/{id} until COMPLETED, then download gzipped JSON from the url.
     Generation can take hours, and Sponsored Products numbers keep moving for days afterwards (attribution window),
     so pipelines must re-pull recent days. The client below takes a `transport` callable so it
     runs offline against a fake.
  2. AMC. A clean room (built on AWS Clean Rooms) where you write SQL over pseudonymous ad events
     and get aggregates back only. Rows below the aggregation threshold are suppressed. We recreate that in
     DuckDB with synthetic AMC-shaped tables so you can see *why* a detailed query comes back empty.
"""

from __future__ import annotations

import gzip
import json
import random
import time
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

import duckdb

ADS_API = "https://advertising-api-eu.amazon.com"   # EU endpoint (UK sits here); NA and FE have their own
AMC_MIN_USERS = 100        # practitioner guidance: rows need ~100 distinct users (Amazon doesn't publish one number)
AMC_MIN_AUDIENCE = 2_000   # rule-based AMC audiences need at least 2,000 user_ids


# ------------------------------------------------------------------ reporting API v3
def sp_campaign_report_request(start: date, end: date) -> dict:
    if (end - start).days > 31:
        raise ValueError("v3 reports cover at most 31 days per request: split the range")
    return {
        "name": f"SP campaigns {start}..{end}",
        "startDate": start.isoformat(), "endDate": end.isoformat(),
        "configuration": {
            "adProduct": "SPONSORED_PRODUCTS", "reportTypeId": "spCampaigns",
            "groupBy": ["campaign"], "timeUnit": "DAILY", "format": "GZIP_JSON",
            "columns": ["date", "campaignId", "campaignName", "impressions", "clicks", "cost",
                        "sales14d", "purchases14d"],
        },
    }


def headers(client_id: str, profile_id: str, token: str, kind: str = "create") -> dict:
    media = {"create": "application/vnd.createasyncreportrequest.v3+json",
             "status": "application/vnd.getasyncreportresponse.v3+json"}[kind]
    return {"Authorization": f"Bearer {token}", "Amazon-Advertising-API-ClientId": client_id,
            "Amazon-Advertising-API-Scope": profile_id,     # the profile = marketplace + advertiser
            "Content-Type": media, "Accept": media}


Transport = Callable[[str, str, dict | None], dict]   # (method, path, body) -> json


def run_report(transport: Transport, body: dict, *, sleep: Callable[[float], None] = time.sleep,
               max_wait_s: float = 3 * 3600) -> list[dict]:
    """Create, poll with capped exponential back-off, download. Raises on FAILED or timeout."""
    created = transport("POST", "/reporting/reports", body)
    report_id, waited, delay = created["reportId"], 0.0, 5.0
    while True:
        st = transport("GET", f"/reporting/reports/{report_id}", None)
        if st["status"] == "COMPLETED":
            raw = transport("DOWNLOAD", st["url"], None)["bytes"]
            return json.loads(gzip.decompress(raw))
        if st["status"] == "FAILED":
            raise RuntimeError(f"report {report_id} failed: {st.get('failureReason')}")
        if waited >= max_wait_s:
            raise TimeoutError(f"report {report_id} still {st['status']} after {waited:.0f}s")
        sleep(delay)
        waited += delay
        delay = min(delay * 2, 300)


def kpis(rows: list[dict]) -> dict:
    cost = sum(r["cost"] for r in rows)
    sales = sum(r["sales14d"] for r in rows)
    clicks = sum(r["clicks"] for r in rows)
    return {"cost": round(cost, 2), "sales": round(sales, 2),
            "acos": round(cost / sales, 4) if sales else None,     # ad cost of sales (lower is better)
            "roas": round(sales / cost, 2) if cost else None,      # inverse of ACOS
            "cpc": round(cost / clicks, 2) if clicks else None}


def days_to_repull(today: date, window_days: int = 14) -> list[date]:
    """Attributed sales keep arriving for the attribution window, so re-pull recent days each run."""
    return [today - timedelta(days=d) for d in range(1, window_days + 1)]


# ------------------------------------------------------------------ AMC in DuckDB
def synthetic_amc(seed: int = 42, users: int = 6_000) -> duckdb.DuckDBPyConnection:
    """AMC-shaped tables: dsp_impressions, sponsored_ads_traffic, amazon_attributed_events_by_conversion_time.
    Column names are simplified from the AMC data dictionary."""
    rng = random.Random(seed)
    con = duckdb.connect()
    con.execute("CREATE TABLE dsp_impressions(user_id VARCHAR, campaign VARCHAR, postal_code VARCHAR, device VARCHAR, ts TIMESTAMP)")
    con.execute("CREATE TABLE sponsored_ads_traffic(user_id VARCHAR, campaign VARCHAR, ts TIMESTAMP)")
    con.execute("CREATE TABLE amazon_attributed_events_by_conversion_time(user_id VARCHAR, asin VARCHAR, "
                "new_to_brand BOOLEAN, total_product_sales DOUBLE, ts TIMESTAMP)")
    postcodes = ["MK1", "MK2", "MK3"] + [f"MK{n}" for n in range(4, 46)]  # a few big, many small
    imps, clicks, convs = [], [], []
    for u in range(users):
        uid = f"u{u:05d}"
        saw_dsp = rng.random() < 0.55
        saw_sp = rng.random() < 0.45
        pc = rng.choice(postcodes[:3]) if rng.random() < 0.5 else rng.choice(postcodes[3:])
        device = rng.choice(["TV", "PHONE", "PC"])
        if saw_dsp:
            for _ in range(rng.randint(1, 4)):
                imps.append((uid, rng.choice(["DSP_Awareness_CTV", "DSP_Retarget_Display"]), pc,
                             device, f"2026-11-{rng.randint(1, 20):02d} 12:00:00"))
        if saw_sp:
            clicks.append((uid, "SP_Generic_Keywords", f"2026-11-{rng.randint(5, 25):02d} 18:00:00"))
        p = 0.02 + (0.05 if saw_dsp else 0) + (0.08 if saw_sp else 0) + (0.06 if saw_dsp and saw_sp else 0)
        if rng.random() < p:
            convs.append((uid, rng.choice(["B0LAB0001", "B0LAB0002"]), rng.random() < 0.6,
                          round(rng.uniform(15, 120), 2), f"2026-11-{rng.randint(20, 30):02d} 20:00:00"))
    con.executemany("INSERT INTO dsp_impressions VALUES (?,?,?,?,?)", imps)
    con.executemany("INSERT INTO sponsored_ads_traffic VALUES (?,?,?)", clicks)
    con.executemany("INSERT INTO amazon_attributed_events_by_conversion_time VALUES (?,?,?,?,?)", convs)
    return con


PATH_TO_CONVERSION = """
WITH exposure AS (
  SELECT u.user_id,
         MAX(CASE WHEN src = 'dsp' THEN 1 ELSE 0 END) AS dsp,
         MAX(CASE WHEN src = 'sp'  THEN 1 ELSE 0 END) AS sp
  FROM (SELECT user_id, 'dsp' AS src FROM dsp_impressions
        UNION ALL SELECT user_id, 'sp' FROM sponsored_ads_traffic) u
  GROUP BY 1
)
SELECT CASE WHEN dsp = 1 AND sp = 1 THEN 'DSP + Sponsored Products'
            WHEN dsp = 1 THEN 'DSP only' ELSE 'Sponsored Products only' END AS path,
       COUNT(DISTINCT e.user_id)                                AS users,
       COUNT(DISTINCT c.user_id)                                AS purchasers,
       ROUND(COUNT(DISTINCT c.user_id) * 1.0 / COUNT(DISTINCT e.user_id), 4) AS conv_rate
FROM exposure e
LEFT JOIN amazon_attributed_events_by_conversion_time c USING (user_id)
GROUP BY 1 ORDER BY conv_rate DESC
"""

BY_POSTCODE_AND_DEVICE = """
SELECT i.postal_code, i.device,
       COUNT(DISTINCT i.user_id) AS users,
       COUNT(DISTINCT c.user_id) AS purchasers
FROM dsp_impressions i
LEFT JOIN amazon_attributed_events_by_conversion_time c USING (user_id)
GROUP BY 1, 2
"""

NEW_TO_BRAND = """
SELECT asin, SUM(CASE WHEN new_to_brand THEN total_product_sales ELSE 0 END) AS ntb_sales,
       SUM(total_product_sales) AS sales, COUNT(DISTINCT user_id) AS users
FROM amazon_attributed_events_by_conversion_time GROUP BY 1
"""


@dataclass
class AmcResult:
    rows: list[dict]
    filtered: int
    filtered_summary: dict | None


def amc_query(con: duckdb.DuckDBPyConnection, sql: str, *, user_col: str = "users",
              min_users: int = AMC_MIN_USERS) -> AmcResult:
    """Run SQL, then apply the clean-room rule: drop any output row representing fewer than min_users
    distinct users. Like Ads Data Hub's 'filtered row summary', dropped rows are rolled into one
    total so the grand total still reconciles, if that summary itself clears the threshold."""
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    keep = [r for r in rows if r[user_col] >= min_users]
    dropped = [r for r in rows if r[user_col] < min_users]
    summary = None
    if dropped:
        tot = {c: sum(r[c] for r in dropped) for c in cols if isinstance(dropped[0][c], (int, float)) and c != "conv_rate"}
        if tot.get(user_col, 0) >= min_users:
            summary = {"label": "filtered row summary", **tot}
    return AmcResult(keep, len(dropped), summary)


def audience_ok(con: duckdb.DuckDBPyConnection, sql: str) -> tuple[bool, int]:
    """Rule-based AMC audiences: final SELECT returns only user_id, and needs >= 2,000 of them."""
    n = con.execute(f"SELECT COUNT(DISTINCT user_id) FROM ({sql})").fetchone()[0]
    return n >= AMC_MIN_AUDIENCE, n


if __name__ == "__main__":
    con = synthetic_amc()
    print("Path to conversion (AMC style):")
    for r in amc_query(con, PATH_TO_CONVERSION).rows:
        print(f"  {r['path']:26} users={r['users']:5}  conv_rate={r['conv_rate']:.2%}")
    detailed = amc_query(con, BY_POSTCODE_AND_DEVICE)
    print(f"Postcode x device: {len(detailed.rows)} rows returned, {detailed.filtered} suppressed (<{AMC_MIN_USERS} users)")
    ok, n = audience_ok(con, "SELECT user_id FROM sponsored_ads_traffic")
    print(f"Audience 'clicked SP, any time': {n} users -> {'usable' if ok else 'too small'}")

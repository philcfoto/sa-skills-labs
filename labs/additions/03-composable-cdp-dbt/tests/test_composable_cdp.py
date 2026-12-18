"""Tests for the composable CDP lab. Requires `dbt build` to have produced dbt/cdp.duckdb
(the CI job and the README quick start both do this first)."""
import json
import sys
from pathlib import Path

import duckdb
import pytest
import sqlglot

LAB = Path(__file__).resolve().parents[1]
DB = LAB / "dbt" / "cdp.duckdb"
sys.path.insert(0, str(LAB / "reverse_etl"))

from sync_audience import meta_audience_payload, plan_sync, run_sync, sha256  # noqa: E402

pytestmark = pytest.mark.skipif(not DB.exists(), reason="run `dbt build` in dbt/ first")


def q(sql):
    con = duckdb.connect(str(DB), read_only=True)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_audience_respects_consent_and_rules():
    bad = q("""
        select count(*) from audience_lapsing_vip_email a join dim_customers d using (contact_id)
        where not d.email_opt_in or d.rfm_segment <> 'high_value_lapsing' or d.days_since_last_order < 90
    """)
    assert bad == [(0,)]
    assert q("select count(*) from audience_lapsing_vip_email")[0][0] > 0


def test_every_contact_lands_in_dim_customers():
    # Staging views read CSVs relative to dbt/, so count the source file directly.
    csv_rows = sum(1 for _ in open(LAB.parents[1] / "sql" / "data" / "contacts.csv")) - 1
    assert q("select count(*) from dim_customers")[0][0] == csv_rows


def test_reverse_etl_sends_only_diffs(tmp_path):
    sent = []
    state = tmp_path / "state.json"
    first = run_sync(DB, state, lambda dest, payload: sent.append((dest, payload)))
    assert len(first.adds) > 0 and first.removes == []
    n_first = len(sent)

    second = run_sync(DB, state, lambda dest, payload: sent.append((dest, payload)))
    assert second.adds == [] and second.removes == [] and len(sent) == n_first  # nothing to do

    # Simulate someone leaving the audience since last sync
    ids = json.loads(state.read_text())["contact_ids"]
    state.write_text(json.dumps({"contact_ids": ids + ["999999"]}))
    third = run_sync(DB, state, lambda dest, payload: sent.append((dest, payload)))
    assert third.removes == ["999999"]


def test_meta_payload_is_hashed_never_plaintext():
    p = meta_audience_payload([{"email": "  Sofia.1@Example.com "}])
    assert p["payload"]["data"] == [[sha256("sofia.1@example.com")]]
    assert "example.com" not in json.dumps(p)


def test_plan_sync_set_logic():
    plan = plan_sync([{"contact_id": 1}, {"contact_id": 2}], {"2", "3"})
    assert [r["contact_id"] for r in plan.adds] == [1] and plan.removes == ["3"] and plan.unchanged == 1


@pytest.mark.parametrize(
    "path,dialect",
    [
        ("bigquery/ga4_export_cookbook.sql", "bigquery"),
        # bqml_purchase_propensity.sql is not checked: sqlglot can't parse ML.EVALUATE(MODEL ...)
        ("snowflake/setup.sql", "snowflake"),
    ],
)
def test_warehouse_sql_parses(path, dialect):
    statements = sqlglot.parse((LAB / path).read_text(), read=dialect)
    assert len([s for s in statements if s is not None]) >= 4

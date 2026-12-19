# Run from repo root:  pytest labs/databricks -q
# Starts one local Spark + Delta session, builds the medallion once, then exercises every lab.
import ast
import re
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import pytest
import yaml

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "src"))

import delta_ops as d  # noqa: E402
import governance as gov  # noqa: E402
import medallion as med  # noqa: E402
from quality import RULES, split_valid  # noqa: E402
from spark_session import Namespace, get_spark  # noqa: E402

NS = Namespace()


@pytest.fixture(scope="session")
def spark(tmp_path_factory):
    s = get_spark(warehouse=str(tmp_path_factory.mktemp("warehouse")))
    yield s
    s.stop()


@pytest.fixture(scope="session")
def built(spark):
    return med.run_all(spark, NS)


# ---------------------------------------------------------------- data quality
def test_quality_rules_quarantine_with_reasons(spark):
    df = spark.createDataFrame([(1, 1, "a@b.com"), (2, 9, "a@b.com"), (None, 1, "nope"), (4, 2, None)],
                               "contact_id long, brand_id int, email string")
    good, bad = split_valid(df, "contacts")
    assert [r.contact_id for r in good.collect()] == [1]
    reasons = {r.contact_id: set(r._failed_rules) for r in bad.collect()}
    assert reasons[2] == {"known_brand"}
    assert reasons[None] == {"valid_contact_id", "valid_email"}
    assert reasons[4] == {"valid_email"}                      # NULL counts as a failure, not a pass


# ---------------------------------------------------------------- D1 medallion
def test_bronze_lands_everything_as_strings_with_lineage(spark, built):
    assert built["bronze"]["contacts"] == 1755 and built["bronze"]["events"] == 4295
    bronze = spark.table(NS.table("bronze", "orders"))
    assert {f.dataType.simpleString() for f in bronze.schema if not f.name.startswith("_")} == {"string"}
    assert bronze.filter("_source_file LIKE '%orders.csv'").count() == bronze.count()


def test_silver_normalises_and_dedupes_contacts(spark, built):
    c = spark.table(NS.table("silver", "contacts"))
    assert built["silver"]["contacts"] == 1740                # 15 same-brand duplicate emails merged
    assert c.filter("email <> lower(email)").count() == 0
    assert c.groupBy("brand_id", "email").count().filter("count > 1").count() == 0
    # orders from merged duplicates are re-pointed, so no order is orphaned
    orphans = spark.table(NS.table("silver", "orders")).join(c, "contact_id", "left_anti").count()
    assert orphans == 0


def test_gold_campaign_rates_and_audience_are_safe(spark, built):
    perf = spark.table(NS.table("gold", "campaign_performance"))
    assert perf.count() == 35
    assert perf.filter("open_rate < 0 OR open_rate > 1 OR click_rate > 1").count() == 0
    aud = spark.table(NS.table("gold", "activation_audience"))
    assert aud.count() > 0 and "email" not in aud.columns
    assert aud.filter("length(email_sha256) <> 64").count() == 0
    not_opted = aud.join(spark.table(NS.table("silver", "consents_current"))
                         .filter("channel = 'email' AND status = 'opted_in'"), "contact_id", "left_anti")
    assert not_opted.count() == 0
    segs = {r.segment for r in spark.table(NS.table("gold", "contact_rfm")).select("segment").distinct().collect()}
    assert {"Champions", "At risk", "Hibernating"} <= segs


# ---------------------------------------------------------------- D2 Delta
def test_merge_upserts_only_changed_rows_and_is_idempotent(spark, built):
    m = d.merge_contacts(spark, NS, d.contact_changes(spark))
    assert m["operation"] == "MERGE" and m["quarantined"] == 1
    assert m["metrics"]["numTargetRowsUpdated"] == 2 and m["metrics"]["numTargetRowsInserted"] == 1
    again = d.merge_contacts(spark, NS, d.contact_changes(spark))
    assert again["metrics"]["numTargetRowsUpdated"] == 0 and again["metrics"]["numTargetRowsInserted"] == 0
    cdf = d.change_feed(spark, NS.table("silver", "contacts"), m["version"])
    kinds = {r._change_type for r in cdf.select("_change_type").distinct().collect()}
    assert kinds == {"insert", "update_preimage", "update_postimage"}


def test_scd2_closes_old_row_and_answers_point_in_time(spark, built):
    d.init_consent_history(spark, NS)
    d.apply_consent_scd2(spark, NS, d.consent_changes(spark))
    h = spark.table(NS.table("silver", "consent_history"))
    rows = h.filter("contact_id = 1 AND channel = 'email'").orderBy("valid_from").collect()
    assert [r.status for r in rows] == ["opted_in", "opted_out"]
    assert rows[0].is_current is False and rows[0].valid_to == rows[1].valid_from and rows[1].is_current
    assert h.filter("contact_id = 1 AND channel = 'sms'").count() == 1        # unchanged: no new version
    assert h.groupBy("contact_id", "channel").agg({"is_current": "count"}).count() == 5265
    assert h.filter("is_current").groupBy("contact_id", "channel").count().filter("count > 1").count() == 0
    assert d.consent_as_of(spark, NS, 1, "email", datetime(2026, 12, 1)) == "opted_in"
    assert d.consent_as_of(spark, NS, 1, "email", datetime(2026, 12, 3)) == "opted_out"


def test_time_travel_and_restore(spark, built):
    r = d.time_travel_demo(spark, NS)
    assert r["rows_after_delete"] < r["rows_at_old_version"] == r["rows_after_restore"]


def test_schema_enforcement_then_evolution(spark, built):
    r = d.schema_demo(spark, NS)
    assert r["rejected_without_mergeSchema"] and "discount_code" in r["columns"]


def test_liquid_clustering_and_vacuum_guard(spark, built):
    assert d.clustering_demo(spark, NS)["clustering_columns"] == ["send_id", "event_type"]
    assert d.vacuum_guard(spark, NS.table("silver", "contacts")) == "refused"


# ---------------------------------------------------------------- D3 governance
def test_default_role_matrix_is_least_privilege():
    assert gov.check_least_privilege() == []
    grants = gov.render_grants("esp_lab")
    assert "GRANT USE SCHEMA, SELECT ON SCHEMA esp_lab.esp_gold TO `esp-analysts`;" in grants


def test_bad_role_matrix_is_flagged():
    bad = [gov.Role("marketing", [], {"esp_bronze": ["SELECT", "ALL PRIVILEGES"]}),
           gov.Role("sync-sp", ["USE CATALOG"], {"esp_gold": ["USE SCHEMA", "SELECT", "MODIFY"]})]
    text = " | ".join(gov.check_least_privilege(bad))
    for expected in ("USE CATALOG", "USE SCHEMA", "ALL PRIVILEGES", "bronze", "read-only"):
        assert expected in text


def test_mask_and_row_filter_logic_locally(spark, built):
    spark.sql(gov.masked_view_sql(NS.table("silver", "contacts"), "v_analyst", False, [3]))
    rows = spark.table("v_analyst").collect()
    assert rows and {r.brand_id for r in rows} == {3} and all(r.email.startswith("***@") for r in rows)
    spark.sql(gov.masked_view_sql(NS.table("silver", "contacts"), "v_privacy", True, [3]))
    assert all("***" not in r.email for r in spark.table("v_privacy").collect())
    policy = "\n".join(gov.apply_policies_sql("esp_lab"))
    assert "SET ROW FILTER esp_lab.esp_gold.brand_filter ON (brand_id)" in policy
    assert "is_account_group_member('esp-pii-readers')" in policy


# ---------------------------------------------------------------- D4 pipelines stay in sync with the rules
def test_pipeline_sql_declares_every_rule():
    sql = (LAB / "pipelines" / "esp_pipeline.sql").read_text()
    for table, rules in RULES.items():
        for name, expr in rules.items():
            assert f"CONSTRAINT {name} EXPECT ({expr}) ON VIOLATION DROP ROW" in sql, name
    assert "AUTO CDC INTO silver_consent_history" in sql and "STORED AS SCD TYPE 2" in sql


def test_pipeline_python_rules_match():
    tree = ast.parse((LAB / "pipelines" / "esp_pipeline.py").read_text())
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id.endswith("_RULES"):
            found[node.targets[0].id] = ast.literal_eval(node.value)
    assert found == {"CONTACT_RULES": RULES["contacts"], "ORDER_RULES": RULES["orders"],
                     "EVENT_RULES": RULES["events"]}


# ---------------------------------------------------------------- D5 ML
def test_propensity_features_train_and_register(spark, built, tmp_path):
    import ml_propensity as ml
    feats = ml.build_features(spark, NS)
    pdf = feats.toPandas()
    assert set(ml.FEATURES) <= set(pdf.columns) and pdf["contact_id"].is_unique
    assert (pdf["recency_days"] > 0).all()                    # only orders before the cutoff
    res = ml.train(pdf, tracking_uri=f"sqlite:///{tmp_path}/mlflow.db", register_as="esp_propensity_test")
    assert res["best"] in ("logreg", "hgb") and max(res["logreg_auc"], res["hgb_auc"]) > 0.55
    aud = ml.score_audience(spark, NS, res["model_uri"]).toPandas()
    assert len(aud) > 0 and aud["propensity"].between(0, 1).all()


# ---------------------------------------------------------------- D6 REST
@pytest.fixture(scope="module")
def mock_api():
    import uvicorn

    from mock_databricks import TOKEN, app
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    while not server.started:
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}", TOKEN
    server.should_exit = True


def test_sql_client_parameterised_query(mock_api):
    from dbx_rest import SqlClient
    sql = SqlClient(*mock_api, warehouse_id="wh", poll_interval=0.01)
    rows = sql.query("SELECT COUNT(*) AS n FROM contacts WHERE brand_id = :brand AND email LIKE :pat",
                     {"brand": 3, "pat": "%' OR '1'='1"})                 # injection attempt is just a value
    assert rows == [{"n": 0}]
    rows = sql.query("SELECT COUNT(*) AS n FROM contacts WHERE brand_id = :brand", {"brand": 3})
    assert isinstance(rows[0]["n"], int) and rows[0]["n"] > 0


def test_sql_client_polls_and_follows_chunks(mock_api):
    from dbx_rest import SqlClient
    rows = SqlClient(*mock_api, warehouse_id="wh", poll_interval=0.01).query("SELECT * FROM events", wait_timeout="0s")
    assert len(rows) == 4295 and rows[0]["event_id"] == 1


def test_sql_client_retries_429_and_surfaces_errors(mock_api):
    import requests

    from dbx_rest import DatabricksError, SqlClient
    requests.post(f"{mock_api[0]}/mock/rate-limit", params={"n": 2})
    sql = SqlClient(*mock_api, warehouse_id="wh", poll_interval=0.01)
    assert sql.query("SELECT 1 AS one") == [{"one": 1}]
    with pytest.raises(DatabricksError) as e:
        sql.query("SELECT * FROM no_such_table")
    assert e.value.error_code == "BAD_REQUEST"
    with pytest.raises(DatabricksError) as e:
        SqlClient(mock_api[0], "wrong", warehouse_id="wh").query("SELECT 1")
    assert e.value.status == 401


def test_jobs_client_waits_for_terminal_state(mock_api):
    from dbx_rest import DatabricksError, JobsClient
    jobs = JobsClient(*mock_api, poll_interval=0.01)
    ok = jobs.run_and_wait(123, {"as_of": "2026-12-01"})
    assert ok["result_state"] == "SUCCESS" and ok["lifecycle"][-1] == "TERMINATED"
    with pytest.raises(DatabricksError, match="FAILED"):
        jobs.run_and_wait(666)


# ---------------------------------------------------------------- bundle + notebooks
def test_bundle_references_real_files():
    bundle = yaml.safe_load((LAB / "databricks.yml").read_text())
    res = yaml.safe_load((LAB / "resources" / "esp_lab.yml").read_text())["resources"]
    assert "include" in bundle and {"dev", "prod"} <= set(bundle["targets"])
    for task in res["jobs"]["esp_lab_job"]["tasks"]:
        if "notebook_task" in task:
            assert (LAB / "resources" / (task["notebook_task"]["notebook_path"] + ".py")).resolve().exists()
    for lib in res["pipelines"]["esp_pipeline"]["libraries"]:
        assert (LAB / "resources" / lib["file"]["path"]).resolve().exists()


def test_notebooks_are_databricks_source_format():
    nbs = sorted((LAB / "notebooks").glob("*.py"))
    assert len(nbs) >= 5
    for nb in nbs:
        text = nb.read_text()
        assert text.startswith("# Databricks notebook source") and "# COMMAND ----------" in text, nb.name

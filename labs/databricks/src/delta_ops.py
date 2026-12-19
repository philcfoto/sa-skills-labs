"""
D2: Delta Lake operations an SA gets asked about: MERGE upserts, SCD type 2, time travel and
RESTORE, schema enforcement vs evolution, change data feed, liquid clustering, OPTIMIZE and VACUUM.

Needs the silver tables from D1. Run locally:  python labs/databricks/src/delta_ops.py
Every statement here is plain Databricks SQL / Delta, so it runs unchanged on Databricks.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.utils import AnalysisException

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality import split_valid  # noqa: E402
from spark_session import Namespace, get_spark  # noqa: E402


def last_operation(spark: SparkSession, table: str) -> dict:
    """Newest row of DESCRIBE HISTORY: version, operation and its metrics (rows inserted/updated...)."""
    row = spark.sql(f"DESCRIBE HISTORY {table} LIMIT 1").collect()[0]
    return {"version": row["version"], "operation": row["operation"],
            "metrics": {k: int(v) for k, v in (row["operationMetrics"] or {}).items() if v.isdigit()}}


# ------------------------------------------------------------------ MERGE (SCD type 1)
def contact_changes(spark: SparkSession) -> DataFrame:
    """A day's CRM feed: one name fix, one email change, one new contact, one broken row, one no-op."""
    rows = [
        (1, 1, "sofia.1@example.com", "Sofia-Marie", "GB", "2025-08-20 19:26:19", "in_store"),   # name changed
        (2, 1, "grace.new@example.org", "Grace", "GB", "2026-04-02 10:49:28", "import"),        # email changed
        (90001, 3, "new.person@example.co.uk", "Nia", "GB", "2026-12-01 09:00:00", "web_signup"),  # new
        (90002, 3, "not-an-email", "Bad", "GB", "2026-12-01 09:05:00", "import"),               # quarantined
    ]
    df = spark.createDataFrame(rows, "contact_id long, brand_id int, email string, first_name string, "
                                     "country string, created_at string, source string")
    return df.withColumn("created_at", F.to_timestamp("created_at"))


def merge_contacts(spark: SparkSession, ns: Namespace, changes: DataFrame) -> dict:
    """Upsert valid changes; only touch rows whose values actually changed (saves rewrites and CDF noise)."""
    target = ns.table("silver", "contacts")
    good, bad = split_valid(changes, "contacts")
    if bad.count():
        bad.write.format("delta").mode("append").option("mergeSchema", "true") \
           .saveAsTable(ns.table("silver", "contacts_quarantine"))
    good.createOrReplaceTempView("contact_changes")
    spark.sql(f"""
        MERGE INTO {target} AS t
        USING contact_changes AS s
        ON t.contact_id = s.contact_id
        WHEN MATCHED AND (t.email <=> s.email AND t.first_name <=> s.first_name AND t.country <=> s.country) = false
          THEN UPDATE SET t.email = s.email, t.first_name = s.first_name, t.country = s.country
        WHEN NOT MATCHED THEN INSERT *
    """)
    return last_operation(spark, target) | {"quarantined": bad.count()}


# ------------------------------------------------------------------ SCD type 2
def init_consent_history(spark: SparkSession, ns: Namespace) -> str:
    table = ns.table("silver", "consent_history")
    spark.sql(f"DROP TABLE IF EXISTS {table}")
    (spark.table(ns.table("silver", "consents_current"))
     .select("contact_id", "channel", "status", F.col("updated_at").alias("valid_from"),
             F.lit(None).cast("timestamp").alias("valid_to"), F.lit(True).alias("is_current"))
     .write.format("delta").saveAsTable(table))
    return table


def consent_changes(spark: SparkSession) -> DataFrame:
    rows = [(1, "email", "opted_out", "2026-12-02 08:00:00"),   # opt-out: must close the old row
            (1, "sms", "opted_in", "2026-12-02 08:00:00"),      # unchanged: no new version
            (3, "push", "opted_in", "2026-12-02 09:30:00")]
    return spark.createDataFrame(rows, "contact_id long, channel string, status string, updated_at string") \
                .withColumn("updated_at", F.to_timestamp("updated_at"))


def apply_consent_scd2(spark: SparkSession, ns: Namespace, changes: DataFrame) -> dict:
    """
    Classic one-statement SCD2 MERGE: each changed key appears twice in the source, once to
    close the current row (matched on the key) and once with a NULL merge key so it's inserted
    as the new current row. Brand-new keys simply don't match and are inserted; unchanged keys
    match but fail the status check, so nothing happens. On Databricks pipelines, `AUTO CDC ... STORED AS SCD TYPE 2` does this for you.
    """
    table = ns.table("silver", "consent_history")
    changes.createOrReplaceTempView("consent_changes")
    spark.sql(f"""
        MERGE INTO {table} AS t
        USING (
          SELECT c.contact_id AS merge_contact_id, c.channel AS merge_channel, c.* FROM consent_changes c
          UNION ALL
          SELECT NULL, NULL, c.* FROM consent_changes c
          JOIN {table} h ON h.contact_id = c.contact_id AND h.channel = c.channel
           AND h.is_current AND h.status <> c.status
        ) AS s
        ON t.contact_id = s.merge_contact_id AND t.channel = s.merge_channel AND t.is_current
        WHEN MATCHED AND t.status <> s.status THEN
          UPDATE SET t.is_current = false, t.valid_to = s.updated_at
        WHEN NOT MATCHED THEN
          INSERT (contact_id, channel, status, valid_from, valid_to, is_current)
          VALUES (s.contact_id, s.channel, s.status, s.updated_at, NULL, true)
    """)
    return last_operation(spark, table)


def consent_as_of(spark: SparkSession, ns: Namespace, contact_id: int, channel: str, at: datetime) -> str | None:
    """What was this person's consent at a point in time? The question an auditor or DPO asks."""
    row = spark.sql(f"""SELECT status FROM {ns.table('silver', 'consent_history')}
        WHERE contact_id = {int(contact_id)} AND channel = '{channel}'
          AND valid_from <= TIMESTAMP'{at:%Y-%m-%d %H:%M:%S}'
          AND (valid_to IS NULL OR valid_to > TIMESTAMP'{at:%Y-%m-%d %H:%M:%S}')""").collect()
    return row[0]["status"] if row else None


# ------------------------------------------------------------------ time travel, RESTORE, CDF
def time_travel_demo(spark: SparkSession, ns: Namespace) -> dict:
    """A bad job deletes a brand's contacts; read the old version, then RESTORE."""
    t = ns.table("silver", "contacts")
    before = last_operation(spark, t)["version"]
    spark.sql(f"DELETE FROM {t} WHERE brand_id = 4")                   # the "accident"
    after_delete = spark.table(t).count()
    old = spark.sql(f"SELECT COUNT(*) AS n FROM {t} VERSION AS OF {before}").collect()[0]["n"]
    spark.sql(f"RESTORE TABLE {t} TO VERSION AS OF {before}")
    return {"version_before": before, "rows_after_delete": after_delete, "rows_at_old_version": old,
            "rows_after_restore": spark.table(t).count()}


def change_feed(spark: SparkSession, table: str, starting_version: int) -> DataFrame:
    """Row-level changes since a version (insert / update_preimage / update_postimage / delete)."""
    return (spark.read.format("delta").option("readChangeFeed", "true")
            .option("startingVersion", starting_version).table(table))


# ------------------------------------------------------------------ schema enforcement vs evolution
def schema_demo(spark: SparkSession, ns: Namespace) -> dict:
    t = ns.table("silver", "orders")
    extra = (spark.table(t).limit(1).withColumn("order_id", F.lit(99999999).cast("bigint"))
             .withColumn("discount_code", F.lit("XMAS10")))
    try:
        extra.write.format("delta").mode("append").saveAsTable(t)
        enforced = False
    except AnalysisException:
        enforced = True                               # Delta rejects the unknown column by default
    extra.write.format("delta").mode("append").option("mergeSchema", "true").saveAsTable(t)
    return {"rejected_without_mergeSchema": enforced, "columns": spark.table(t).columns}


# ------------------------------------------------------------------ layout and maintenance
def clustering_demo(spark: SparkSession, ns: Namespace) -> dict:
    """Liquid clustering instead of partitions + Z-order. On Databricks, `CLUSTER BY AUTO` lets
    predictive optimization choose keys from the query history."""
    t = ns.table("gold", "events_clustered")
    spark.sql(f"DROP TABLE IF EXISTS {t}")
    spark.sql(f"""CREATE TABLE {t} USING DELTA CLUSTER BY (send_id, event_type)
                  AS SELECT * FROM {ns.table('silver', 'events')}""")
    spark.sql(f"OPTIMIZE {t}")
    detail = spark.sql(f"DESCRIBE DETAIL {t}").collect()[0]
    return {"clustering_columns": list(detail["clusteringColumns"]), "num_files": detail["numFiles"]}


def vacuum_guard(spark: SparkSession, table: str) -> str:
    """VACUUM below the 7-day default retention is refused: it would break time travel and running readers."""
    try:
        spark.sql(f"VACUUM {table} RETAIN 0 HOURS")
        return "allowed"
    except Exception as e:                            # noqa: BLE001 - Delta raises IllegalArgumentException
        return "refused" if "retention" in str(e).lower() else f"error: {e}"


if __name__ == "__main__":
    from medallion import run_all
    spark, ns = get_spark(), Namespace()
    run_all(spark, ns)
    v0 = last_operation(spark, ns.table("silver", "contacts"))["version"]
    print("MERGE contacts:", merge_contacts(spark, ns, contact_changes(spark)))
    print("change feed since MERGE:")
    change_feed(spark, ns.table("silver", "contacts"), v0 + 1).filter("_change_type != 'update_preimage'") \
        .select("contact_id", "email", "first_name", "_change_type", "_commit_version").show(truncate=False)
    init_consent_history(spark, ns)
    print("SCD2 consent:", apply_consent_scd2(spark, ns, consent_changes(spark)))
    spark.table(ns.table("silver", "consent_history")).filter("contact_id = 1 AND channel = 'email'").show()
    print("consent on 1 Dec:", consent_as_of(spark, ns, 1, "email", datetime(2026, 12, 1)),
          "| on 3 Dec:", consent_as_of(spark, ns, 1, "email", datetime(2026, 12, 3)))
    print("time travel:", time_travel_demo(spark, ns))
    print("schema:", schema_demo(spark, ns))
    print("liquid clustering:", clustering_demo(spark, ns))
    print("VACUUM RETAIN 0 HOURS:", vacuum_guard(spark, ns.table("silver", "contacts")))

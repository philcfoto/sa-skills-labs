"""
D1: Medallion architecture (bronze → silver → gold) on Delta Lake, using the repo's ESP dataset.

Bronze  raw CSV rows as strings + lineage columns (`_ingested_at`, `_source_file`). Never edited.
Silver  typed, cleaned, de-duplicated, consent resolved; bad rows quarantined, not dropped silently.
Gold    business tables: campaign performance, RFM segments, and a consent-safe activation audience.

Run locally:   python labs/databricks/src/medallion.py
On Databricks: notebooks/01_medallion.py (reads the same CSVs from a Unity Catalog volume).
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality import split_valid  # noqa: E402
from spark_session import Namespace, get_spark  # noqa: E402

DATA = Path(__file__).resolve().parents[2] / "sql" / "data"
TABLES = ["providers", "brands", "contacts", "consents", "campaigns", "sends", "events", "orders"]
AS_OF = date(2026, 12, 1)            # fixed "today" so answers never change


def _save(df: DataFrame, name: str, **opts) -> None:
    w = df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    for k, v in opts.items():
        w = w.option(k, v)
    w.saveAsTable(name)


def create_schemas(spark: SparkSession, ns: Namespace) -> None:
    for layer in ("bronze", "silver", "gold"):
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {ns.schema(layer)}")


# ------------------------------------------------------------------ bronze
def load_bronze(spark: SparkSession, ns: Namespace, src: str | Path = DATA) -> dict[str, int]:
    """Land every CSV as-is. All columns stay strings: bronze records what arrived, not what we hoped for."""
    counts = {}
    for t in TABLES:
        df = (spark.read.option("header", True).option("inferSchema", False).csv(f"{src}/{t}.csv")
              .withColumn("_ingested_at", F.current_timestamp())
              .withColumn("_source_file", F.col("_metadata.file_path")))
        _save(df, ns.table("bronze", t))
        counts[t] = df.count()
    return counts


# ------------------------------------------------------------------ silver
def build_silver(spark: SparkSession, ns: Namespace) -> dict[str, int]:
    b = lambda t: spark.table(ns.table("bronze", t))          # noqa: E731
    ts = lambda c: F.to_timestamp(c, "yyyy-MM-dd HH:mm:ss")   # noqa: E731

    # contacts: normalise email, type columns, quarantine bad rows, de-dupe per brand + email
    contacts = (b("contacts").select(
        F.col("contact_id").cast("bigint").alias("contact_id"),
        F.col("brand_id").cast("int").alias("brand_id"),
        F.lower(F.trim("email")).alias("email"),
        F.initcap(F.nullif(F.trim("first_name"), F.lit(""))).alias("first_name"),
        F.upper("country").alias("country"),
        ts("created_at").alias("created_at"),
        "source"))
    good, bad = split_valid(contacts, "contacts")
    # keep the earliest record per (brand, email) as the survivor; remember which ids merged into it
    w = Window.partitionBy("brand_id", "email").orderBy("created_at", "contact_id")
    ranked = good.withColumn("_rn", F.row_number().over(w)) \
                 .withColumn("survivor_id", F.first("contact_id").over(w))
    contacts_clean = ranked.filter("_rn = 1").drop("_rn", "survivor_id")
    id_map = ranked.select("contact_id", F.col("survivor_id"))           # every id → its survivor

    # consents: current status per contact and channel (latest update wins)
    cw = Window.partitionBy("contact_id", "channel").orderBy(F.col("updated_at").desc())
    consents = (b("consents").select(F.col("contact_id").cast("bigint").alias("contact_id"), "channel", "status",
                                     ts("updated_at").alias("updated_at"))
                .withColumn("_rn", F.row_number().over(cw)).filter("_rn = 1").drop("_rn"))

    campaigns = b("campaigns").select(
        F.col("campaign_id").cast("int").alias("campaign_id"), F.col("brand_id").cast("int").alias("brand_id"),
        "name", "channel", "campaign_type", ts("sent_at").alias("sent_at"))
    sends = b("sends").select(
        F.col("send_id").cast("bigint").alias("send_id"), F.col("campaign_id").cast("int").alias("campaign_id"),
        F.col("contact_id").cast("bigint").alias("contact_id"), ts("sent_at").alias("sent_at"))
    events_raw = b("events").select(
        F.col("event_id").cast("bigint").alias("event_id"), F.col("send_id").cast("bigint").alias("send_id"),
        F.lower("event_type").alias("event_type"), ts("event_at").alias("event_at"))
    events, events_bad = split_valid(events_raw.dropDuplicates(["event_id"]), "events")
    orders_raw = b("orders").select(
        F.col("order_id").cast("bigint").alias("order_id"), F.col("contact_id").cast("bigint").alias("contact_id"),
        ts("order_at").alias("order_at"), F.col("revenue_gbp").cast("decimal(12,2)").alias("revenue_gbp"),
        F.col("attributed_campaign_id").cast("int").alias("attributed_campaign_id"))
    orders, orders_bad = split_valid(orders_raw, "orders")
    # re-point orders from merged duplicate contacts to the surviving contact
    orders = (orders.join(id_map, "contact_id", "left")
              .withColumn("contact_id", F.coalesce("survivor_id", "contact_id")).drop("survivor_id"))

    out = {
        "contacts": contacts_clean, "contacts_quarantine": bad, "contact_id_map": id_map,
        "consents_current": consents, "campaigns": campaigns, "sends": sends,
        "events": events, "events_quarantine": events_bad, "orders": orders, "orders_quarantine": orders_bad,
        "brands": b("brands").select(F.col("brand_id").cast("int").alias("brand_id"), "name", "sector",
                                     F.col("provider_id").cast("int").alias("provider_id")),
        "providers": b("providers").select(F.col("provider_id").cast("int").alias("provider_id"),
                                           "name", "hq_country", "segment"),
    }
    counts = {}
    for name, df in out.items():
        _save(df, ns.table("silver", name))
        counts[name] = spark.table(ns.table("silver", name)).count()
    return counts


# ------------------------------------------------------------------ gold
def build_gold(spark: SparkSession, ns: Namespace, as_of: date = AS_OF) -> dict[str, int]:
    s = lambda t: spark.table(ns.table("silver", t))          # noqa: E731

    ev = s("events").groupBy("send_id").agg(
        F.max(F.expr("event_type = 'delivered'")).alias("delivered"),
        F.max(F.expr("event_type = 'open'")).alias("opened"),
        F.max(F.expr("event_type = 'click'")).alias("clicked"),
        F.max(F.expr("event_type = 'bounce'")).alias("bounced"),
        F.max(F.expr("event_type = 'unsubscribe'")).alias("unsubscribed"))
    per_send = s("sends").join(ev, "send_id", "left").na.fill(False)
    orders = s("orders").filter("attributed_campaign_id IS NOT NULL").groupBy(
        F.col("attributed_campaign_id").alias("campaign_id")).agg(
        F.count("*").alias("orders"), F.sum("revenue_gbp").alias("revenue_gbp"))
    perf = (per_send.groupBy("campaign_id").agg(
                F.count("*").alias("sends"),
                F.sum(F.col("delivered").cast("int")).alias("delivered"),
                F.sum(F.col("opened").cast("int")).alias("unique_opens"),
                F.sum(F.col("clicked").cast("int")).alias("unique_clicks"),
                F.sum(F.col("bounced").cast("int")).alias("bounces"),
                F.sum(F.col("unsubscribed").cast("int")).alias("unsubscribes"))
            .join(s("campaigns"), "campaign_id").join(s("brands").select("brand_id", F.col("name").alias("brand")),
                                                      "brand_id")
            .join(orders, "campaign_id", "left").na.fill({"orders": 0})
            .withColumn("revenue_gbp", F.coalesce("revenue_gbp", F.lit(0).cast("decimal(12,2)")))
            .withColumn("open_rate", F.round(F.col("unique_opens") / F.nullif("delivered", F.lit(0)), 4))
            .withColumn("click_rate", F.round(F.col("unique_clicks") / F.nullif("delivered", F.lit(0)), 4))
            .withColumn("revenue_per_send", F.round(F.col("revenue_gbp") / F.col("sends"), 2))
            .select("campaign_id", "brand", "name", "channel", "campaign_type", "sent_at", "sends", "delivered",
                    "unique_opens", "unique_clicks", "bounces", "unsubscribes", "open_rate", "click_rate",
                    "orders", "revenue_gbp", "revenue_per_send"))

    # RFM: NTILE(5) on each dimension, 5 = best
    o = s("orders").filter(F.col("order_at") < F.lit(str(as_of)))
    base = o.groupBy("contact_id").agg(
        F.datediff(F.lit(str(as_of)), F.max("order_at")).alias("recency_days"),
        F.count("*").alias("frequency"), F.sum("revenue_gbp").alias("monetary_gbp"))
    rfm = (base
           .withColumn("r", F.ntile(5).over(Window.orderBy(F.col("recency_days").desc())))
           .withColumn("f", F.ntile(5).over(Window.orderBy("frequency")))
           .withColumn("m", F.ntile(5).over(Window.orderBy("monetary_gbp")))
           .withColumn("segment", F.expr("""CASE
                 WHEN r >= 4 AND f >= 4 THEN 'Champions'
                 WHEN r >= 3 AND f >= 3 THEN 'Loyal'
                 WHEN r >= 4 AND f <= 2 THEN 'New / promising'
                 WHEN r <= 2 AND f >= 3 THEN 'At risk'
                 ELSE 'Hibernating' END"""))
           .join(s("contacts").select("contact_id", "brand_id"), "contact_id"))

    # Activation audience: Champions + Loyal who are opted in to email today. Only hashed email leaves.
    opted = s("consents_current").filter("channel = 'email' AND status = 'opted_in'").select("contact_id")
    audience = (rfm.filter(F.col("segment").isin("Champions", "Loyal")).join(opted, "contact_id")
                .join(s("contacts").select("contact_id", "email"), "contact_id")
                .select("brand_id", "contact_id", "segment", F.sha2("email", 256).alias("email_sha256")))

    consent = (s("consents_current").join(s("contacts").select("contact_id", "brand_id"), "contact_id")
               .groupBy("brand_id", "channel").agg(
                   F.count("*").alias("contacts"),
                   F.round(F.avg(F.expr("CAST(status = 'opted_in' AS INT)")), 4).alias("opt_in_rate")))

    out = {"campaign_performance": perf, "contact_rfm": rfm, "activation_audience": audience,
           "consent_summary": consent}
    counts = {}
    for name, df in out.items():
        _save(df, ns.table("gold", name))
        counts[name] = spark.table(ns.table("gold", name)).count()
    return counts


def run_all(spark: SparkSession, ns: Namespace = Namespace(), src: str | Path = DATA) -> dict[str, dict[str, int]]:
    create_schemas(spark, ns)
    return {"bronze": load_bronze(spark, ns, src), "silver": build_silver(spark, ns), "gold": build_gold(spark, ns)}


if __name__ == "__main__":
    spark = get_spark()
    ns = Namespace()
    for layer, counts in run_all(spark, ns).items():
        print(f"{layer:<7}", counts)
    print("\nTop 5 campaigns by revenue per send:")
    spark.table(ns.table("gold", "campaign_performance")).orderBy(F.desc("revenue_per_send")) \
        .select("brand", "name", "channel", "sends", "open_rate", "click_rate", "revenue_per_send").show(5, False)
    print("Segments:")
    spark.table(ns.table("gold", "contact_rfm")).groupBy("segment").count().orderBy(F.desc("count")).show()
    print("quarantined contacts by rule:")
    spark.table(ns.table("silver", "contacts_quarantine")).select(F.explode("_failed_rules").alias("rule")) \
        .groupBy("rule").count().show()

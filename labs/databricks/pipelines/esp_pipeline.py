# D4 (Python flavour): the same pipeline with the `pyspark.pipelines` API.
# Runs inside a Lakeflow Spark Declarative Pipeline on Databricks. `spark` and `dp` are provided
# by the pipeline runtime; this file is not meant to be run with plain `python`.
# Expectations are imported from src/quality.py RULES, written out here for readability;
# tests/test_databricks_lab.py checks they match.
from pyspark import pipelines as dp
from pyspark.sql import functions as F

LANDING = spark.conf.get("landing")  # noqa: F821  e.g. /Volumes/esp_lab/esp_raw/landing

CONTACT_RULES = {
    "valid_contact_id": "contact_id IS NOT NULL",
    "valid_email": "email RLIKE '^[^@\\\\s]+@[^@\\\\s]+\\\\.[^@\\\\s]+$'",
    "known_brand": "brand_id BETWEEN 1 AND 8",
}
ORDER_RULES = {
    "valid_order_id": "order_id IS NOT NULL",
    "non_negative_revenue": "revenue_gbp >= 0",
    "order_has_contact": "contact_id IS NOT NULL",
}
EVENT_RULES = {
    "known_event_type": "event_type IN ('delivered','open','click','bounce','complaint','unsubscribe')",
    "event_has_send": "send_id IS NOT NULL",
}


def autoloader(name: str):
    return (spark.readStream.format("cloudFiles")  # noqa: F821
            .option("cloudFiles.format", "csv").option("header", "true")
            .option("cloudFiles.schemaEvolutionMode", "rescue")      # unexpected columns land in _rescued_data
            .load(f"{LANDING}/").filter(F.col("_metadata.file_name").startswith(name))
            .withColumn("_source_file", F.col("_metadata.file_path")))


@dp.table(comment="Raw contacts via Auto Loader")
def bronze_contacts():
    return autoloader("contacts")


@dp.table()
def bronze_orders():
    return autoloader("orders")


@dp.table()
def bronze_events():
    return autoloader("events")


@dp.table()
def bronze_consents():
    return autoloader("consents")


@dp.table(comment="Typed contacts; invalid rows dropped")
@dp.expect_all_or_drop(CONTACT_RULES)
def silver_contacts():
    return spark.readStream.table("bronze_contacts").select(  # noqa: F821
        F.col("contact_id").cast("bigint").alias("contact_id"), F.col("brand_id").cast("int").alias("brand_id"),
        F.lower(F.trim("email")).alias("email"), F.initcap("first_name").alias("first_name"),
        F.upper("country").alias("country"), F.to_timestamp("created_at").alias("created_at"), "source")


@dp.table()
@dp.expect_all_or_drop(ORDER_RULES)
def silver_orders():
    return spark.readStream.table("bronze_orders").select(  # noqa: F821
        F.col("order_id").cast("bigint").alias("order_id"), F.col("contact_id").cast("bigint").alias("contact_id"),
        F.to_timestamp("order_at").alias("order_at"), F.col("revenue_gbp").cast("decimal(12,2)").alias("revenue_gbp"),
        F.col("attributed_campaign_id").cast("int").alias("attributed_campaign_id"))


@dp.table()
@dp.expect_all_or_drop(EVENT_RULES)
def silver_events():
    return spark.readStream.table("bronze_events").select(  # noqa: F821
        F.col("event_id").cast("bigint").alias("event_id"), F.col("send_id").cast("bigint").alias("send_id"),
        F.lower("event_type").alias("event_type"), F.to_timestamp("event_at").alias("event_at"))


@dp.temporary_view()
def consent_updates():
    return spark.readStream.table("bronze_consents").select(  # noqa: F821
        F.col("contact_id").cast("bigint").alias("contact_id"), "channel", "status",
        F.to_timestamp("updated_at").alias("updated_at"))


dp.create_streaming_table("silver_consent_history")
dp.create_auto_cdc_flow(
    target="silver_consent_history",
    source="consent_updates",
    keys=["contact_id", "channel"],
    sequence_by=F.col("updated_at"),
    stored_as_scd_type=2,
)


@dp.materialized_view()
def gold_monthly_revenue():
    return (spark.read.table("silver_orders")  # noqa: F821
            .groupBy(F.date_trunc("MONTH", "order_at").alias("month"))
            .agg(F.count("*").alias("orders"), F.sum("revenue_gbp").alias("revenue_gbp")))

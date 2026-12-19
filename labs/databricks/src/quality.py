"""
Data quality rules, written once as Spark SQL boolean expressions.

The same rules are used three ways, so they can't drift apart:
* `medallion.py` applies them locally and sends failing rows to a quarantine table;
* `pipelines/esp_pipeline.sql` declares them as Spark Declarative Pipelines expectations
  (`CONSTRAINT name EXPECT (expr) ON VIOLATION DROP ROW`);
* `pipelines/esp_pipeline.py` declares them with `@dp.expect_all_or_drop(...)`.
A test checks that every rule here appears in both pipeline files.
"""
from __future__ import annotations

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

EMAIL_RE = r"^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$"

RULES: dict[str, dict[str, str]] = {
    "contacts": {
        "valid_contact_id": "contact_id IS NOT NULL",
        "valid_email": f"email RLIKE '{EMAIL_RE}'",
        "known_brand": "brand_id BETWEEN 1 AND 8",
    },
    "orders": {
        "valid_order_id": "order_id IS NOT NULL",
        "non_negative_revenue": "revenue_gbp >= 0",
        "order_has_contact": "contact_id IS NOT NULL",
    },
    "events": {
        "known_event_type": "event_type IN ('delivered','open','click','bounce','complaint','unsubscribe')",
        "event_has_send": "send_id IS NOT NULL",
    },
}


def failed_rules(table: str) -> Column:
    """Array of the names of the rules this row breaks (empty array = clean)."""
    checks = [F.when(~F.coalesce(F.expr(expr), F.lit(False)), F.lit(name))
              for name, expr in RULES[table].items()]
    return F.filter(F.array(*checks), lambda x: x.isNotNull())


def split_valid(df: DataFrame, table: str) -> tuple[DataFrame, DataFrame]:
    """(clean rows, quarantined rows with a `_failed_rules` array). NULL results count as failures."""
    tagged = df.withColumn("_failed_rules", failed_rules(table))
    good = tagged.filter(F.size("_failed_rules") == 0).drop("_failed_rules")
    bad = tagged.filter(F.size("_failed_rules") > 0)
    return good, bad

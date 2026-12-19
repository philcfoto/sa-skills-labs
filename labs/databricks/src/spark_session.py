"""
One way to get a SparkSession that works in both places:

* **On Databricks** (notebook, job, pipeline) a session already exists, Delta is built in and
  tables live in Unity Catalog (`catalog.schema.table`).
* **Locally / in CI** we build open-source Spark + Delta Lake with the Delta extension and a
  throwaway warehouse directory, and use two-level names (`schema.table`).

Everything else in the lab takes a `Namespace`, so the same code writes `main.esp_silver.contacts`
on Databricks and `esp_silver.contacts` locally.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass

from pyspark.sql import SparkSession


def on_databricks() -> bool:
    return "DATABRICKS_RUNTIME_VERSION" in os.environ


@dataclass(frozen=True)
class Namespace:
    """Where the medallion tables go. `catalog=None` means local two-level names."""
    catalog: str | None = None
    prefix: str = "esp"

    def schema(self, layer: str) -> str:
        s = f"{self.prefix}_{layer}"
        return f"{self.catalog}.{s}" if self.catalog else s

    def table(self, layer: str, name: str) -> str:
        return f"{self.schema(layer)}.{name}"


def get_spark(app: str = "databricks-skills-lab", warehouse: str | None = None) -> SparkSession:
    active = SparkSession.getActiveSession()
    if active is not None:
        return active
    if on_databricks():                                   # pragma: no cover - only on a cluster
        return SparkSession.builder.getOrCreate()

    from delta import configure_spark_with_delta_pip

    warehouse = warehouse or tempfile.mkdtemp(prefix="dbx-lab-warehouse-")
    builder = (
        SparkSession.builder.master("local[2]")
        .appName(app)
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.warehouse.dir", warehouse)
        .config("spark.sql.shuffle.partitions", "4")       # tiny data: don't spawn 200 tasks
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.enabled", "false")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.databricks.delta.retentionDurationCheck.enabled", "true")
        # Delta's change data feed on by default for new tables, as many Databricks teams set it
        .config("spark.databricks.delta.properties.defaults.enableChangeDataFeed", "true")
    )
    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark

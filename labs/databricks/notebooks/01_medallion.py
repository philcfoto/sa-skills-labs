# Databricks notebook source
# MAGIC %md
# MAGIC # 01 Medallion: bronze → silver → gold on Delta
# MAGIC Same code as the local run (`src/medallion.py`); here tables go to Unity Catalog as `catalog.esp_<layer>.<table>`.

# COMMAND ----------

dbutils.widgets.text("catalog", "esp_lab", "Catalog")
catalog = dbutils.widgets.get("catalog")

import os
import sys

sys.path.insert(0, os.path.abspath("../src"))
from medallion import run_all  # noqa: E402
from spark_session import Namespace  # noqa: E402

ns = Namespace(catalog=catalog)
counts = run_all(spark, ns, src=f"/Volumes/{catalog}/esp_raw/landing")
counts

# COMMAND ----------

display(spark.table(ns.table("gold", "campaign_performance")).orderBy("revenue_per_send", ascending=False))

# COMMAND ----------

# MAGIC %md Open **Catalog Explorer → esp_gold.campaign_performance → Lineage** to see the bronze → silver → gold graph Unity Catalog captured automatically.

# COMMAND ----------

display(spark.sql(f"SELECT segment, COUNT(*) AS contacts FROM {ns.table('gold', 'contact_rfm')} GROUP BY ALL ORDER BY 2 DESC"))

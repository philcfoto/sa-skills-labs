# Databricks notebook source
# MAGIC %md
# MAGIC # 00 Setup: catalog, schemas, landing volume, sample files
# MAGIC Works on **Databricks Free Edition** (serverless). Clone the repo as a **Git folder**
# MAGIC (Workspace → Create → Git folder → `https://github.com/philcfoto/sa-skills-labs`), open this notebook, Run all.
# MAGIC
# MAGIC If you can't create a catalog (some workspaces don't allow it), set `catalog` to your workspace's default catalog.

# COMMAND ----------

dbutils.widgets.text("catalog", "esp_lab", "Catalog")
catalog = dbutils.widgets.get("catalog")

# COMMAND ----------

try:
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {catalog}")
except Exception as e:  # noqa: BLE001
    print(f"Couldn't create catalog {catalog} ({e.__class__.__name__}); make sure it exists or pick another")
for schema in ("esp_raw", "esp_bronze", "esp_silver", "esp_gold", "esp_ml", "esp_pipeline"):
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalog}.esp_raw.landing")
landing = f"/Volumes/{catalog}/esp_raw/landing"
print("landing volume:", landing)

# COMMAND ----------

# Copy the repo's ESP CSVs (labs/sql/data) into the volume. Workspace files and volumes are both
# visible as local paths on serverless compute.
import os
import shutil

data_dir = os.path.abspath("../../sql/data")
for f in sorted(os.listdir(data_dir)):
    if f.endswith(".csv"):
        shutil.copy(os.path.join(data_dir, f), f"{landing}/{f}")
display(dbutils.fs.ls(landing))

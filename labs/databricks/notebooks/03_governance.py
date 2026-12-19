# Databricks notebook source
# MAGIC %md
# MAGIC # 03 Unity Catalog: grants, row filters, column masks, tags, lineage, system tables
# MAGIC Groups such as `esp-analysts` must exist (Settings → Identity and access). On Free Edition you can
# MAGIC create workspace groups; failures are printed, not fatal, so you can read the SQL either way.

# COMMAND ----------

dbutils.widgets.text("catalog", "esp_lab", "Catalog")
catalog = dbutils.widgets.get("catalog")

import os
import sys

sys.path.insert(0, os.path.abspath("../src"))
import governance as gov  # noqa: E402

print("least-privilege review:", gov.check_least_privilege() or "passes")
spark.sql(f"CREATE TABLE IF NOT EXISTS {catalog}.esp_gold.brand_access (brand_id INT, group_name STRING)")
for stmt in gov.render_grants(catalog) + gov.apply_policies_sql(catalog):
    try:
        spark.sql(stmt.rstrip(";"))
        print("ok  ", stmt.splitlines()[0])
    except Exception as e:  # noqa: BLE001
        print("skip", stmt.splitlines()[0], "->", str(e).splitlines()[0][:120])

# COMMAND ----------

# You're not in esp-pii-readers, so the mask applies to you:
display(spark.sql(f"SELECT contact_id, brand_id, email FROM {catalog}.esp_silver.contacts LIMIT 10"))

# COMMAND ----------

display(spark.sql(f"SELECT * FROM {catalog}.information_schema.column_tags"))

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Lineage captured by Unity Catalog (system tables may need enabling by an admin)
# MAGIC SELECT source_table_full_name, target_table_full_name, event_time
# MAGIC FROM system.access.table_lineage
# MAGIC WHERE target_table_catalog = :catalog
# MAGIC ORDER BY event_time DESC LIMIT 20

# Databricks notebook source
# MAGIC %md
# MAGIC # 02 Delta Lake: MERGE, SCD2, change data feed, time travel, schema evolution, liquid clustering

# COMMAND ----------

dbutils.widgets.text("catalog", "esp_lab", "Catalog")
catalog = dbutils.widgets.get("catalog")

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.abspath("../src"))
import delta_ops as d  # noqa: E402
from spark_session import Namespace  # noqa: E402

ns = Namespace(catalog=catalog)
contacts = ns.table("silver", "contacts")
spark.sql(f"ALTER TABLE {contacts} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")

# COMMAND ----------

v = d.last_operation(spark, contacts)["version"]
print(d.merge_contacts(spark, ns, d.contact_changes(spark)))
display(d.change_feed(spark, contacts, v + 1))

# COMMAND ----------

d.init_consent_history(spark, ns)
print(d.apply_consent_scd2(spark, ns, d.consent_changes(spark)))
print("1 Dec:", d.consent_as_of(spark, ns, 1, "email", datetime(2026, 12, 1)),
      "| 3 Dec:", d.consent_as_of(spark, ns, 1, "email", datetime(2026, 12, 3)))

# COMMAND ----------

print(d.time_travel_demo(spark, ns))
display(spark.sql(f"DESCRIBE HISTORY {contacts}"))

# COMMAND ----------

print(d.schema_demo(spark, ns))
print(d.clustering_demo(spark, ns))
print("VACUUM RETAIN 0 HOURS:", d.vacuum_guard(spark, contacts))

# COMMAND ----------

# MAGIC %md On Databricks you'd normally let **predictive optimization** run OPTIMIZE/VACUUM for managed tables, and use `CLUSTER BY AUTO`.

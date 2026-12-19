# Databricks notebook source
# MAGIC %md
# MAGIC # 05 Databricks SQL + REST from code
# MAGIC Runs the SQL exercises, then calls the same Statement Execution API that `src/dbx_rest.py` and
# MAGIC `js/dbsqlClient.js` use, through the Databricks SDK (auth is automatic inside a notebook).

# COMMAND ----------

dbutils.widgets.text("catalog", "esp_lab", "Catalog")
catalog = dbutils.widgets.get("catalog")

# COMMAND ----------

display(spark.sql(f"""
SELECT brand, name, channel, revenue_per_send
FROM {catalog}.esp_gold.campaign_performance
QUALIFY ROW_NUMBER() OVER (PARTITION BY brand ORDER BY revenue_per_send DESC) = 1"""))

# COMMAND ----------

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementParameterListItem

w = WorkspaceClient()
warehouse = next(iter(w.warehouses.list()))          # Free Edition has one 2X-Small serverless warehouse
print("warehouse:", warehouse.name, warehouse.id)
r = w.statement_execution.execute_statement(
    warehouse_id=warehouse.id, catalog=catalog, schema="esp_gold", wait_timeout="30s",
    statement="SELECT segment, COUNT(*) AS contacts FROM contact_rfm WHERE brand_id = :brand GROUP BY ALL",
    parameters=[StatementParameterListItem(name="brand", value="3", type="INT")])
print(r.status.state, [c.name for c in r.manifest.schema.columns], r.result.data_array)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Calling it from outside
# MAGIC 1. Create a **service principal** with an OAuth secret (Settings → Identity and access); grant it `CAN USE` on the warehouse
# MAGIC    and `USE CATALOG` / `USE SCHEMA` / `SELECT` on `esp_gold`. (Personal access tokens work for a quick test.)
# MAGIC 2. Set `DATABRICKS_HOST`, `DATABRICKS_TOKEN`, `DATABRICKS_WAREHOUSE_ID`, then:
# MAGIC    `python -c "from dbx_rest import SqlClient; print(SqlClient.from_env().query('SELECT 1 AS ok'))"` from `labs/databricks/src`.
# MAGIC 3. Same from Node: `new DbsqlClient({host, token, warehouseId}).query('SELECT 1 AS ok')`.

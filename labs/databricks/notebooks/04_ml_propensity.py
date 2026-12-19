# Databricks notebook source
# MAGIC %md
# MAGIC # 04 Propensity model: features → MLflow → Unity Catalog model → audience
# MAGIC MLflow is preinstalled; the model registers to Unity Catalog as `catalog.esp_ml.esp_propensity`.

# COMMAND ----------

dbutils.widgets.text("catalog", "esp_lab", "Catalog")
catalog = dbutils.widgets.get("catalog")

import os
import sys

sys.path.insert(0, os.path.abspath("../src"))
import mlflow  # noqa: E402
import ml_propensity as ml  # noqa: E402
from spark_session import Namespace  # noqa: E402

ns = Namespace(catalog=catalog)
mlflow.set_registry_uri("databricks-uc")
user = spark.sql("SELECT current_user()").first()[0]
os.environ["ESP_EXPERIMENT"] = f"/Users/{user}/esp-propensity"

# COMMAND ----------

features = ml.build_features(spark, ns)
features.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{catalog}.esp_ml.propensity_features")
pdf = features.toPandas()
res = ml.train(pdf, register_as=f"{catalog}.esp_ml.esp_propensity")
res

# COMMAND ----------

audience = ml.score_audience(spark, ns, res["model_uri"])
audience.write.mode("overwrite").saveAsTable(f"{catalog}.esp_gold.propensity_audience")
display(audience.orderBy("propensity", ascending=False))

# COMMAND ----------

# MAGIC %md
# MAGIC Next steps worth trying: set the alias `champion` on the new version in Catalog Explorer, load with
# MAGIC `mlflow.pyfunc.load_model(f"models:/{catalog}.esp_ml.esp_propensity@champion")`, and score at scale with
# MAGIC `mlflow.pyfunc.spark_udf`. A reverse-ETL tool (Hightouch, Census) or Salesforce Data 360 zero-copy then reads
# MAGIC `esp_gold.propensity_audience` to activate it.

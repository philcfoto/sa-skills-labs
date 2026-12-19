"""
D5: Purchase propensity model with MLflow, from lakehouse features to an activation list.

Features are computed in Spark from silver tables as of a cutoff date (no leakage: only data
before the cutoff); the label is "ordered in the next 60 days". Training uses scikit-learn on a
pandas frame (small data), tracked with MLflow, then the registered model scores every contact
and the top decile with email consent becomes the audience.

On Databricks: MLflow is built in, experiments live in the workspace and models register to
Unity Catalog (`mlflow.set_registry_uri("databricks-uc")`, name `catalog.esp_ml.propensity`).
Locally: MLflow uses a SQLite tracking store in a temp folder.
"""
from __future__ import annotations

import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spark_session import Namespace, get_spark, on_databricks  # noqa: E402

os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
FEATURES = ["recency_days", "orders_180d", "revenue_180d", "opens_90d", "clicks_90d", "tenure_days",
            "email_opted_in"]
CUTOFF = date(2026, 9, 1)
HORIZON_DAYS = 60


def build_features(spark: SparkSession, ns: Namespace, cutoff: date = CUTOFF,
                   horizon_days: int = HORIZON_DAYS) -> DataFrame:
    s = lambda t: spark.table(ns.table("silver", t))          # noqa: E731
    c = F.lit(str(cutoff)).cast("timestamp")
    end = F.lit(str(cutoff + timedelta(days=horizon_days))).cast("timestamp")
    orders = s("orders")
    past = orders.filter(F.col("order_at") < c)
    hist = past.groupBy("contact_id").agg(
        F.datediff(c, F.max("order_at")).alias("recency_days"),
        F.sum(F.when(F.col("order_at") >= F.date_sub(c, 180), 1).otherwise(0)).alias("orders_180d"),
        F.sum(F.when(F.col("order_at") >= F.date_sub(c, 180), F.col("revenue_gbp")).otherwise(0))
         .cast("double").alias("revenue_180d"))
    eng = (s("events").filter((F.col("event_at") < c) & (F.col("event_at") >= F.date_sub(c, 90)))
           .join(s("sends").select("send_id", "contact_id"), "send_id")
           .groupBy("contact_id").agg(F.sum(F.expr("CAST(event_type = 'open' AS INT)")).alias("opens_90d"),
                                      F.sum(F.expr("CAST(event_type = 'click' AS INT)")).alias("clicks_90d")))
    label = (orders.filter((F.col("order_at") >= c) & (F.col("order_at") < end))
             .select("contact_id").distinct().withColumn("label", F.lit(1)))
    consent = (s("consents_current").filter("channel = 'email'")
               .select("contact_id", F.expr("CAST(status = 'opted_in' AS INT)").alias("email_opted_in")))
    return (s("contacts").filter(F.col("created_at") < c)
            .select("contact_id", "brand_id", F.datediff(c, "created_at").alias("tenure_days"))
            .join(hist, "contact_id", "left").join(eng, "contact_id", "left")
            .join(consent, "contact_id", "left").join(label, "contact_id", "left")
            .na.fill({"recency_days": 9999, "orders_180d": 0, "revenue_180d": 0.0, "opens_90d": 0,
                      "clicks_90d": 0, "email_opted_in": 0, "label": 0}))


def train(pdf: pd.DataFrame, tracking_uri: str | None = None, register_as: str | None = None) -> dict:
    """Train, evaluate on a held-out split, log to MLflow. Returns metrics + run/model ids."""
    import mlflow
    import mlflow.sklearn
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, roc_auc_score
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    if on_databricks():                                   # pragma: no cover
        mlflow.set_registry_uri("databricks-uc")
    exp_name = os.environ.get("ESP_EXPERIMENT", "/Shared/esp-propensity" if on_databricks() else "esp-propensity")
    if tracking_uri and tracking_uri.startswith("sqlite:///") and mlflow.get_experiment_by_name(exp_name) is None:
        # keep artifacts next to the local DB instead of ./mlruns in whatever folder you ran from
        artifacts = Path(tracking_uri.removeprefix("sqlite:///")).parent / "artifacts"
        mlflow.create_experiment(exp_name, artifact_location=artifacts.as_uri())
    mlflow.set_experiment(exp_name)
    X, y = pdf[FEATURES].astype(float), pdf["label"].astype(int)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)
    candidates = {
        "logreg": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced")),
        "hgb": HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=42),
    }
    results = {}
    for name, model in candidates.items():
        with mlflow.start_run(run_name=name) as run:
            model.fit(X_tr, y_tr)
            p = model.predict_proba(X_te)[:, 1]
            auc, ap = roc_auc_score(y_te, p), average_precision_score(y_te, p)
            mlflow.log_params({"model": name, "cutoff": str(CUTOFF), "horizon_days": HORIZON_DAYS,
                               "features": ",".join(FEATURES), "rows": len(pdf)})
            mlflow.log_metrics({"test_auc": auc, "test_avg_precision": ap, "base_rate": float(y.mean())})
            results[name] = {"auc": auc, "ap": ap, "run_id": run.info.run_id, "model": model}
    best = max(results, key=lambda k: results[k]["auc"])
    with mlflow.start_run(run_id=results[best]["run_id"]):
        info = mlflow.sklearn.log_model(results[best]["model"], name="model", input_example=X_te.head(5),
                                        registered_model_name=register_as)
        mlflow.set_tag("champion", "true")
    return {"best": best, "model_uri": info.model_uri, "base_rate": float(y.mean()),
            **{f"{k}_auc": round(v["auc"], 4) for k, v in results.items()}}


def score_audience(spark: SparkSession, ns: Namespace, model_uri: str, top_fraction: float = 0.1) -> DataFrame:
    """Batch-score today's features with the logged model; keep the top slice who are email-opted-in.
    On Databricks you'd use mlflow.pyfunc.spark_udf(spark, model_uri) to score in parallel."""
    import mlflow.sklearn
    today = build_features(spark, ns, cutoff=date(2026, 12, 1), horizon_days=0).toPandas()
    model = mlflow.sklearn.load_model(model_uri)
    today["propensity"] = model.predict_proba(today[FEATURES].astype(float))[:, 1]
    k = max(1, int(len(today) * top_fraction))
    top = today.sort_values("propensity", ascending=False).head(k)
    top = top[top["email_opted_in"] == 1][["contact_id", "brand_id", "propensity"]]
    return spark.createDataFrame(top)


def local_tracking_uri() -> str:
    return f"sqlite:///{tempfile.mkdtemp(prefix='mlflow-')}/mlflow.db"


if __name__ == "__main__":
    from medallion import run_all
    spark, ns = get_spark(), Namespace()
    run_all(spark, ns)
    pdf = build_features(spark, ns).toPandas()
    print(f"training rows: {len(pdf)}, positives: {int(pdf.label.sum())}")
    res = train(pdf, tracking_uri=local_tracking_uri(), register_as="esp_propensity")
    print({k: v for k, v in res.items()})
    aud = score_audience(spark, ns, res["model_uri"])
    print(f"audience: {aud.count()} contacts (top 10% by propensity, email opted in)")
    aud.orderBy(F.desc("propensity")).show(5)

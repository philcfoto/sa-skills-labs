# Databricks Lab: lakehouse, Delta, Unity Catalog, pipelines, MLflow and APIs

> Takes the ESP dataset that the SQL, Python, JavaScript and API labs already use and builds it into a governed lakehouse: **bronze → silver → gold on Delta Lake**, Unity Catalog permissions and masking, a **Spark Declarative Pipeline**, a **propensity model in MLflow**, and **REST clients in Python and JavaScript** that query a SQL warehouse from outside. Ends with the **top 20 questions** an SA gets about Databricks.

It builds on the other tracks rather than repeating them:

| You already have | This lab adds |
|---|---|
| [SQL](../sql): T-SQL joins, windows, RFM, cohorts | The same questions in **Databricks SQL** (`QUALIFY`, `GROUP BY ALL`, `PIVOT`, time travel, materialized views, AI Functions) |
| [Python](../python): pandas, API clients, hashing | **PySpark** at table scale, Delta `MERGE`, SCD2, change data feed, MLflow |
| [JavaScript](../javascript): fetch clients, Node servers | A zero-dependency **Statement Execution API** client for Node, Databricks Apps or a BFF |
| [APIs](../apis) / [Postman expert](../postman-expert): pagination, retries, async polling | The same patterns on real Databricks APIs: hybrid wait, chunk links, `Retry-After`, Jobs run-and-wait |

**Two ways to run it.** Everything runs **locally with open-source Spark 4.1 + Delta Lake 4.1** (the engine and table format Databricks runs), so CI proves it works. The same code runs on **Databricks Free Edition** through the notebooks or the bundle, with tables in Unity Catalog. Free Edition is serverless-only, has one 2X-Small SQL warehouse and one active pipeline per type, and is for non-commercial use ([limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)).

## The customer problem
A retail group runs eight brands across Adobe Campaign, Acoustic, Dotdigital and Klaviyo. Each ESP exports CSVs nightly. Marketing wants one view of campaign performance and customer value, a consent-safe audience they can push back into the ESPs and ad platforms, and a propensity score. Legal wants to know who can see email addresses and what a contact's consent was on any given date. The CFO wants to know what it costs. The CTO has heard "lakehouse" and wants to know if it's more than a data lake with a new name.

## Architecture
```mermaid
flowchart LR
  ESP[ESP CSV exports<br/>4 providers, 8 brands] --> VOL[(UC Volume<br/>/Volumes/esp_lab/esp_raw/landing)]
  VOL -->|Auto Loader / read_files| B[Bronze<br/>strings + lineage]
  B -->|types, rules, dedupe,<br/>quarantine| S[Silver<br/>contacts, consent SCD2,<br/>sends, events, orders]
  S --> G[Gold<br/>campaign_performance<br/>contact_rfm<br/>activation_audience]
  S --> F[Features] --> ML[MLflow runs] --> REG[UC model<br/>esp_ml.esp_propensity]
  REG --> AUD[propensity_audience]
  G & AUD --> WH[SQL warehouse]
  WH -->|Statement Execution API| APP[Python / Node apps]
  WH --> GEN[Genie Agent / dashboards]
  G & AUD -->|reverse ETL or zero-copy| ACT[ESPs, ad platforms,<br/>Salesforce Data 360]
  UC{{Unity Catalog: grants, row filters,<br/>column masks, tags, lineage, audit}} -.-> B & S & G & REG
```

## Labs
| Lab | Files | What it proves |
|---|---|---|
| D1 | [`src/medallion.py`](src/medallion.py), [`src/quality.py`](src/quality.py) | **Medallion on Delta**: bronze keeps raw strings plus `_metadata.file_path` lineage; silver casts types, lower-cases emails, **de-duplicates 15 same-brand contacts** and re-points their orders, resolves current consent with a window, and **quarantines** rule failures with the rule names instead of silently dropping them; gold builds campaign funnels, **NTILE RFM segments** and a **consent-filtered, SHA-256-only activation audience** |
| D2 | [`src/delta_ops.py`](src/delta_ops.py) | **MERGE** that only rewrites changed rows (re-running it changes nothing), **change data feed**, hand-written **SCD type 2** for consent with a point-in-time "what was their consent on 1 Dec?" query, **time travel and RESTORE** after an accidental delete, **schema enforcement vs `mergeSchema`**, **liquid clustering** + `OPTIMIZE`, and why `VACUUM RETAIN 0 HOURS` is refused |
| D3 | [`src/governance.py`](src/governance.py), [`sql/03_unity_catalog.sql`](sql/03_unity_catalog.sql) | **Unity Catalog as code**: a role matrix rendered to `GRANT`s, a least-privilege linter (missing `USE CATALOG`/`USE SCHEMA`, `ALL PRIVILEGES`, analysts on bronze, writable sync service principals), a **row filter** by brand, an **email column mask**, PII tags, lineage and billing system-table queries |
| D4 | [`pipelines/esp_pipeline.sql`](pipelines/esp_pipeline.sql), [`pipelines/esp_pipeline.py`](pipelines/esp_pipeline.py) | The same medallion as a **Lakeflow Spark Declarative Pipeline**, in SQL and Python: streaming tables from `read_files` / Auto Loader, **expectations** generated from the same rules as D1 (a test fails if they drift), **`AUTO CDC ... STORED AS SCD TYPE 2`** for consent, materialized views for gold |
| D5 | [`src/ml_propensity.py`](src/ml_propensity.py) | **Point-in-time features** (no leakage past the cutoff), "orders in the next 60 days" label, logistic regression vs gradient boosting tracked in **MLflow**, the winner **registered** (to Unity Catalog on Databricks), then batch scoring into a top-decile, email-opted-in audience |
| D6 | [`src/dbx_rest.py`](src/dbx_rest.py), [`src/mock_databricks.py`](src/mock_databricks.py) | **Statement Execution API 2.0** client: named, typed parameters (an injection string stays a value), hybrid `wait_timeout` then polling, **chunked results** via `next_chunk_internal_link`, string-to-type conversion, cancel on timeout, **429/503 back-off with `Retry-After`**. **Jobs API 2.2** run-now and wait. A local mock (DuckDB over the ESP CSVs) follows the public request/response shapes |
| D7 | [`js/dbsqlClient.js`](js/dbsqlClient.js) | The same client in **JavaScript** with no dependencies: `BIGINT` IDs above 2^53 come back as `BigInt`, `DECIMAL` money stays an exact string, `AbortSignal` cancels server-side |
| SQL | [`sql/04_databricks_sql_exercises.sql`](sql/04_databricks_sql_exercises.sql) | 10 Databricks SQL exercises with answers: `QUALIFY`, `GROUP BY ALL`, `try_divide`, running totals, `LEFT ANTI JOIN`, `PIVOT`, `DESCRIBE HISTORY` / `table_changes`, parameter markers, `ai_classify`, materialized views, `CLUSTER BY` |
| Deploy | [`databricks.yml`](databricks.yml), [`resources/esp_lab.yml`](resources/esp_lab.yml), [`notebooks/`](notebooks) | A **Declarative Automation Bundle** (formerly Databricks Asset Bundle) with dev/prod targets: a serverless Lakeflow Job (setup → medallion → Delta ops + model, plus a pipeline refresh) and the pipeline, over six source-format notebooks |

## Run locally
Needs Python 3.11+, Java 17 or 21 and Node 20+. From the repo root:
```bash
pip install -r labs/databricks/requirements.txt
pytest labs/databricks -q                     # 21 tests (~2 min: starts Spark, downloads Delta jars once)
(cd labs/databricks/js && npm test)           # 8 tests

python labs/databricks/src/medallion.py       # bronze → silver → gold, top campaigns, segments
python labs/databricks/src/delta_ops.py       # MERGE, CDF, SCD2, time travel, schema, clustering
python labs/databricks/src/governance.py      # grants, least-privilege findings, policies
python labs/databricks/src/ml_propensity.py   # features → MLflow → registered model → audience
python labs/databricks/src/dbx_rest.py        # SQL + Jobs API clients against the local mock
```

### What you'll see
```text
silver  {'contacts': 1740, 'contacts_quarantine': 0, ... 'orders': 1904}
gold    {'campaign_performance': 35, 'contact_rfm': 983, 'activation_audience': 383, 'consent_summary': 24}
MERGE contacts: numTargetRowsUpdated=2, numTargetRowsInserted=1, quarantined=1
consent on 1 Dec: opted_in | on 3 Dec: opted_out
time travel: {'rows_after_delete': 1503, 'rows_at_old_version': 1741, 'rows_after_restore': 1741}
schema: {'rejected_without_mergeSchema': True, 'columns': [..., 'discount_code']}
VACUUM RETAIN 0 HOURS: refused
{'best': 'logreg', 'logreg_auc': 0.61, 'hgb_auc': 0.57, ...}
async + chunked: 4295 rows across 43 chunks
job run: {'result_state': 'SUCCESS', 'lifecycle': ['QUEUED', 'PENDING', 'RUNNING', 'TERMINATED']}
```
Two things worth discussing in an interview:
- **The best campaigns by revenue per send are all SMS, with an open rate of 0.** SMS has no open tracking, so a blended "open rate" league table punishes SMS and flatters email. Compare channels on clicks, orders and revenue per send.
- **The propensity model's AUC is about 0.6.** That's honest for synthetic data with weak signal, and the simpler logistic regression beat gradient boosting. Say so, check lift in the top decile against a holdout before anyone activates it, and don't oversell "AI".

## Run on Databricks Free Edition
1. Sign up at [databricks.com/learn/free-edition](https://www.databricks.com/learn/free-edition).
2. **Workspace → Create → Git folder** → this repo's URL.
3. Open `labs/databricks/notebooks/00_setup` and **Run all** (creates `esp_lab`, schemas and a volume, then copies the CSVs in). Then run `01` to `05` in order. Each notebook has a `catalog` widget.
4. For the pipeline: **Jobs & Pipelines → Create → ETL pipeline**, add `pipelines/esp_pipeline.sql` as source code, set default catalog `esp_lab`, schema `esp_pipeline`, and configuration `landing = /Volumes/esp_lab/esp_raw/landing`.
5. Or deploy it all as code with the [Databricks CLI](https://docs.databricks.com/aws/en/dev-tools/cli/install): set your workspace URL in `databricks.yml`, then `databricks bundle deploy -t dev` and `databricks bundle run esp_lab_job -t dev` from `labs/databricks`.
6. Try a **Genie Agent** (formerly Genie space) over `esp_gold.campaign_performance` and `contact_rfm`: add instructions such as "revenue means revenue_gbp" and two example SQL queries, then ask "Which brand's SMS campaigns made the most per send?"

## Discovery questions I ask about a Databricks estate
1. Which **workloads** are in scope: BI/SQL, data engineering, streaming, ML, GenAI apps? Which one pays for the platform in year one?
2. Are you on **Unity Catalog** everywhere, or still on the legacy Hive metastore in some workspaces? Who owns catalogs, and how are groups provisioned (SCIM from Entra/Okta)?
3. **Classic or serverless** compute? Who can create clusters, and are there compute policies, tags and budget alerts? Do you look at `system.billing.usage`?
4. How does code reach production: **Git folders, bundles, CI with a service principal**, or notebooks edited in prod?
5. Where does **PII** live, and how is it protected: masks, row filters, tags, separate catalogs? How do you handle erasure requests on Delta tables (delete, then purge deletion vectors and VACUUM)?
6. Who **consumes** the gold data: Power BI/Tableau through SQL warehouses, reverse ETL to SaaS, Salesforce zero-copy, apps via the SQL API, partners via OpenSharing (formerly Delta Sharing)?
7. Is anyone building **agents or RAG** yet? Where are evaluation and tracing, and what needs a human in the loop?

## Production considerations
| Area | What I'd do for real |
|---|---|
| Security | OAuth M2M service principals for jobs and apps (no personal tokens); secrets in secret scopes; least-privilege grants generated from a reviewed matrix (D3); private networking and IP access lists where the tier allows |
| Privacy | Email masked by default, row filters by brand, `pii` tags driving policy; only hashed identifiers leave the platform; documented erasure process (DELETE + `REORG TABLE ... APPLY (PURGE)` + VACUUM) |
| Data quality | Shared rules applied as pipeline expectations with quarantine tables, alerts on rising drop rates in the pipeline event log, contract tests on bronze schemas |
| Performance | Liquid clustering (or `CLUSTER BY AUTO`) instead of hand-tuned partitions; predictive optimization on managed tables; Photon-enabled SQL warehouses sized by concurrency, with auto-stop |
| Cost | Serverless budget policies and tags per team; job compute rather than all-purpose clusters for schedules; weekly review of `system.billing.usage` |
| Delivery | Bundles with dev/staging/prod targets, unit tests on PySpark functions (as here) in CI, deploy from CI as a service principal |
| Operations | Job failure notifications to Slack/PagerDuty, pipeline event log and system tables in a monitoring dashboard, runbooks for backfills (time travel, RESTORE) |

## Top 20 Solutions Architect questions: Databricks

### Databricks for Solutions Architects
1. **What is a lakehouse, and when would you not recommend Databricks?** Warehouse reliability (ACID tables, governance, fast SQL) on open files in your own cloud storage, with one copy of data serving BI, engineering, streaming and ML. I wouldn't lead with it for a small team whose only need is dashboards on a few gigabytes, where a SaaS warehouse or even Postgres is simpler, or where nobody will own a data platform.
2. **How does Delta Lake give you ACID transactions on object storage?** Data is Parquet files; every change writes a new JSON commit to `_delta_log`, with periodic Parquet checkpoints. Readers see a consistent snapshot of the log, and writers use optimistic concurrency: if two commits conflict, one retries or fails. That same log gives time travel, schema enforcement and the change data feed.
3. **What goes in bronze, silver and gold, and what mistakes do teams make?** Bronze is raw and append-only with lineage; silver is typed, cleaned, de-duplicated and conformed; gold is shaped for consumers. Common mistakes: cleaning data in bronze (you lose the ability to replay), building gold straight from bronze, copying every table through all three layers when it doesn't need it, and silently dropping bad rows instead of quarantining them.
4. **How is Unity Catalog organised, and why do grants sometimes "not work"?** Metastore → catalog → schema → tables, views, volumes, functions and models, addressed as `catalog.schema.object`. Privileges inherit downwards, but you need `USE CATALOG` and `USE SCHEMA` before `SELECT` means anything, which is the usual reason a grant "doesn't work". Add row filters, column masks and tag-based (ABAC) policies for fine-grained control; lineage and audit logs come for free.
5. **How do you make a MERGE fast and safe to re-run?** De-duplicate the source first (two source rows matching one target row is an error), put the key in the clustering columns so files can be skipped, and add a `WHEN MATCHED AND <something changed>` condition so unchanged rows aren't rewritten. Then re-running the same batch is a no-op (D2 checks this) and the change data feed stays clean.
6. **How do you build SCD type 2 on Databricks?** Either a hand-written MERGE that closes the current row and inserts the new one (D2), or in a pipeline `AUTO CDC ... STORED AS SCD TYPE 2` with `KEYS` and `SEQUENCE BY` (D4), which also copes with out-of-order and late events. I recommend AUTO CDC for anything continuous and reserve hand-written MERGE for one-off backfills.
7. **Auto Loader, COPY INTO, read_files or Lakeflow Connect: how do you choose?** Auto Loader (`cloudFiles`) for continuous, incremental file ingestion at scale with schema evolution and rescued data; `COPY INTO` for simple, idempotent SQL batch loads of a few thousand files; `read_files` in SQL and pipelines (as a stream, it uses Auto Loader underneath); Lakeflow Connect managed connectors for SaaS apps and databases such as Salesforce or SQL Server, where you'd otherwise buy Fivetran.
8. **When do you use Spark Declarative Pipelines rather than notebooks in a job?** When the work is a dependency graph of tables: you declare tables and expectations, and the pipeline works out order, incremental processing, retries, checkpoints and data-quality metrics. Use Lakeflow Jobs to orchestrate things that aren't tables, such as ML training, API calls, notebooks and dbt, and to schedule the pipeline itself.
9. **Streaming table, materialized view or view?** A streaming table processes each new input row once (append-style ingestion, CDC). A materialized view stores a query result and refreshes it, incrementally where it can (aggregates, joins for BI). A view stores nothing and recomputes on read. Bronze and silver are usually streaming tables; gold is usually materialized views.
10. **Serverless or classic compute?** Serverless starts in seconds, needs no cluster tuning, and Databricks manages and patches it; you pay a higher DBU rate for none of the idle time, and it's the only option on Free Edition. Classic still makes sense for custom libraries or init scripts, GPU types, specific networking, or very steady 24/7 workloads where reserved capacity is cheaper. Photon (the C++ engine) speeds up SQL and DataFrame work on both.
11. **A job got slow. What do you check?** The Spark UI or query profile for skew (one task far longer than the rest), spill, and the number of files scanned. Typical fixes: too many small files (`OPTIMIZE`, or turn on predictive optimization), no data skipping (liquid clustering on the filter and join keys rather than over-partitioning), skewed joins (AQE skew handling, salting), Python UDFs where built-in functions would do, and right-sizing compute.
12. **How do time travel and VACUUM interact, and how do you handle a GDPR erasure?** Time travel reads older files that the log still references; VACUUM deletes unreferenced files older than the retention period (7 days by default), after which those versions are gone. For erasure: `DELETE` the rows, purge deletion vectors with `REORG TABLE ... APPLY (PURGE)` if they're enabled, then VACUUM once retention passes; also check the change data feed, bronze copies and anything downstream.
13. **How do you control Databricks costs?** Tag everything and read `system.billing.usage` by team and product; serverless budget policies; auto-stop on SQL warehouses; job compute rather than always-on all-purpose clusters for schedules; compute policies that cap size; and kill the dashboards that refresh every minute but nobody opens. The usual surprises are idle interactive clusters and oversized warehouses.
14. **How do you do CI/CD on Databricks?** Git folders for development, a Declarative Automation Bundle (formerly Databricks Asset Bundle) describing jobs, pipelines, dashboards and permissions as YAML, and CI that runs unit tests, `databricks bundle validate`, then deploys to dev, staging and prod targets as a service principal. Nobody edits production notebooks by hand.
15. **An app needs data from Databricks. What are the options?** The SQL Statement Execution API or the SDKs for occasional queries (D6, D7); JDBC/ODBC drivers for BI tools; Databricks Apps to host the app next to the data with built-in auth; and Lakebase (managed Postgres) or synced tables when the app needs millisecond, high-concurrency OLTP reads that a SQL warehouse isn't designed for.
16. **What does MLOps look like on Databricks?** Features computed point-in-time in Delta (D5); experiments tracked in MLflow; the model registered in Unity Catalog, with `@champion`/`@challenger` aliases rather than stages; batch scoring in a job, or real-time with Model Serving (plus online feature serving); and monitoring for drift and quality. Unity Catalog governs and traces the model like a table.
17. **What does the GenAI stack look like?** AI Functions (`ai_query`, `ai_classify`, `ai_extract`) for LLM calls in SQL; AI Search (formerly Vector Search) for retrieval; Agent Bricks and the Mosaic AI Agent Framework for building agents; MLflow tracing and evaluation with LLM judges for quality; and Unity AI Gateway for model access, rate limits, guardrails and usage logging. Most of the work is evaluation data and governance, not the model call.
18. **How do you make a Genie Agent give trustworthy answers?** Keep it to a few well-modelled gold tables or metric views with clear names and comments, add instructions that define business terms, include example and trusted SQL for key questions, test it with a benchmark of real questions, and review the generated SQL. Unity Catalog permissions still apply to every user, so Genie never shows them data they can't already query.
19. **How do you share data with a partner or another platform?** OpenSharing (formerly Delta Sharing) shares live tables, views, volumes and models without copying, to Databricks or to other tools via open connectors; Databricks Marketplace for wider distribution. For joint analysis where neither side may see the other's rows, Databricks Clean Rooms (not on Free Edition). For Iceberg engines, managed Iceberg tables or Iceberg reads on Delta tables (formerly UniForm).
20. **How does Databricks fit a composable CDP?** The lakehouse holds the customer 360: identity resolution, consent history (SCD2), RFM and propensity features (D1, D2, D5). Activation goes out through reverse ETL (Hightouch, Census), zero-copy with Salesforce Data 360, or direct connectors to ESPs and ad platforms, with only consented, hashed identifiers (the D1 audience). The trade-off against a packaged CDP is control and cost versus needing a data team and building real-time journeys yourself.

## References
- Free Edition limits: [docs.databricks.com/…/free-edition-limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
- Delta Lake (open source): [docs.delta.io](https://docs.delta.io/latest/index.html)
- Unity Catalog privileges, row filters and column masks: [docs.databricks.com/…/data-governance/unity-catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/)
- Spark Declarative Pipelines, Python: [docs.databricks.com/…/ldp/developer/python-dev](https://docs.databricks.com/aws/en/ldp/developer/python-dev)
- AUTO CDC INTO: [docs.databricks.com/…/dlt-sql-ref-apply-changes-into](https://docs.databricks.com/aws/dlt-ref/dlt-sql-ref-apply-changes-into)
- SQL Statement Execution API: [docs.databricks.com/…/sql/statement-execution](https://docs.databricks.com/api/workspace/statementexecution)
- Jobs API 2.2: [docs.databricks.com/api/workspace/jobs](https://docs.databricks.com/api/workspace/jobs)
- Declarative Automation Bundles: [docs.databricks.com/…/dev-tools/bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/)
- MLflow models in Unity Catalog: [docs.databricks.com/…/machine-learning/manage-model-lifecycle](https://docs.databricks.com/aws/en/machine-learning/manage-model-lifecycle/)
- OpenSharing (formerly Delta Sharing): [databricks.com/blog/introducing-opensharing…](https://www.databricks.com/blog/introducing-opensharing-next-evolution-delta-sharing-agentic-era)
- Product renames (DLT → Spark Declarative Pipelines, DABs → Declarative Automation Bundles, Vector Search → AI Search, Genie spaces → Genie Agents): check the [Databricks release notes](https://docs.databricks.com/aws/en/release-notes/product/)

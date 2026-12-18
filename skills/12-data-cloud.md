# 12 · Data & Cloud

**CV line:** MySQL, Microsoft SQL Server; AWS, Microsoft Azure, Google Cloud Platform, IBM Cloud

> **Scope:** MySQL and SQL Server are **excluded** (SQL already covered via your SQL course, with SQL Server in Docker). This file covers the **cloud platforms** from an SA perspective, including the cloud data warehouses that martech now depends on.

## How a Solutions Architect talks about this category
- **Shared responsibility model:** what the cloud secures vs what the customer secures.
- **Well-Architected pillars:** operational excellence, security, reliability, performance, cost, sustainability (AWS; Azure and GCP have equivalents).
- **Martech-relevant services:** serverless functions (webhooks, CAPI relays), event streaming (Kinesis/Event Hubs/Pub/Sub), object storage (data exchange, SFTP replacement), warehouses (Redshift/Synapse-Fabric/BigQuery; plus Snowflake/Databricks across clouds), identity (IAM, Entra ID), secrets managers, and **AI platforms (Bedrock, Azure AI Foundry/OpenAI, Vertex AI)**.
- **Data residency & GDPR:** region selection, data transfer mechanisms (UK/EU), encryption and key management.

| Cloud | Free route | Suggested cert to refresh | Priority |
|---|---|---|---|
| Google Cloud | $300 credit + Always Free + BigQuery sandbox | Cloud Digital Leader → Associate Cloud Engineer | ★★★ (GA4/BigQuery/sGTM synergy) |
| AWS | Free Tier + credits | Cloud Practitioner → Solutions Architect Associate | ★★★ (most SA job ads) |
| Azure | Free account credit | AZ-900 → AI-900/AZ-305 | ★★ |
| IBM Cloud | Lite tier | Optional | ★ |

## Category lab: "Same webhook-to-warehouse pipeline on three clouds"
Build a **serverless event relay**: receive a webhook (e.g. Shopify order) → validate HMAC → write to object storage → stream into a warehouse → expose a daily metric.
- **GCP:** Cloud Run function → Pub/Sub → BigQuery subscription → Looker Studio
- **AWS:** API Gateway + Lambda → Kinesis Data Firehose → S3 → Athena
- **Azure:** Functions → Event Hubs → Fabric/ADLS → Power BI
- Infrastructure as code with **Terraform** (one module per cloud), secrets in each cloud's secret manager, cost estimates in README.
- **GitHub demo:** `demos/multicloud-webhook-to-warehouse/`, which shows real architecture literacy rather than certificate badges.

---

## Amazon Web Services (AWS)
**Refresh:** IAM (users, roles, policies, least privilege), VPC basics, EC2, **Lambda**, API Gateway, S3, DynamoDB, RDS/Aurora, Kinesis, EventBridge, SQS/SNS, CloudFront, CloudWatch, Secrets Manager, Redshift, Glue, Athena, **Amazon Bedrock** (+ AgentCore), Amazon Connect, Pinpoint→End User Messaging; Well-Architected.
**Lab:** AWS leg of the category lab + a Bedrock call summarising daily orders.
**Top 10 Q&A**
1. **Shared responsibility?** AWS secures the cloud (infrastructure). You secure what's in it (data, IAM, configuration).
2. **IAM role vs user?** Roles give temporary credentials assumed by services or people. Prefer roles over long-lived user keys.
3. **When to use Lambda?** Event-driven, short-lived workloads (webhooks, transforms) with pay-per-use.
4. **S3 storage classes?** Standard, Intelligent-Tiering, IA, Glacier: trade cost against access frequency.
5. **SQS vs SNS vs EventBridge?** SQS is queues (decoupling). SNS is pub/sub fan-out. EventBridge is an event bus with rules and SaaS integrations.
6. **Kinesis use case?** Real-time streaming ingestion (clickstream, events).
7. **Athena?** Serverless SQL over S3 data (pay per query).
8. **What is Amazon Bedrock?** Managed access to foundation models (incl. Anthropic Claude) with agents, knowledge bases and guardrails.
9. **Well-Architected Framework?** Six pillars used to review architectures.
10. **Multi-region design?** Active-passive/active-active with Route 53 health checks, replicated data and RTO/RPO targets.

## Microsoft Azure
**Refresh:** Entra ID (identity), subscriptions/resource groups, App Service, **Azure Functions**, Logic Apps, Event Grid/Event Hubs/Service Bus, Blob/ADLS Gen2, Azure SQL, Cosmos DB, **Microsoft Fabric**, Key Vault, Monitor/App Insights, **Azure AI Foundry** (Azure OpenAI and other models), Copilot Studio.
**Lab:** Azure leg of the category lab + Logic App sending a Teams Adaptive Card.
**Top 10 Q&A**
1. **Entra ID?** Microsoft's cloud identity service (formerly Azure AD) for SSO, conditional access and app registrations.
2. **Resource groups?** Logical containers for lifecycle and RBAC of related resources.
3. **Functions vs Logic Apps?** Functions are code-first serverless. Logic Apps are low-code workflow orchestration with connectors.
4. **Event Grid vs Event Hubs vs Service Bus?** Event Grid is reactive event routing. Event Hubs is high-throughput streaming. Service Bus is enterprise messaging and queues.
5. **What is Microsoft Fabric?** A unified SaaS analytics platform (OneLake, Data Factory, warehouse/lakehouse, Power BI).
6. **Key Vault?** Managed secrets, keys and certificates.
7. **Azure AI Foundry?** A platform to build, evaluate and deploy AI apps and agents with OpenAI and other models.
8. **Why enterprises pick Azure?** The Microsoft 365/Entra estate, enterprise agreements and hybrid (Arc).
9. **Cosmos DB?** Globally distributed multi-model NoSQL with tunable consistency.
10. **Monitoring?** Azure Monitor + Application Insights (APM, OpenTelemetry-based).

## Google Cloud Platform (GCP)
**Refresh:** IAM & service accounts, Cloud Run, Cloud Functions, Pub/Sub, **BigQuery** (partitioning, clustering, slots vs on-demand, BigQuery ML, GA4 export, BigQuery sandbox), Cloud Storage, Dataflow, Looker, **Vertex AI** (Gemini, Model Garden incl. Claude, Agent Builder), Secret Manager, Google Analytics/Ads ecosystem, **server-side GTM on Cloud Run**.
**Lab:** GCP leg + sGTM on Cloud Run (from lab 04) + BigQuery ML propensity model on GA4 sample data.
**Top 10 Q&A**
1. **Why GCP for martech?** Native GA4→BigQuery export, Google Ads Data Hub, sGTM on Cloud Run, Looker, and Vertex AI.
2. **BigQuery pricing?** On-demand (per TB scanned) or capacity (slots/editions).
3. **Partitioning vs clustering?** Partitioning splits tables (often by date) to prune scans. Clustering sorts within partitions for faster filtering.
4. **Cloud Run?** Serverless containers that scale to zero, ideal for sGTM, webhooks and MCP servers.
5. **Pub/Sub?** Global messaging/event ingestion with push/pull subscriptions (and direct BigQuery subscriptions).
6. **Service accounts?** Non-human identities. Prefer workload identity over key files.
7. **BigQuery ML?** Train models (logistic regression, k-means, boosted trees) in SQL.
8. **Vertex AI?** Google's ML/GenAI platform: Gemini, Model Garden (incl. Claude), agent tooling, evaluation.
9. **Ads Data Hub?** A privacy-safe clean room for analysing Google ads data with first-party data.
10. **Analytics Hub / data clean rooms?** Secure data sharing and clean-room collaboration in BigQuery.

## IBM Cloud
**Refresh:** IBM Cloud (VPC, Code Engine, Cloud Object Storage, Db2, Event Streams), Red Hat OpenShift on IBM Cloud, **watsonx** (watsonx.ai, watsonx.data, watsonx.governance, watsonx Orchestrate agents), hybrid-cloud positioning, regulated industries (financial services cloud).
**Lab:** Lite-tier: deploy the webhook relay to **Code Engine**; write a one-page "watsonx.governance vs alternatives" note (AI governance is a hot SA topic).
**Top 10 Q&A**
1. **IBM Cloud's positioning?** Hybrid cloud plus AI for regulated enterprises (built on Red Hat OpenShift).
2. **What is watsonx?** IBM's AI and data platform: watsonx.ai (models/studio), watsonx.data (lakehouse), watsonx.governance (AI risk/compliance).
3. **watsonx Orchestrate?** IBM's agent and automation platform for business workflows.
4. **Code Engine?** Serverless containers, functions and batch jobs.
5. **Red Hat OpenShift's role?** An enterprise Kubernetes platform enabling portable hybrid deployments.
6. **Cloud for Financial Services?** Controls framework and compliance-focused cloud for banks.
7. **Cloud Object Storage?** S3-compatible storage with tiering.
8. **Event Streams?** Managed Apache Kafka.
9. **Where does IBM win?** Mainframe-adjacent, regulated, hybrid estates with existing IBM relationships.
10. **Your angle?** IBM Watson Marketing heritage means credibility with IBM-centric customers on hybrid architecture and AI governance.

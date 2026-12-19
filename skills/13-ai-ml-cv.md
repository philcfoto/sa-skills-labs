# 13 · AI & ML (as listed on CV)

**CV line:** TensorFlow, PyTorch, Scikit-learn, Keras, XGBoost, Databricks, OpenAI (ChatGPT, Code Interpreter), UiPath (Studio, Orchestrator, AI agents)

> New AI skills (MCP, LLM APIs, agents, RAG, evals, governance) are in **`14-ai-mcp-llm-new.md`**.

## How a Solutions Architect talks about this category
For martech/CX roles, the ML conversation is about **use cases and the data pipeline**, not model maths:
- **Propensity** (purchase, churn), **CLV**, **next-best-action/offer**, **product recommendations**, **send-time optimisation**, **lookalike/segment discovery**, **anomaly detection** (traffic, revenue, tags).
- **Where the model runs:** inside the vendor (AEP Customer AI, Braze Predictive, Klaviyo predictions) vs in the warehouse/lakehouse (BigQuery ML, Databricks) vs custom (Python).
- **MLOps basics:** feature store, training/serving skew, monitoring drift, explainability, bias.
- **Note on the OpenAI line:** "Code Interpreter" is now **Advanced Data Analysis / Python tool in ChatGPT**; refresh the terminology.

## Category lab (flagship): "Churn/propensity model, three ways + activation"
Use a public dataset (e.g. the UCI Online Retail II transactions, or synthetic data):
1. **Feature engineering:** RFM + tenure + category affinity (pandas/SQL).
2. **Models:** scikit-learn logistic regression baseline → **XGBoost** → a small **Keras/PyTorch** MLP; compare AUC, precision@k, calibration; SHAP explanations.
3. **Databricks Free Edition:** reproduce in a notebook with **MLflow** tracking and register the best model.
4. **Activate:** write scores to a table → Hightouch/Klaviyo audience "high churn risk" (ties to the CDP lab).
5. **Explain for the business:** a one-page "how to read this model" for a CMO.
- **GitHub demo:** `demos/propensity-model-to-activation/`, a powerful "data → AI → activation" story.

---

## TensorFlow
**Top 10 Q&A**
1. **What is TensorFlow?** Google's open-source ML framework for building and deploying models at scale.
2. **Relationship to Keras?** Keras is TensorFlow's high-level API (`tf.keras`); Keras 3 is multi-backend.
3. **Deployment options?** TF Serving, TFLite (mobile/edge), TensorFlow.js (browser).
4. **Tensors?** Multi-dimensional arrays that flow through computation graphs.
5. **Eager vs graph execution?** Eager runs immediately (debuggable). `tf.function` compiles graphs for speed.
6. **TFX?** TensorFlow Extended, a production ML pipeline toolkit.
7. **TensorBoard?** Visualisation of training metrics and graphs.
8. **Martech use?** Recommendation models (TF Recommenders), image tagging, propensity.
9. **TensorFlow vs PyTorch today?** PyTorch dominates research and GenAI. TensorFlow persists in production/mobile estates.
10. **Hardware?** CPUs, GPUs and Google TPUs.

## PyTorch
**Top 10 Q&A**
1. **What is PyTorch?** An open-source deep learning framework (Meta-originated, now under the Linux Foundation's PyTorch Foundation).
2. **Why is it popular?** Pythonic, dynamic graphs, a huge research and GenAI ecosystem (Hugging Face).
3. **Core concepts?** Tensors, autograd, `nn.Module`, optimisers, DataLoaders.
4. **Training loop?** Forward → loss → `backward()` → `optimizer.step()` → zero grads.
5. **`torch.compile`?** Graph compilation for faster training and inference.
6. **Deployment?** TorchServe, ONNX export, ExecuTorch (edge).
7. **Fine-tuning LLMs?** Usually via PyTorch + Hugging Face Transformers/PEFT (LoRA).
8. **GPU usage?** `.to('cuda')`; distributed via DDP/FSDP.
9. **Martech relevance?** Embeddings for recommendations/search, custom NLP (reviews sentiment), vision.
10. **Lightning?** PyTorch Lightning structures training code and removes boilerplate.

## scikit-learn
**Top 10 Q&A**
1. **What is scikit-learn?** Python's standard library for classical ML (classification, regression, clustering).
2. **Estimator API?** `fit`, `predict`, `transform`: a consistent interface.
3. **Pipelines?** Chain preprocessing and model steps to avoid leakage.
4. **Train/test split & cross-validation?** Hold out data and use k-fold CV to estimate generalisation.
5. **Common algorithms?** Logistic regression, random forest, gradient boosting, k-means, DBSCAN.
6. **Metrics?** Accuracy, precision/recall, F1, ROC-AUC, log loss; choose based on business cost.
7. **Class imbalance?** Class weights, resampling, threshold tuning, precision@k.
8. **Feature scaling?** `StandardScaler`/`MinMaxScaler` for distance- and gradient-based models.
9. **Customer segmentation?** k-means on RFM features, with silhouette score to choose k.
10. **When not enough?** Deep learning for unstructured data (text, images) or massive scale.

## Keras
**Top 10 Q&A**
1. **What is Keras?** A high-level neural network API; Keras 3 runs on TensorFlow, JAX or PyTorch.
2. **Sequential vs Functional API?** Sequential is a linear layer stack. Functional supports multi-input/output and complex graphs.
3. **Compile/fit/evaluate?** Configure loss/optimiser/metrics, train, then assess.
4. **Callbacks?** EarlyStopping, ModelCheckpoint, learning-rate schedules.
5. **Overfitting controls?** Dropout, regularisation, early stopping, more data.
6. **Embedding layers?** Learn dense vectors for categorical items (products, users).
7. **Transfer learning?** Reuse pretrained models (e.g. ImageNet) for small datasets.
8. **Saving models?** `.keras` format, or SavedModel for serving.
9. **Use in martech?** Quick prototypes of deep recommenders and propensity nets.
10. **Keras vs raw PyTorch?** Keras is faster to prototype. PyTorch offers more low-level control.

## XGBoost
**Top 10 Q&A**
1. **What is XGBoost?** An optimised gradient-boosted decision tree library, a top performer on tabular data.
2. **Why it wins on tabular data?** It handles non-linearities, interactions, missing values and mixed features well.
3. **Key hyperparameters?** `n_estimators`, `learning_rate`, `max_depth`, `subsample`, `colsample_bytree`, regularisation (`lambda`, `alpha`).
4. **Overfitting control?** Early stopping, lower depth, smaller learning rate, regularisation.
5. **Feature importance?** Gain/cover/weight, and SHAP values for faithful explanations.
6. **Class imbalance?** `scale_pos_weight`.
7. **Alternatives?** LightGBM, CatBoost.
8. **Martech use cases?** Churn, purchase propensity, lead scoring, CLV regression.
9. **Distributed training?** Supported on Spark/Dask/Databricks.
10. **Explaining to marketers?** "Hundreds of small decision trees voting, each correcting the last one's mistakes."

## Databricks
**Refresh (certified Fundamentals):** Lakehouse, Delta Lake, Unity Catalog, notebooks, SQL warehouses, Lakeflow (pipelines/jobs), **MLflow**, Mosaic AI (model serving, vector search, Agent Framework/evaluation), Genie (NL→SQL), Delta Sharing, **Free Edition** (replaced Community Edition in 2025), marketing industry solutions (CDP-on-lakehouse, Hightouch/Amperity integrations).
**Lab:** Built: [`labs/databricks`](../labs/databricks) (medallion, Delta, Unity Catalog, pipelines, MLflow, REST clients, bundle) with a **top-20 Q&A**; finish with a Genie Agent (formerly Genie space) over the gold tables.
**Top 10 Q&A**
1. **What is a lakehouse?** It combines data-lake openness and scale with warehouse reliability and performance (ACID tables, governance).
2. **Delta Lake?** An open table format adding ACID transactions, time travel and schema enforcement to Parquet.
3. **Unity Catalog?** Unified governance for data and AI assets: permissions, lineage, discovery.
4. **MLflow?** Open-source experiment tracking, model registry and deployment.
5. **Mosaic AI?** Databricks' GenAI stack: serving, vector search, agent building and evaluation.
6. **Genie?** Natural-language questions over data, producing SQL answers.
7. **Delta Sharing?** An open protocol for secure data sharing across platforms.
8. **Free Edition limits?** Serverless-only, quota-limited, for personal learning, not commercial use.
9. **Databricks in martech?** A composable CDP foundation, identity resolution, propensity models, and zero-copy with Salesforce Data 360.
10. **Databricks vs Snowflake?** Databricks has Spark/ML-native, open-format heritage. Snowflake has SQL-warehouse heritage. Both converge on AI and lakehouse.

## OpenAI (ChatGPT, Code Interpreter → Advanced Data Analysis)
**Refresh:** ChatGPT (Plus/Team/Enterprise), Custom GPTs, ChatGPT apps/connectors (MCP-based), Python data analysis tool (formerly Code Interpreter), OpenAI API (Responses API, function/tool calling, structured outputs, embeddings), Agents SDK, Codex, realtime/voice, enterprise data controls.
**Lab:** Build the same "campaign performance analyst" in ChatGPT (upload CSV → analysis) and via API with tool calling against the demo MCP server, then compare with Claude (see file 14).
**Top 10 Q&A**
1. **What was Code Interpreter?** ChatGPT's sandboxed Python tool for file analysis and charts, now called data analysis / the Python tool.
2. **Custom GPTs?** Configured ChatGPT assistants with instructions, knowledge files and actions/apps.
3. **Function/tool calling?** The model returns structured calls to your defined functions, and your code executes them.
4. **Structured outputs?** Responses guaranteed to match a JSON schema.
5. **Embeddings?** Vector representations of text for search, clustering and RAG.
6. **Responses API?** OpenAI's unified API for stateful, tool-using model interactions.
7. **Agents SDK?** A framework for multi-agent workflows with handoffs, tools and tracing.
8. **ChatGPT and MCP?** ChatGPT supports MCP-based apps/connectors to external tools and data.
9. **Enterprise privacy?** Business data not used for training by default, SSO, admin controls, data residency options.
10. **How to position vs Claude/Gemini?** Multi-model is the norm. Choose per task on quality, cost, latency, governance and integration (MCP is cross-vendor).

## UiPath (Studio, Orchestrator, AI agents)
**Refresh:** Studio/StudioX (automation design), Robots (attended/unattended), Orchestrator (deploy, schedule, queues, assets/credentials), Document Understanding, Integration Service, **Agentic Automation** (Agent Builder, Maestro orchestration of agents + robots + people), UiPath MCP support, Automation Cloud Community (free).
**Lab:** Community edition: automate "download daily ad spend CSV → transform → upload to Google Sheet" with an unattended robot; then add an AI agent step that summarises anomalies and routes to a human (Action Center).
**Top 10 Q&A**
1. **What is RPA?** Software robots mimicking UI interactions to automate rule-based tasks.
2. **Studio vs StudioX?** Studio is for developers (complex workflows). StudioX is for citizen developers (Excel/Outlook-centric).
3. **Attended vs unattended robots?** Attended run with a user on their desktop. Unattended run independently on servers, scheduled by Orchestrator.
4. **Orchestrator's role?** Deploy, schedule, monitor robots; manage queues, assets and credentials.
5. **Queues?** Transaction items processed by robots, with retries and SLAs.
6. **Document Understanding?** AI extraction from invoices, forms and documents with human validation.
7. **Agentic automation?** LLM agents that reason and use tools, combined with deterministic robots and human approvals (Maestro).
8. **When RPA vs API?** API when available (robust). RPA for legacy UIs without APIs.
9. **Governance?** Automation Ops policies, credential vaults, audit logs.
10. **Martech example?** Reconciling ad platform spend with finance, CMS bulk updates, legacy portal data pulls.

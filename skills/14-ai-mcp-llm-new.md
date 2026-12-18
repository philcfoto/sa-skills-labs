# 14 · New AI skills to add: MCP, LLMs, agents, RAG, evals, governance

These aren't on the CV's skills table yet. They're what hiring managers now probe hardest in SA interviews, and your Attentive MCP advisory work gives you a head start.

## Suggested CV additions (once labs are public)
> **AI & agents:** Model Context Protocol (MCP server design, OAuth, tool safety), LLM APIs (Anthropic Claude, OpenAI, Google Gemini), retrieval-augmented generation (embeddings, vector search), agent frameworks (Claude Agent SDK, OpenAI Agents SDK, LangGraph), evaluation and guardrails, AI governance (EU AI Act, ISO/IEC 42001); vendor agents (Salesforce Agentforce, Adobe CX Enterprise agents, Optimizely agent platform, SitecoreAI Agentic Studio)

## Key facts to have straight (Dec 2026)
- **MCP spec 2026-07-28** is the current stable revision: a **stateless protocol core** (each request carries protocol version and capabilities in `_meta`, with `Mcp-Method`/`Mcp-Name` headers), Multi Round-Trip Requests, hardened authorisation (issuer validation against OAuth mix-up attacks), a formal extensions framework and a deprecation policy. HTTP+SSE transport is deprecated; use **Streamable HTTP**. Next revisions are targeted for March and September 2027.
- MCP is now stewarded under the **Agentic AI Foundation (Linux Foundation)**.
- Official, vendor-run MCP servers now exist across your CV vendors: **Shopify** (several), **Salesforce** (hosted, GA), **HubSpot** (GA), **Klaviyo**, **Datadog**, **Google Ads & GA4** (read-only), **Meta Ads** (open beta), **Amplitude**, **Mixpanel**, **Slack**, **GitHub**, **Attentive**, and Adobe CX Enterprise exposes MCP endpoints.

---

## A. Model Context Protocol (MCP)
**What to be able to do:** explain it in 30 seconds and in 30 minutes; build a server; connect it to Claude/ChatGPT/Cursor; secure it; know when *not* to use it.
**Lab (included, runnable):** **`demos/martech-mcp-server/`**, a Python MCP server exposing a mock retail CDP/commerce dataset as tools (`get_customer_profile`, `list_segments`, `segment_size`, `campaign_performance`, `draft_campaign`), resources (schema docs) and a prompt template, with **read-only by default** and an explicit `ALLOW_WRITES` flag plus a human-approval pattern. Includes tests and a Claude Desktop/Claude Code config example.
**Stretch labs:**
1. Deploy it as a **remote Streamable HTTP server** on Cloud Run with OAuth (e.g. via an identity provider), the enterprise pattern.
2. Connect **three vendor MCP servers** (Klaviyo + GA4 + Shopify Dev) in one client and run a cross-tool question: "Which products with falling GA4 conversion are in our top Klaviyo flows?"
3. Write an **MCP security review** of your own server against the OWASP-style MCP risks (prompt/context injection, tool poisoning, over-broad scopes, confused deputy, token passthrough).

**Top 10 Q&A**
1. **What is MCP?** An open protocol (JSON-RPC based) that standardises how AI applications connect to external tools, data and prompts: "USB-C for AI integrations".
2. **Hosts, clients, servers?** The host is the AI app (Claude, Cursor). It runs a client per connection to a server that exposes capabilities.
3. **Tools vs resources vs prompts?** Tools are model-invoked actions/functions. Resources are readable context/data. Prompts are user-selected templates.
4. **Transports?** stdio (local process) and Streamable HTTP (remote). Legacy HTTP+SSE is deprecated.
5. **What changed in 2026-07-28?** A stateless core (no session needed, so servers scale behind plain load balancers or serverless), Multi Round-Trip Requests, header-based routing, cacheable list results, auth hardening and a formal extensions/deprecation policy.
6. **How is a remote server secured?** OAuth 2.1-style authorisation with PKCE, the server acting as a protected resource, scoped tokens, issuer validation, no token passthrough, least privilege, audit logging.
7. **MCP vs a REST API?** APIs serve deterministic system-to-system integration. MCP exposes capabilities to *agents* for flexible, cross-tool, natural-language workflows. MCP servers usually wrap APIs.
8. **Biggest risks?** Prompt injection through tool results, malicious/poisoned tool descriptions, over-permissioned write tools, and data exfiltration across servers. Mitigate with read-only defaults, human confirmation for writes, allow-lists and output filtering.
9. **How do you design good tools?** Few, well-named, task-shaped tools (not 1:1 API mirrors), clear descriptions, typed schemas, paginated/summarised outputs, helpful errors.
10. **A martech example?** Attentive's MCP: AI assistants report on campaigns, build segments and draft journeys over OAuth, read-only by default, with human review before live sends.

## B. LLM fundamentals & APIs (Claude, GPT, Gemini, open models)
**Lab:** `demos/llm-api-bakeoff/`: one task ("write 3 SMS variants under 160 chars for segment X, return JSON") run against Anthropic, OpenAI and Gemini APIs with structured outputs; compare quality, latency, cost per 1k runs; include prompt caching and batch API notes.
**Top 10 Q&A**
1. **What's a token?** A sub-word unit. Pricing, context limits and latency are all measured in tokens.
2. **Context window?** The maximum tokens (input + output) the model can attend to per request.
3. **Temperature?** Sampling randomness: low for deterministic extraction, higher for creative copy.
4. **System prompt vs user prompt?** The system prompt sets role, rules and context. User messages carry the task.
5. **Tool/function calling?** The model emits structured calls, your code executes them and returns results, and the model continues.
6. **Structured outputs?** Constraining responses to a JSON schema for reliable integration.
7. **Prompt caching?** Reusing a cached prompt prefix to cut cost and latency for repeated long contexts.
8. **Batch APIs?** Asynchronous bulk processing at lower cost for non-urgent jobs (e.g. product description generation).
9. **Hallucination mitigation?** Grounding (RAG/tools), citing sources, constrained outputs, evals, human review.
10. **Choosing a model?** Task quality (by evals), cost, latency, context length, data governance, region/hosting (Bedrock, Vertex, Azure), and tool ecosystem.

## C. Prompt & context engineering
**Lab:** `prompt-library/`: versioned prompts for SA tasks (discovery summary, SOW draft, RFP answer, tracking-plan generator) with test cases.
**Top 10 Q&A**
1. **Context engineering vs prompt engineering?** Context engineering designs *everything* the model sees (instructions, retrieved docs, tool results, memory), not just wording.
2. **Few-shot prompting?** Include examples of desired input→output to steer format and style.
3. **XML/section tags?** Delimiting instructions, context and examples improves clarity (Anthropic recommends it).
4. **Chain-of-thought / extended thinking?** Letting the model reason before answering improves complex tasks.
5. **Role prompting?** Assigning a role ("you are a solutions architect…") sets tone and domain framing.
6. **Prompt chaining?** Breaking a task into sequential prompts (extract → analyse → draft).
7. **Avoiding prompt injection?** Separate trusted instructions from untrusted content, sanitise retrieved text, and limit tool permissions.
8. **Versioning prompts?** Treat prompts as code: Git, tests, changelogs.
9. **Long-context tips?** Put documents first, the question last; ask for quotes before conclusions.
10. **Skills/instruction files?** Packaged instructions and scripts (e.g. Claude Agent Skills, CLAUDE.md, Cursor rules) that load only when relevant.

## D. Retrieval-augmented generation (RAG) & vector search
**Lab:** `demos/rag-product-assistant/`: embed the demo catalogue + help-centre FAQs → vector store (pgvector, or the Chroma/Qdrant local free options) → hybrid search (BM25 + vectors) → answer with citations; expose search as an MCP tool; evaluate retrieval with a labelled question set.
**Top 10 Q&A**
1. **What is RAG?** Retrieve relevant documents at query time and give them to the LLM so answers are grounded and current.
2. **Embeddings?** Numeric vectors capturing semantic meaning; similar texts sit close together.
3. **Chunking?** Splitting documents into passages; size and overlap affect retrieval quality.
4. **Vector database options?** pgvector, Pinecone, Weaviate, Qdrant, Elasticsearch/OpenSearch, Databricks Vector Search, BigQuery vector search.
5. **Hybrid search?** Combining keyword (BM25) and vector similarity for better recall, especially on SKUs and names.
6. **Re-ranking?** A second model reorders retrieved results for relevance.
7. **How do you evaluate RAG?** Retrieval metrics (recall@k, MRR) plus answer metrics (faithfulness, relevance), with a golden dataset.
8. **RAG vs fine-tuning?** RAG suits knowledge that changes and needs citations. Fine-tuning suits style/format/behaviour.
9. **Access control in RAG?** Filter retrieval by user permissions (document-level ACL metadata).
10. **Commerce use case?** Conversational product discovery, support deflection, and grounded product copy.

## E. AI agents & orchestration frameworks
**Lab:** `demos/campaign-analyst-agent/`: an agent (Claude Agent SDK or OpenAI Agents SDK; LangGraph alternative) that uses the martech MCP server + a web search tool to: pull campaign performance → spot anomalies → draft a recommendation → **pause for human approval** → write a summary to Slack. Includes tracing and a cost log.
**Top 10 Q&A**
1. **What is an AI agent?** An LLM running in a loop that plans, calls tools, observes results and iterates toward a goal.
2. **Workflow vs agent?** Workflows follow predefined code paths with LLM steps. Agents decide their own steps. Prefer workflows when the path is known.
3. **Common patterns?** Prompt chaining, routing, parallelisation, orchestrator-workers, evaluator-optimiser.
4. **Frameworks?** Claude Agent SDK, OpenAI Agents SDK, LangGraph, CrewAI, Google ADK, Microsoft Agent Framework / Copilot Studio, n8n (low-code).
5. **Human-in-the-loop?** Approval checkpoints before irreversible actions (sends, spend, deletes).
6. **Multi-agent systems?** Specialist agents coordinated by an orchestrator. More power, more cost and complexity.
7. **Memory?** Short-term (context) vs long-term (stored facts/vector memory) with privacy controls.
8. **Observability for agents?** Traces of each step and tool call, token cost, latency, failure modes (LangSmith, Datadog LLM Observability, Langfuse).
9. **Agent-to-agent protocols?** A2A (Agent2Agent) for agent interoperability, complementary to MCP (agent-to-tool).
10. **Where do vendor agents fit?** Agentforce, Adobe CX Enterprise agents, Optimizely agent platform and SitecoreAI Agentic Studio are domain agents. SAs design how they share data, permissions and approval with the customer's other systems.

## F. Evaluation, guardrails & LLMOps
**Lab:** Add an `evals/` folder to the LLM bake-off and the RAG demo: golden datasets, LLM-as-judge rubric, regression runs in GitHub Actions (promptfoo or a simple pytest harness).
**Top 10 Q&A**
1. **Why evals?** LLM outputs are probabilistic, so you need systematic tests to compare prompts and models and catch regressions.
2. **Types?** Code-based (exact match, schema validity), human review, LLM-as-judge with rubrics.
3. **Golden dataset?** Curated inputs with expected outputs/criteria representing real use.
4. **Guardrails?** Input/output filters (PII, toxicity, brand rules), schema validation, policy checks.
5. **Brand-safety for marketing copy?** Tone rubrics, banned claims lists, legal review steps, character limits.
6. **Cost control?** Model routing (small vs large models), caching, batching, max tokens.
7. **Latency control?** Streaming, smaller models, parallel calls, precomputation.
8. **Monitoring in production?** Quality sampling, drift in inputs, user feedback, cost dashboards.
9. **Red teaming?** Adversarial testing for jailbreaks, prompt injection and data leakage.
10. **LLMOps tools?** promptfoo, Langfuse, LangSmith, Braintrust, Weights & Biases Weave, Datadog LLM Observability.

## G. AI governance, privacy & regulation
**Lab:** `docs/ai-governance-checklist.md`: a one-page checklist for martech AI use cases (lawful basis, DPIA, transparency, human oversight, data minimisation, vendor DPAs, model cards).
**Top 10 Q&A**
1. **EU AI Act basics?** A risk-based regulation (prohibited / high-risk / limited / minimal) with obligations phased in from 2025 to 2027. General-purpose AI model obligations started August 2025.
2. **Is marketing personalisation high-risk?** Generally not, but transparency duties apply (e.g. disclosing AI-generated content, chatbots), and GDPR still governs profiling.
3. **GDPR Article 22?** Restrictions on solely automated decisions with legal or similarly significant effects.
4. **DPIA?** A Data Protection Impact Assessment, required for high-risk processing such as large-scale profiling.
5. **ISO/IEC 42001?** The AI management system standard, used for organisational AI governance certification.
6. **Data residency for LLMs?** Use regional hosting (Bedrock, Vertex, Azure regions, vendor EU options) and check sub-processors.
7. **Training on customer data?** Check vendor terms. Enterprise tiers typically exclude training by default.
8. **UK position?** A pro-innovation, regulator-led approach; ICO guidance on AI and data protection applies.
9. **Content provenance?** C2PA/Content Credentials (e.g. Adobe Firefly) to label AI-generated media.
10. **SA's role?** Bake governance into architecture: consent-aware data flows, scoped agent permissions, audit logs, human approval gates.

## H. Low-code automation & agent builders
**Lab:** Rebuild the abandoned-basket alerting in **n8n** (self-hosted Docker) with an AI agent node and an MCP client node; compare with **Zapier** and **Microsoft Copilot Studio**.
**Top 10 Q&A**
1. **What is n8n?** A fair-code workflow automation tool (self-hostable) with AI agent nodes and MCP support.
2. **n8n vs Zapier vs Make?** n8n is self-hostable and developer-friendly. Zapier is the easiest SaaS with the most apps. Make offers visual complex scenarios at lower cost.
3. **Copilot Studio?** Microsoft's low-code agent builder integrated with M365, Dataverse, connectors and MCP.
4. **Agentforce Builder?** Salesforce's tooling to configure agents with topics, actions and guardrails.
5. **When low-code vs code?** Low-code for speed and citizen developers. Code for complex logic, testing and scale.
6. **Webhooks in low-code?** Trigger nodes receive webhooks. Verify signatures where supported.
7. **Error handling?** Retry policies, error workflows, dead-letter alerts.
8. **Security?** Credential vaults, least privilege, self-hosting for data control.
9. **AI nodes risk?** Non-determinism, so add validation and human approval steps.
10. **SA value?** Rapid PoCs that show integration value before committing engineering effort.

## I. Agentic commerce (2026's hottest SA topic)
**Lab:** Write a position paper + diagram: "Preparing a retailer for AI shopping agents": product data quality (feeds, schema.org), Shopify/commerce MCP servers, agent checkout protocols, fraud/bot management (CHEQ-style), measurement of agent-driven traffic (Contentsquare and GA4 LLM traffic), brand visibility in AI answers (Adobe Brand Visibility / LLM Optimizer, Optimizely GEO agents).
**Top 10 Q&A**
1. **What is agentic commerce?** AI agents discovering, comparing and buying products on a user's behalf.
2. **Why does product data matter more?** Agents rely on structured, complete, accurate catalogue data (feeds, schema.org markup).
3. **How do agents transact?** Via commerce MCP servers/APIs and emerging agent checkout/payment protocols with delegated, scoped payment credentials.
4. **What is GEO/AEO?** Generative/answer engine optimisation: improving brand visibility in AI assistant answers.
5. **Measurement challenges?** Agent traffic may not run JS tags, so you need server-side and log-based measurement and referral identification.
6. **Fraud and bots?** Distinguish good agents from bad bots (verified agent identities, bot management).
7. **Consent and identity?** Agents act for users, so authentication, delegated authorisation and consent records matter.
8. **Merchant controls?** Policies on which agents can buy, price/promotion eligibility, rate limits.
9. **Impact on CDPs?** New event sources (agent sessions) and identity edges (agent ↔ user).
10. **SA opportunity?** Readiness assessments spanning catalogue, APIs/MCP, security, measurement and content.

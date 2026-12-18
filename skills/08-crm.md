# 08 · CRM

**CV line:** Salesforce Core Clouds, HubSpot, Microsoft Dynamics 365, SugarCRM, Creatio, Insightly

## How a Solutions Architect talks about this category
- **Object model:** Leads/Contacts/Accounts/Opportunities/Cases (and custom objects): the language every CRM shares.
- **Integration patterns:** real-time API (REST/webhooks/platform events), batch sync, middleware/iPaaS (MuleSoft, Boomi, Workato, Zapier, n8n), CDC (change data capture).
- **System of record:** decide who owns which field (CRM vs ERP vs CDP vs marketing platform).
- **AI agents in CRM:** Salesforce Agentforce, HubSpot Breeze, Dynamics Copilot. All three now expose MCP servers.

| CRM | Free hands-on route | Priority |
|---|---|---|
| Salesforce | **Free Developer Edition** + Trailhead | ★★★ |
| HubSpot | **Free CRM + free developer test accounts** | ★★★ |
| Dynamics 365 | 30-day trials; Power Platform developer plan (free) | ★★ |
| SugarCRM | Trial | ★ |
| Creatio | Free trial | ★ |
| Insightly | Free plan (limited) | ★ |

## Category lab: "Lead-to-revenue loop with an MCP agent"
1. **Website form → CRM:** the demo site's newsletter/lead form posts to HubSpot (Forms API) and to Salesforce (Web-to-Lead or REST).
2. **Enrichment + routing:** a small serverless function scores the lead (rules), sets owner, posts to Slack.
3. **Close the loop:** opportunity Closed Won → offline conversion upload to Google Ads/Meta (reuse your conversion labs).
4. **Agentic:** connect **HubSpot's official MCP server** and/or **Salesforce hosted MCP servers** to Claude; demo "summarise open deals over £10k and draft follow-ups", read-only first, human-approved writes.
- **GitHub demo:** `demos/lead-to-revenue-loop/`: sequence diagram, function code, MCP config (no secrets), demo script.

---

## Salesforce Core Clouds (Sales, Service, Platform, Marketing)
**Refresh:** Standard objects, custom objects/fields, profiles & permission sets, sharing rules, record types, page layouts/Lightning App Builder, **Flow** (automation; Process Builder/Workflow retired), Apex triggers basics, Platform Events & Change Data Capture, REST/Bulk/Composite APIs, Connected Apps → External Client Apps (OAuth), Service Cloud (cases, omni-channel, knowledge), Marketing Cloud Engagement vs Marketing Cloud Next/Growth, **Agentforce** and Data 360, hosted MCP servers.
**Lab:** Developer Edition: build a "Product Interest" custom object, a record-triggered Flow (create task + Slack/email), and a Platform Event published from an external script; complete the Agentforce Trailhead.
**GitHub demo:** `salesforce-dx-lead-routing`: SFDX project (metadata in Git), Flow screenshots, Platform Event demo.

**Top 10 Q&A**
1. **Profiles vs permission sets?** Profiles give baseline access (one per user). Permission sets grant extra access additively; best practice is minimal profiles plus permission sets/groups.
2. **Sharing model?** Org-wide defaults → role hierarchy → sharing rules → manual/team sharing control record visibility.
3. **What is Flow?** Salesforce's declarative automation tool (record-triggered, screen, scheduled, autolaunched flows), replacing Workflow Rules and Process Builder.
4. **When do you use Apex?** For complex logic, bulk processing or integrations Flow can't handle cleanly.
5. **Platform Events vs CDC?** Platform Events are custom publish/subscribe messages. CDC automatically publishes record changes.
6. **Which API for bulk loads?** Bulk API 2.0 for large volumes, Composite API to reduce round trips.
7. **Governor limits?** Multi-tenant limits (SOQL queries, DML statements, CPU time) that shape design.
8. **What is Agentforce?** Salesforce's AI agent platform (topics, actions, Atlas reasoning, grounded in CRM/Data 360 data, with the Einstein Trust Layer).
9. **Marketing Cloud options?** Marketing Cloud Engagement (ExactTarget heritage) vs newer Marketing Cloud on core (Next/Growth/Advanced editions) built on Data 360.
10. **Salesforce MCP?** Salesforce provides hosted MCP servers that enforce per-user auth and the platform security model (FLS, sharing).

## HubSpot
**Refresh:** Hubs (Marketing, Sales, Service, Content, Operations, Commerce), CRM objects + custom objects, properties, associations, workflows, lists/segments, lifecycle stages, Operations Hub (data sync, custom-coded actions), private apps & OAuth apps, CRM APIs v3, webhooks, Breeze AI agents, **official MCP servers** (GA).
**Lab:** Free developer test account; create custom properties via API, a workflow (lead nurturing), a private app token; connect the HubSpot MCP server to Claude.
**GitHub demo:** Part of `lead-to-revenue-loop`.

**Top 10 Q&A**
1. **HubSpot's CRM data model?** Objects (contacts, companies, deals, tickets, custom) with properties and associations.
2. **Lifecycle stage vs lead status?** Lifecycle is the macro funnel (subscriber → customer). Lead status is sales working state.
3. **Workflows?** Visual automation triggered by enrolment criteria, with actions (emails, property sets, webhooks, custom code).
4. **Private apps vs OAuth apps?** Private apps use a static token for one account. Public OAuth apps serve many accounts (marketplace).
5. **What is Operations Hub?** Data sync, data quality automation, programmable automation (custom-coded workflow actions) and datasets.
6. **API rate limits?** Per-app burst and daily limits by tier.
7. **Webhooks?** App-level subscriptions to object changes.
8. **What is Breeze?** HubSpot's AI layer: Copilot, agents (prospecting, customer, content) and intelligence enrichment.
9. **HubSpot MCP server?** An official GA server with OAuth, letting AI clients read and write CRM records within user permissions.
10. **When is HubSpot better than Salesforce?** SMB/mid-market wanting faster time-to-value, an all-in-one marketing+CRM suite and lower admin overhead.

## Microsoft Dynamics 365
**Refresh:** Dynamics 365 Sales, Customer Service, Customer Insights (Data + Journeys, formerly Marketing), **Dataverse** (data platform), model-driven apps, Power Automate, Power Apps, Power Pages, Web API (OData), plug-ins, Copilot in Dynamics, Microsoft Copilot Studio agents (MCP support), Azure integration.
**Lab:** Power Platform developer plan: create a Dataverse table, model-driven app, Power Automate flow on record create, and query via the Web API.
**GitHub demo:** `dataverse-webapi-demo.md`.

**Top 10 Q&A**
1. **What is Dataverse?** The underlying data platform for Dynamics 365 and Power Platform (tables, relationships, security, business logic).
2. **Model-driven vs canvas apps?** Model-driven are data-first, generated from Dataverse metadata. Canvas apps are pixel-designed.
3. **Customer Insights?** Microsoft's CDP (Data) plus real-time journeys (Journeys, formerly Dynamics 365 Marketing).
4. **Automation options?** Power Automate flows, business rules, classic workflows, plug-ins (C#).
5. **Web API?** OData v4 RESTful endpoint for CRUD on Dataverse.
6. **Security model?** Business units, security roles, teams, field-level security, hierarchy security.
7. **Copilot Studio?** Low-code agent builder that can call Dataverse, connectors and MCP servers.
8. **Integration?** Dual-write with Finance & Operations, Azure Service Bus, Logic Apps, Power Platform connectors.
9. **Licensing?** Per-user per-app with base/attach licences; Dataverse capacity add-ons.
10. **When does Dynamics win?** Microsoft-centric enterprises (M365, Azure, Teams) wanting tight integration and Power Platform extensibility.

## SugarCRM
**Refresh:** Sugar Sell/Serve/Market, Sugar Platform (customisable, on-prem or cloud), Studio/Module Builder, REST API v11, SugarBPM, SugarPredict (AI), mid-market positioning.
**Lab:** Trial; create a custom module and call the REST API (OAuth2 password grant) to create records.
**GitHub demo:** Short API note in the CRM comparison matrix.

**Top 10 Q&A**
1. **SugarCRM's differentiator?** Highly customisable, with deployment flexibility (cloud or on-prem) for mid-market.
2. **Products?** Sell (sales), Serve (service), Market (marketing automation).
3. **SugarBPM?** Built-in business process management for workflows/approvals.
4. **APIs?** REST v11 with OAuth2 tokens.
5. **Customisation tools?** Studio (fields/layouts), Module Builder (custom modules), code-level extensions.
6. **SugarPredict?** AI predictions for lead/opportunity scoring using external data.
7. **Who buys it?** Mid-market manufacturing, distribution, financial services.
8. **On-prem relevance?** Data sovereignty requirements.
9. **Integration patterns?** REST API, logic hooks, middleware.
10. **Competitors?** Salesforce, Dynamics, HubSpot, Zoho.

## Creatio
**Refresh:** No-code platform + CRM (Sales, Marketing, Service), BPM heritage (formerly bpm'online), process designer (BPMN), no-code app studio, AI agents ("Creatio.ai"), OData/REST integration.
**Lab:** Free trial; design a lead qualification BPMN process and expose an entity via OData.
**GitHub demo:** Process screenshot in the CRM matrix.

**Top 10 Q&A**
1. **What is Creatio?** A no-code platform for workflow automation and CRM, formerly bpm'online.
2. **Core strength?** Process automation using BPMN-based visual designers.
3. **AI?** Creatio.ai: agentic, generative and predictive capabilities in no-code apps.
4. **Integration?** OData 4 / REST APIs, webhooks, marketplace connectors.
5. **Customer profile?** Mid-to-large enterprises in financial services, manufacturing, public sector.
6. **No-code governance?** Role-based access and deployment packages across environments.
7. **Deployment?** Cloud or on-prem.
8. **How is it priced?** Per-user platform plus product modules.
9. **vs Salesforce?** Lower cost, process-first, with a smaller ecosystem.
10. **When to propose?** Process-heavy CRM needs with limited dev resources.

## Insightly
**Refresh:** SMB CRM + Marketing + Service + AppConnect (integration), projects linked to opportunities, REST API v3.1, workflow automation. Check current ownership and packaging before interviews.
**Lab:** Free plan; create contacts/opportunities via REST API with API key (basic auth).
**GitHub demo:** CRM matrix note.

**Top 10 Q&A**
1. **Insightly's niche?** SMB CRM with built-in project management after the sale.
2. **Products?** Insightly CRM, Marketing, Service, AppConnect.
3. **API auth?** API key via HTTP basic auth.
4. **Projects feature?** Convert won opportunities into delivery projects.
5. **AppConnect?** Built-in iPaaS for no-code integrations.
6. **Automation?** Workflow rules and automation by tier.
7. **Typical users?** Small professional services firms and agencies.
8. **Limits?** Record and storage caps on lower tiers.
9. **Competitors?** Pipedrive, Zoho CRM, HubSpot Starter, monday CRM.
10. **When to recommend?** Small teams needing CRM + project delivery in one cheap tool.

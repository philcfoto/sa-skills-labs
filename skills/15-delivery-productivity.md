# 15 · Delivery & Productivity

**CV line:** PRINCE2, Agile, Scrum, Waterfall; Jira, Adobe Workfront, Confluence, Monday.com, ClickUp, Trello, Airtable; Microsoft 365, Copilot, Teams, Slack

## How a Solutions Architect talks about this category
SAs bridge **sales → delivery**. The relevant skills are discovery facilitation, requirements → SOW, estimation, RAID logs (risks, assumptions, issues, dependencies), handover to delivery, and choosing a delivery methodology that fits the customer.

## Category lab: "Discovery-to-SOW kit"
A reusable, public kit built from your Attentive SOW experience (fully anonymised):
- Discovery question bank (business, data, tech, security, success metrics)
- Requirements template (business → functional → non-functional)
- **SOW template** (problem, solution, scope/out-of-scope, assumptions, deliverables, timeline, roles, cost model, acceptance)
- RAID log in **Airtable** or **Jira**; a **Confluence-style** solution design page
- An AI assist: a prompt (or Claude Skill) that turns discovery notes into a draft SOW, with a human-review checklist
- **GitHub demo:** `sa-discovery-to-sow-kit/`, with a high signal-to-effort ratio and directly relevant to SA interviews.

---

## PRINCE2
**Top 10 Q&A**
1. **What is PRINCE2?** A process-based project management method built on 7 principles, 7 practices (formerly themes) and 7 processes. PRINCE2 7th edition (2023) added a people focus.
2. **Seven principles?** Ensure continued business justification, learn from experience, define roles/responsibilities/relationships, manage by stages, manage by exception, focus on products, tailor to suit the project.
3. **Manage by exception?** Tolerances (time, cost, scope, quality, risk, benefits) are delegated; breaches escalate.
4. **Project Board roles?** Executive, Senior User, Senior Supplier.
5. **Business case?** Maintained throughout to confirm continued justification.
6. **Product-based planning?** Plan from deliverables (product breakdown, descriptions, flow diagrams).
7. **Stages?** Management stages with stage boundaries for go/no-go decisions.
8. **PRINCE2 Agile?** Combines PRINCE2 governance with agile delivery.
9. **Where it fits martech?** Large enterprise/public-sector implementations needing governance.
10. **Your angle?** Practitioner-certified, so you understand governance demands when scoping SOWs.

## Agile
**Top 10 Q&A**
1. **Agile Manifesto values?** Individuals and interactions, working software, customer collaboration, responding to change.
2. **Agile vs Scrum?** Agile is the philosophy. Scrum is one framework implementing it.
3. **Kanban?** Visualise work, limit WIP, manage flow.
4. **User stories?** "As a… I want… so that…" with acceptance criteria.
5. **MVP?** The smallest release that validates value and learning.
6. **Estimation?** Story points, t-shirt sizing, or no-estimates with throughput.
7. **Scaling frameworks?** SAFe, LeSS, Spotify model (cautionary).
8. **Definition of Done?** Shared quality criteria for completion.
9. **Agile SOWs?** Capacity-based or phased fixed-scope with change control.
10. **Agile in martech?** Iterative tagging/personalisation roll-outs, test-and-learn programmes.

## Scrum
**Top 10 Q&A**
1. **Roles (accountabilities)?** Product Owner, Scrum Master, Developers.
2. **Events?** Sprint, Sprint Planning, Daily Scrum, Sprint Review, Sprint Retrospective.
3. **Artefacts?** Product Backlog, Sprint Backlog, Increment (with commitments: Product Goal, Sprint Goal, DoD).
4. **Sprint length?** Up to one month, commonly 2 weeks.
5. **Backlog refinement?** Ongoing activity to clarify and estimate items.
6. **Velocity?** Completed points per sprint, used for forecasting, not performance.
7. **Scrum Master's role?** Coach, remove impediments, protect the process.
8. **Product Owner's role?** Maximise value, own and order the backlog.
9. **Common anti-patterns?** Mini-waterfalls, skipped retros, PO as proxy, changing sprint scope constantly.
10. **SA interaction?** Feed solution design into backlog epics; attend reviews for customer alignment.

## Waterfall
**Top 10 Q&A**
1. **What is Waterfall?** Sequential phases: requirements → design → build → test → deploy.
2. **When appropriate?** Fixed requirements, regulatory constraints, hardware/contract-heavy projects.
3. **Pros?** Predictability, documentation, clear milestones.
4. **Cons?** Late feedback and costly change.
5. **Fixed-price SOWs?** Often waterfall-shaped with change requests.
6. **Gate reviews?** Phase sign-offs.
7. **Hybrid models?** Waterfall governance with agile build sprints.
8. **Requirements traceability?** A matrix linking requirements → design → tests.
9. **Testing phases?** SIT, UAT, performance, security.
10. **SA tip?** Make assumptions and out-of-scope explicit to protect both sides.

## Jira
**Top 10 Q&A**
1. **What is Jira?** Atlassian's work tracking tool for software, service and business teams.
2. **Issue types?** Epic, story, task, bug, sub-task (customisable).
3. **Scrum vs Kanban boards?** Sprints with backlog vs continuous flow.
4. **JQL?** Jira Query Language for filtering (`project = SA AND status != Done`).
5. **Workflows?** Statuses and transitions with conditions/validators/post-functions.
6. **Automation rules?** No-code triggers/conditions/actions.
7. **Jira Service Management?** ITSM/ESM (and absorbing Opsgenie's alerting/on-call).
8. **Dashboards & reports?** Burndown, velocity, cumulative flow.
9. **Integrations?** GitHub/Bitbucket dev panel, Slack/Teams, Confluence.
10. **Atlassian AI (Rovo)?** Search, chat and agents across Jira/Confluence, with an Atlassian MCP server.

## Adobe Workfront
**Top 10 Q&A**
1. **What is Workfront?** Adobe's enterprise work management for marketing operations.
2. **Core objects?** Portfolios, programs, projects, tasks, issues, documents.
3. **Proofing?** Review and approval workflows for creative assets.
4. **Workfront Fusion?** Low-code integration/automation (Make-based).
5. **Planning?** Workfront Planning for campaign and content calendars.
6. **Resource management?** Capacity and utilisation planning.
7. **Integration with AEM Assets?** Asset handoff and metadata sync in the content supply chain.
8. **Reporting?** Custom reports and dashboards on work data.
9. **Who uses it?** Enterprise marketing ops and creative services teams.
10. **CX Enterprise context?** Part of Adobe's content supply chain pillar alongside GenStudio.

## Confluence
**Top 10 Q&A**
1. **What is Confluence?** Atlassian's team wiki and documentation tool.
2. **Spaces and pages?** Spaces group pages by team/project.
3. **Templates?** Solution design, meeting notes, requirements, decision logs.
4. **Jira integration?** Embed issues, create from text, roadmaps.
5. **Whiteboards & databases?** Visual collaboration and structured content.
6. **Permissions?** Space and page restrictions.
7. **Macros?** Dynamic content (status, Jira filters, page trees).
8. **Versioning?** Page history and compare.
9. **SA use?** Solution design docs, architecture decision records, handover packs.
10. **Rovo AI?** Summaries, Q&A and agents across content.

## Monday.com
**Top 10 Q&A**
1. **What is monday.com?** A Work OS for flexible boards, workflows and dashboards.
2. **Boards, items, columns?** The core data model, like configurable tables.
3. **Automations?** "When status changes, notify someone" style recipes.
4. **Integrations?** Slack, Gmail, Jira, HubSpot, etc.
5. **Products?** Work management, CRM, dev, service.
6. **Dashboards?** Cross-board widgets for portfolio views.
7. **API?** GraphQL API.
8. **Who uses it?** SMB and mid-market cross-functional teams.
9. **AI features?** monday AI for summaries, formula building and agents.
10. **vs Jira?** More accessible for non-technical teams; Jira is deeper for software delivery.

## ClickUp
**Top 10 Q&A**
1. **What is ClickUp?** An all-in-one productivity platform (tasks, docs, goals, chat).
2. **Hierarchy?** Workspace → Space → Folder → List → Task → Subtask.
3. **Views?** List, board, Gantt, calendar, timeline, table.
4. **Custom fields and statuses?** Per-list configuration.
5. **Automations?** Rule-based triggers.
6. **Docs?** Wiki-style docs linked to tasks.
7. **API?** REST API and webhooks.
8. **ClickUp Brain?** AI assistant across tasks and docs.
9. **Who uses it?** Agencies, startups, SMB.
10. **Watch-outs?** Feature sprawl needs governance.

## Trello
**Top 10 Q&A**
1. **What is Trello?** Atlassian's simple kanban boards (boards, lists, cards).
2. **Power-Ups?** Integrations and features added to boards.
3. **Butler?** Built-in automation.
4. **Views?** Board, calendar, timeline, table (premium).
5. **Templates?** Prebuilt board templates.
6. **Who uses it?** Small teams, personal task management.
7. **API?** REST API and webhooks.
8. **Limits?** Less suited to complex dependencies/reporting.
9. **Integrations?** Slack, Jira, Google Drive.
10. **Lab use?** Track your refresher roadmap publicly.

## Airtable
**Top 10 Q&A**
1. **What is Airtable?** A spreadsheet-database hybrid with apps, automations and interfaces.
2. **Bases, tables, fields, records?** The relational data model.
3. **Linked records?** Relationships between tables.
4. **Interfaces?** Custom app-like UIs over data.
5. **Automations?** Triggers and actions, including scripts.
6. **API?** REST API with personal access tokens.
7. **Use cases?** Content calendars, campaign trackers, RAID logs, lightweight CRMs.
8. **Airtable AI / Omni?** AI fields and app building.
9. **Limits?** Record limits per base by plan.
10. **SA value?** Quick structured PoCs and stakeholder-friendly trackers.

## Microsoft 365
**Top 10 Q&A**
1. **Core apps?** Outlook, Word, Excel, PowerPoint, Teams, SharePoint, OneDrive.
2. **SharePoint's role?** Intranet, document management and permissions backbone.
3. **Microsoft Graph?** A unified API across M365 data.
4. **Power Platform link?** Power Automate, Power Apps, Power BI extend M365.
5. **Security/compliance?** Purview (DLP, sensitivity labels, retention), Entra ID.
6. **Excel power features?** Power Query, Power Pivot, dynamic arrays, LAMBDA.
7. **Loop?** Collaborative components across apps.
8. **Licensing tiers?** Business vs Enterprise (E3/E5) and Copilot add-on.
9. **Teams as a platform?** Apps, bots, meeting extensions.
10. **SA relevance?** Many martech integrations land in Teams, SharePoint or Excel workflows.

## Microsoft Copilot (M365 Copilot & Copilot Studio)
**Top 10 Q&A**
1. **What is Microsoft 365 Copilot?** An AI assistant grounded in work data via Microsoft Graph across M365 apps.
2. **Copilot Chat vs M365 Copilot?** Chat is web-grounded (with work data for licensed users). M365 Copilot adds in-app and Graph grounding.
3. **Copilot Studio?** A low-code platform to build agents and extend Copilot with connectors, actions and MCP servers.
4. **Agents in M365?** Prebuilt (Researcher, Analyst) and custom agents.
5. **Data security?** It respects existing permissions, so oversharing in SharePoint becomes a risk to fix first.
6. **Adobe/Attentive link?** Vendors publish agents/MCP connectors usable from Copilot (Adobe Marketing Agent is GA in M365 Copilot).
7. **Licensing?** Per-user add-on; Copilot Studio is capacity-based.
8. **Governance?** Purview, admin controls, agent approval.
9. **Measuring value?** Copilot analytics dashboards and time-saved surveys.
10. **SA use?** Positioning vendor integrations inside the customer's Microsoft AI estate.

## Microsoft Teams
**Top 10 Q&A**
1. **Teams vs channels vs chats?** Teams are groups. Channels are topic spaces. Chats are ad hoc.
2. **Apps in Teams?** Tabs, bots, message extensions, meeting apps.
3. **Webhooks?** Workflows (Power Automate) replace Office 365 connectors for incoming messages.
4. **Adaptive Cards?** Rich interactive messages.
5. **Governance?** Naming, expiry, guest access policies.
6. **Teams Phone/Rooms?** Telephony and meeting room solutions.
7. **Recording/transcripts?** Stored in OneDrive/SharePoint; Copilot recap.
8. **Integration examples?** Monitoring alerts, CRM notifications, approvals.
9. **Bot Framework/Teams AI library?** Building conversational bots and agents.
10. **Security?** Inherits M365 compliance (eDiscovery, retention).

## Slack
**Top 10 Q&A**
1. **Slack's core?** Channels, DMs, huddles, canvases, lists.
2. **Slack Connect?** Shared channels with external organisations (customers, partners).
3. **Apps and Bolt SDK?** Build bots, slash commands and interactive workflows.
4. **Workflow Builder?** No-code automations.
5. **Enterprise Grid?** Multi-workspace enterprise architecture.
6. **Slack AI / Agentforce in Slack?** Summaries, search answers and agents (Salesforce-owned).
7. **Security?** EKM, DLP integrations, retention policies.
8. **Webhooks?** Incoming webhooks for alerts.
9. **Slack MCP server?** Official MCP access for AI agents within user permissions.
10. **SA use?** Shared customer channels for deal and implementation collaboration.

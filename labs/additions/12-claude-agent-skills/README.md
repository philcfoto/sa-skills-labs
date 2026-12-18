# Lab 12 · Claude platform: agent loop, Agent SDK, Skills, evals; portable to Bedrock and Vertex (skills 19, 20)

> Shows a campaign-analyst agent built three ways (raw Messages API loop, Claude Agent SDK, Claude Code with an Agent Skill) on the repo's ESP data, with human approval for writes and an eval set.

## The customer problem
A CRM team wants an assistant that answers "what worked last quarter?" with real numbers and drafts the next campaign, but never sends anything without a human, and runs in the cloud the company already uses.

## Architecture
```mermaid
flowchart LR
  U[CRM marketer] --> L[agent/loop.py<br/>Messages API + tools]
  L -->|tool_use| T[tools.py<br/>performance · audience · draft]
  T --> D[(ESP Lab data)]
  T -->|write tool| H{human approve?}
  L --- P[providers.py<br/>Anthropic · Bedrock · Vertex]
  SDK[agent_sdk_example.py<br/>in-process MCP tools + can_use_tool] --> T
  CC[Claude Code<br/>CLAUDE.md · .mcp.json · Skill] --> SK[skills/campaign-postmortem]
```

## What this proves
- **Claude API:** tool use (`tool_use` → `tool_result`), `is_error` results the model can recover from, **prompt caching** on the system prompt, token accounting
- **Guardrails:** human approval for write tools, tool allowlist, max-turn stop, grounded-numbers instruction
- **Claude Agent SDK:** tools as an in-process MCP server, `allowed_tools` for safe reads, `can_use_tool` approval for writes, `max_turns`
- **Agent Skills:** `skills/campaign-postmortem/` (SKILL.md + script), loaded on demand by Claude Code / claude.ai
- **Claude Code:** `CLAUDE.md` project instructions, `.mcp.json` connecting both repo MCP servers
- **Evals:** `evals/cases.jsonl` + a scorer for tool selection and refusals
- **Cloud agent platforms:** same agent on Bedrock or Vertex via `LLM_PROVIDER`; see [the platform briefing](../14-writeups/cloud-agent-platforms.md)

## Run it
```bash
cd labs/additions/12-claude-agent-skills
pytest -q tests                                   # 7 offline tests (scripted fake client)
export ANTHROPIC_API_KEY=...                      # or LLM_PROVIDER=bedrock / vertex
python -m agent.cli "Which of brand 1's campaigns drove the most revenue? Draft a follow-up email."
python -m evals.run_evals                         # tool-selection evals against the real model
python agent_sdk_example.py                       # Agent SDK version
claude                                            # Claude Code in this folder: try "write a post-mortem for brand 2"
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Safety | Writes behind approval + server-side checks; least-privilege tools; prompt-injection review of tool outputs |
| Quality | Evals in CI on every prompt/tool change; track pass rate over time |
| Cost | Prompt caching, smaller models for routing, batch API for offline scoring |
| Observability | OTel GenAI spans per model and tool call; log tool inputs/outputs without PII |
| Hosting | Claude API, Bedrock (AgentCore runtime/identity/gateway) or Vertex (Agent Engine), chosen by the customer's governance needs |

## Interview talking points
- "I built the loop by hand first so I can explain what frameworks and the Agent SDK do for you."
- "The model never gets a send tool. Drafts need a human, and the eval set checks it refuses to send."

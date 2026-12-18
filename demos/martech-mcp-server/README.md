# Martech MCP Server (demo)

A small, **runnable Model Context Protocol (MCP) server** that exposes a synthetic retail CDP and messaging platform to AI assistants (Claude, ChatGPT, Cursor, Copilot Studio). It demonstrates how vendors such as Attentive, Klaviyo, HubSpot and Salesforce design their official MCP servers, and what a Solutions Architect should check when advising on them.

> All data is synthetic. No real customers, brands or credentials.

## What it shows
| Principle | How it's implemented |
|---|---|
| Task-shaped tools | `list_segments`, `segment_size`, `campaign_performance`, `draft_campaign`, not raw CRUD |
| **Read-only by default** | `send_campaign` refuses unless the server runs with `ALLOW_WRITES=true` |
| **Human in the loop** | `draft_campaign` returns an approval token for the *human reviewer*; sending needs that token |
| Consent-aware | Audience counts only include customers consented for the channel |
| Privacy by design | Profiles never return email hashes or surnames |
| Tool annotations | `read_only_hint` / `destructive_hint` so clients can warn or auto-approve appropriately |
| Resources & prompts | `martech://data-model` resource; `weekly_performance_review` prompt template |
| Helpful errors | Unknown segment → "Use list_segments to see valid IDs" |
| Two transports | stdio (local) and Streamable HTTP (remote) |

```mermaid
flowchart LR
  U[Marketer] -->|asks| H["AI host<br/>Claude / ChatGPT / Cursor"]
  H -->|MCP client| S[martech-demo MCP server]
  S -->|read| D[(Synthetic CDP data)]
  S -->|draft only| Q[Draft queue]
  Q -->|approval token| R[Human reviewer]
  R -->|approves| H
  H -->|send_campaign + token<br/>only if ALLOW_WRITES| S
```

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # MCP Python SDK v2
pytest -q                                # 8 tests
python client_demo.py                    # launches the server over stdio and calls a tool
python server.py --http --port 8000      # remote mode: http://localhost:8000/mcp
```

### Connect to Claude Code
```bash
claude mcp add martech-demo -- python /absolute/path/to/server.py
```

### Connect to Claude Desktop (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "martech-demo": {
      "command": "python",
      "args": ["/absolute/path/to/demos/martech-mcp-server/server.py"],
      "env": { "ALLOW_WRITES": "false" }
    }
  }
}
```

### Inspect with the MCP Inspector
```bash
npx @modelcontextprotocol/inspector python server.py
```

## Demo script (3 minutes)
1. *"What segments do we have, and how many of the open-basket customers can we reach by SMS?"* → `list_segments`, `segment_size`
2. *"Which campaigns drive the most incremental revenue?"* → `campaign_performance` (shows lift vs holdout)
3. *"Draft an SMS for lapsed customers."* → `draft_campaign` flags a missing STOP opt-out and length issues
4. *"Send it."* → refused: read-only mode. **The point to make:** governance is built into the server, not left to the prompt.
5. Use the `weekly_performance_review` prompt to show reusable workflows.

## Talking points for interviews
- **MCP vs API:** APIs are for deterministic system-to-system integration. MCP exposes capabilities to agents for cross-tool, natural-language workflows. This server *wraps* data you'd normally reach via REST.
- **Security:** for remote deployment, add OAuth (authorization code + PKCE), scoped tokens, issuer validation, no token passthrough, rate limits and audit logs. Treat tool *outputs* as untrusted (prompt-injection risk).
- **Spec currency:** the current spec is MCP **2026-07-28** (stateless core). The Python SDK v2 renamed `FastMCP` → `MCPServer`.

## Next steps (stretch)
- [ ] Deploy to Cloud Run with Streamable HTTP and OAuth via an identity provider
- [ ] Replace the JSON files with BigQuery/DuckDB queries
- [ ] Add an `explain_segment_overlap` tool
- [ ] Port to TypeScript (`@modelcontextprotocol/sdk`) for the Next.js demo kit

# Lab 01 · TypeScript MCP server (skills 1, 19)

> Shows how a vendor would ship an MCP server in TypeScript, the language most MCP and SDK work now uses: typed domain model, zod-validated tool inputs, read-only by default, human approval for writes.

## The customer problem
Marketers want to ask an AI assistant "how many lapsing VIPs can we text?" without exporting data or giving the AI the keys to send campaigns. Vendors need an MCP server that is safe by design and easy for their TS-first engineering teams to maintain.

## Architecture
```mermaid
flowchart LR
  H["AI host<br/>Claude · Cursor · ChatGPT"] -->|MCP stdio / HTTP| S[McpServer<br/>registerTool + zod]
  S --> D[domain.ts<br/>typed CDP model]
  S -->|draft only| Q[Drafts + approval token]
  Q -->|token| HU[Human reviewer]
  HU -->|send_campaign + token<br/>only if ALLOW_WRITES| S
```

## What this proves
- **TypeScript:** `strict` + `noUncheckedIndexedAccess`, interfaces vs types, discriminated unions (`ApiResponse<T>`), generics, `Pick<>` for privacy-safe projections
- **zod:** tool input schemas become JSON Schema for the client *and* runtime validation (a bad `channel` never reaches the handler)
- **MCP TS SDK:** `registerTool` with annotations (`readOnlyHint`, `destructiveHint`), resources, in-memory client/server tests
- Same design principles as the Python [`demos/martech-mcp-server`](../../../demos/martech-mcp-server), so you can compare languages side by side

## Run it
```bash
cd labs/additions && npm install          # installs all Node labs (npm workspaces)
cd 01-typescript-mcp-server
npm test                                   # tsc --noEmit + 7 tests
npm start                                  # stdio server
claude mcp add martech-ts -- npx tsx $(pwd)/src/stdio.ts   # use it from Claude Code
```

## Walkthrough (2–3 min video)
1. `domain.ts`: point at `ApiResponse<T>` and why errors are returned, not thrown.
2. `server.ts`: one tool, its zod schema and annotations.
3. Run the tests: zod rejecting `channel: "fax"`; `send_campaign` blocked when read-only.
4. Connect to Claude Code and ask "how many lapsing VIPs can we SMS?"

## Production considerations
| Area | What I'd do for real |
|---|---|
| Security | Streamable HTTP + OAuth 2.1/PKCE (lab 09); per-tool scopes; audit log of tool calls |
| Privacy | Consent filter in the data layer, not the prompt; no PII in tool output |
| Scale | Stateless server behind a load balancer; cache segment counts |
| Operations | OTel spans per tool call using the GenAI semantic conventions |

## Interview talking points
- "Annotations are hints for the host; enforcement must be server-side, which is why send needs the approval token *and* a server flag."
- "zod gives me one schema for types, validation and the JSON Schema the model sees."

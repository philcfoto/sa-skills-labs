# Cloud agent platforms: Vertex AI / Gemini Enterprise and Bedrock AgentCore (skill 20)

> Companion to lab 12, whose `agent/providers.py` runs the same agent on the Claude API, Amazon Bedrock or Google Vertex AI. Product names in this space change often; verify before quoting.

## Why customers ask about these
Enterprises often want agents to run **inside the cloud they already govern**: existing IAM, VPC controls, data residency, billing commitments and audit. The SA's job is to show a vendor's tools (APIs, MCP servers) plug into whichever platform the customer chose.

## Google
- **Agent Development Kit (ADK):** open-source framework for multi-agent systems; model- and deployment-agnostic; supports **MCP** tools and the **A2A** agent-to-agent protocol.
- **Agent Engine:** managed runtime with sessions, Memory Bank (long-term memory), code execution, evaluation and IAM agent identity.
- Google has since introduced the **Gemini Enterprise Agent Platform** branding around ADK and its agent runtime, so expect customers to use either name.
- Claude models are available on Vertex AI (lab 12: `LLM_PROVIDER=vertex`).

## AWS
- **Amazon Bedrock AgentCore:** modular services for running agents in production: runtime, memory, identity, a gateway that turns APIs/Lambdas into MCP-compatible tools, browser and code-interpreter tools, and observability. Framework-agnostic (Strands, LangGraph, CrewAI, Claude Agent SDK…).
- Claude models are available on Bedrock (lab 12: `LLM_PROVIDER=bedrock`).

## Capability map
| Need | Google | AWS | Anthropic-native |
|---|---|---|---|
| Build | ADK | Strands / any framework | Claude Agent SDK |
| Run | Agent Engine / Agent Runtime | AgentCore Runtime | Your container + Agent SDK |
| Memory | Memory Bank, Sessions | AgentCore Memory | Your store |
| Tools | MCP, Apigee, connectors | AgentCore Gateway (MCP) | MCP servers |
| Identity | IAM agent identity | AgentCore Identity | OAuth on your MCP server (lab 09) |
| Observability | Cloud Trace / evaluation | AgentCore Observability (OTel) | OTel GenAI conventions (lab 06 pattern) |

## How I'd position a martech vendor's MCP server
1. Publish a remote MCP server with OAuth 2.1 + PKCE (lab 09) and task-shaped, read-only-by-default tools (lab 01).
2. Show it working from Claude Desktop/Code *and* registered as a tool in ADK and AgentCore Gateway: same server, three hosts.
3. Hand the customer's platform team the security story: scopes, audience-bound tokens, approval for write tools, audit logs.

## Sources
- Google Cloud, [Vertex AI Agent Builder](https://cloud.google.com/vertex-ai-search-and-conversation) and [Agent Builder overview](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-builder/overview)
- Google Cloud blog, [Introducing Gemini Enterprise Agent Platform](https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform)

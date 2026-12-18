"""The same analyst built on the Claude Agent SDK (the harness behind Claude Code).

The SDK runs the loop for you; you supply tools (here as an in-process MCP server), permissions and limits.
Requires the Claude Code CLI available to the SDK and ANTHROPIC_API_KEY (or Bedrock/Vertex env vars).

    pip install claude-agent-sdk
    python agent_sdk_example.py
"""
import asyncio
import json

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    TextBlock,
    create_sdk_mcp_server,
    query,
    tool,
)

from agent.tools import campaign_performance, consented_audience_size, create_campaign_draft


@tool("campaign_performance", "Top campaigns for a brand by attributed revenue", {"brand_id": int, "limit": int})
async def perf(args):
    return {"content": [{"type": "text", "text": json.dumps(campaign_performance(args["brand_id"], args.get("limit", 5)))}]}


@tool("consented_audience_size", "Consented contacts for a brand and channel", {"brand_id": int, "channel": str})
async def audience(args):
    return {"content": [{"type": "text", "text": json.dumps(consented_audience_size(args["brand_id"], args["channel"]))}]}


@tool("create_campaign_draft", "Create a campaign draft (needs approval)", {"brand_id": int, "channel": str, "subject": str, "body": str})
async def draft(args):
    return {"content": [{"type": "text", "text": json.dumps(create_campaign_draft(**args))}]}


esp = create_sdk_mcp_server("esp", tools=[perf, audience, draft])


async def approve(tool_name, tool_input, context):
    """Human-in-the-loop for anything that writes."""
    if tool_name.endswith("create_campaign_draft"):
        print(f"Approval needed for {tool_name}: {json.dumps(tool_input)[:200]}")
        if input("Approve? [y/N] ").strip().lower() != "y":
            return PermissionResultDeny(message="Rejected by reviewer")
    return PermissionResultAllow()


async def main():
    options = ClaudeAgentOptions(
        system_prompt="You are a campaign analyst. Ground numbers in tool results. Drafts only.",
        mcp_servers={"esp": esp},
        allowed_tools=["mcp__esp__campaign_performance", "mcp__esp__consented_audience_size"],  # auto-approved reads
        can_use_tool=approve,
        max_turns=8,
    )
    async for msg in query(prompt="Which of brand 1's campaigns drove the most revenue? Draft a follow-up email.", options=options):
        if isinstance(msg, AssistantMessage):
            for block in msg.content:
                if isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(msg, ResultMessage):
            print(f"\n[cost ${msg.total_cost_usd or 0:.4f}, turns {msg.num_turns}]")


if __name__ == "__main__":
    asyncio.run(main())

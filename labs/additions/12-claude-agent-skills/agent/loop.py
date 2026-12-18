"""A transparent agent loop on the Claude Messages API (no framework), so every control is visible:

  * tool use: the model asks for tools; we run them and return tool_result blocks
  * human-in-the-loop: write tools need an approve() callback to return True
  * guardrails: max turns, tool allowlist, structured errors back to the model
  * prompt caching: the long, stable system prompt is marked cacheable
  * cost visibility: token usage summed across turns
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Callable

from .tools import TOOLS, WRITE_TOOLS, run_tool

SYSTEM_PROMPT = """You are a campaign analyst for a retail CRM team.
- Ground every number in a tool result; never invent metrics.
- Before proposing a campaign, check performance and the consented audience size for the channel.
- Drafts only: you cannot send or schedule. If a draft is rejected, explain and stop.
- Be concise: lead with the answer, then 3 bullet points of evidence."""


@dataclass
class AgentResult:
    answer: str
    tool_calls: list[dict] = field(default_factory=list)
    turns: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    stopped_reason: str = ""


def run_agent(
    client,
    model: str,
    question: str,
    approve: Callable[[str, dict], bool] = lambda name, args: False,
    max_turns: int = 8,
    allowed_tools: set[str] | None = None,
) -> AgentResult:
    tools = [t for t in TOOLS if allowed_tools is None or t["name"] in allowed_tools]
    messages: list[dict] = [{"role": "user", "content": question}]
    result = AgentResult(answer="")
    for _ in range(max_turns):
        result.turns += 1
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
            tools=tools,
            messages=messages,
        )
        result.input_tokens += resp.usage.input_tokens
        result.output_tokens += resp.usage.output_tokens
        messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason != "tool_use":
            result.answer = "".join(b.text for b in resp.content if b.type == "text")
            result.stopped_reason = resp.stop_reason
            return result

        tool_results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            call = {"name": block.name, "input": block.input}
            if allowed_tools is not None and block.name not in allowed_tools:
                content, is_error = json.dumps({"error": "tool not allowed"}), True
            elif block.name in WRITE_TOOLS and not approve(block.name, block.input):
                content, is_error = json.dumps({"error": "rejected by human reviewer"}), True
                call["approved"] = False
            else:
                content = run_tool(block.name, block.input)
                is_error = '"error"' in content
                if block.name in WRITE_TOOLS:
                    call["approved"] = True
            result.tool_calls.append(call)
            tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": content, "is_error": is_error})
        messages.append({"role": "user", "content": tool_results})

    result.stopped_reason = "max_turns"
    result.answer = "Stopped: reached the maximum number of turns without a final answer."
    return result

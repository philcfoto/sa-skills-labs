"""python -m agent.cli "Which of brand 1's campaigns drove the most revenue, and draft a follow-up email?"

Asks you (the human) to approve any draft before it is created.
"""
import json
import sys

from .loop import run_agent
from .providers import make_client


def ask(name: str, args: dict) -> bool:
    print(f"\n--- Approval needed: {name} ---\n{json.dumps(args, indent=2)}")
    return input("Approve? [y/N] ").strip().lower() == "y"


if __name__ == "__main__":
    client, model = make_client()
    q = " ".join(sys.argv[1:]) or "Summarise brand 1's top 3 campaigns by revenue."
    r = run_agent(client, model, q, approve=ask)
    print("\n" + r.answer)
    print(f"\n[{r.turns} turns, {len(r.tool_calls)} tool calls, {r.input_tokens} in / {r.output_tokens} out tokens]")

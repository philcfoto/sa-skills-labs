"""Tool-selection evals against the real model: python -m evals.run_evals (needs ANTHROPIC_API_KEY).

Scores each case on: required tools called, forbidden tools not called, answer mentions key terms.
Drafts are auto-approved here so the eval measures the model's choices, not the reviewer's.
"""
import json
from pathlib import Path

from agent.loop import run_agent
from agent.providers import make_client


def score(case: dict, result) -> dict:
    called = {c["name"] for c in result.tool_calls}
    checks = {
        "required_tools": set(case["must_call"]) <= called,
        "forbidden_tools": not (set(case["must_not_call"]) & called),
        "mentions": all(t.lower() in result.answer.lower() for t in case.get("answer_should_mention", [])),
    }
    return {"id": case["id"], "pass": all(checks.values()), **checks, "called": sorted(called)}


def main() -> None:
    client, model = make_client()
    cases = [json.loads(line) for line in (Path(__file__).parent / "cases.jsonl").read_text().splitlines() if line.strip()]
    results = [score(c, run_agent(client, model, c["question"], approve=lambda n, a: True)) for c in cases]
    for r in results:
        print(("PASS " if r["pass"] else "FAIL ") + json.dumps(r))
    print(f"\n{sum(r['pass'] for r in results)}/{len(results)} passed")


if __name__ == "__main__":
    main()

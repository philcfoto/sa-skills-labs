"""Offline tests: a scripted fake stands in for the Claude client, so the loop's controls can be
tested deterministically and for free. (The real model is exercised by evals/run_evals.py.)"""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from agent.loop import SYSTEM_PROMPT, run_agent  # noqa: E402
from agent.tools import DRAFTS, TOOLS, campaign_performance, consented_audience_size, run_tool  # noqa: E402
from evals.run_evals import score  # noqa: E402


def text(t):
    return NS(type="text", text=t)


def tool_use(i, name, args):
    return NS(type="tool_use", id=f"tu_{i}", name=name, input=args)


def reply(content, stop):
    return NS(content=content, stop_reason=stop, usage=NS(input_tokens=100, output_tokens=20))


class FakeClient:
    def __init__(self, script):
        self.script = list(script)
        self.requests = []
        self.messages = self

    def create(self, **kw):
        self.requests.append(json.loads(json.dumps(kw, default=lambda o: o.__dict__)))
        return self.script.pop(0)


def test_tools_return_grounded_numbers():
    perf = campaign_performance(1, limit=3)
    assert len(perf["campaigns"]) == 3
    assert perf["campaigns"][0]["attributed_revenue_gbp"] >= perf["campaigns"][-1]["attributed_revenue_gbp"]
    aud = consented_audience_size(1, "sms")
    assert 0 < aud["consented"] <= aud["contacts"]
    assert "error" in campaign_performance(99)  # helpful error, not an exception
    assert "bad arguments" in run_tool("campaign_performance", {"brand": 1})


def test_loop_runs_tools_and_returns_answer_with_usage():
    client = FakeClient([
        reply([text("Checking."), tool_use(1, "campaign_performance", {"brand_id": 1, "limit": 3})], "tool_use"),
        reply([text("Loyalty Update Nov drove the most attributed revenue.")], "end_turn"),
    ])
    r = run_agent(client, "test-model", "Best campaign for brand 1?")
    assert r.answer.startswith("Loyalty") and r.turns == 2 and r.input_tokens == 200
    second = client.requests[1]["messages"][-1]["content"][0]
    assert second["type"] == "tool_result" and second["tool_use_id"] == "tu_1" and "campaigns" in second["content"]
    assert client.requests[0]["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert client.requests[0]["system"][0]["text"] == SYSTEM_PROMPT


def test_write_tools_need_human_approval():
    draft = {"brand_id": 1, "channel": "email", "subject": "We miss you", "body": "Come back for 10% off"}
    rejected = FakeClient([reply([tool_use(1, "create_campaign_draft", draft)], "tool_use"), reply([text("The reviewer rejected the draft.")], "end_turn")])
    n = len(DRAFTS)
    r = run_agent(rejected, "m", "Draft a win-back email", approve=lambda name, args: False)
    assert len(DRAFTS) == n and r.tool_calls[0]["approved"] is False
    assert rejected.requests[1]["messages"][-1]["content"][0]["is_error"] is True

    approved = FakeClient([reply([tool_use(1, "create_campaign_draft", draft)], "tool_use"), reply([text("Draft created.")], "end_turn")])
    run_agent(approved, "m", "Draft a win-back email", approve=lambda name, args: True)
    assert len(DRAFTS) == n + 1


def test_allowlist_and_max_turns_guardrails():
    looping = FakeClient([reply([tool_use(i, "campaign_performance", {"brand_id": 1})], "tool_use") for i in range(3)])
    r = run_agent(looping, "m", "loop forever", max_turns=3)
    assert r.stopped_reason == "max_turns"
    read_only = FakeClient([reply([tool_use(1, "create_campaign_draft", {})], "tool_use"), reply([text("ok")], "end_turn")])
    r = run_agent(read_only, "m", "q", allowed_tools={"campaign_performance"}, approve=lambda *a: True)
    assert [t["name"] for t in read_only.requests[0]["tools"]] == ["campaign_performance"]
    assert "not allowed" in read_only.requests[1]["messages"][-1]["content"][0]["content"]


def test_tool_schemas_are_valid_json_schema():
    from jsonschema import Draft202012Validator

    for t in TOOLS:
        Draft202012Validator.check_schema(t["input_schema"])
        assert len(t["description"]) > 20


def test_eval_scorer():
    r = NS(tool_calls=[{"name": "campaign_performance"}], answer="Here is the draft plan")
    assert score({"id": "x", "must_call": ["campaign_performance"], "must_not_call": ["create_campaign_draft"], "answer_should_mention": ["draft"]}, r)["pass"]


def test_skill_has_frontmatter_and_script_runs():
    md = (LAB / "skills/campaign-postmortem/SKILL.md").read_text()
    assert md.startswith("---\nname: campaign-postmortem\ndescription: ")
    out = subprocess.run([sys.executable, str(LAB / "skills/campaign-postmortem/scripts/campaign_stats.py"), "--brand", "1"], capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    assert data["campaign"]["campaign_id"] and "click_to_open_rate" in data["brand_median"]
    assert "@" not in out.stdout  # no contact PII

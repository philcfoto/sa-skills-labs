"""Tests for the martech MCP demo server. Run: pytest -q"""

import asyncio
import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def load_server(allow_writes: bool):
    os.environ["ALLOW_WRITES"] = "true" if allow_writes else "false"
    import server  # noqa: E402

    return importlib.reload(server)


def test_tools_are_registered_with_annotations():
    srv = load_server(False)
    tools = asyncio.run(srv.mcp.list_tools())
    names = {t.name for t in tools}
    assert {
        "list_segments",
        "segment_size",
        "get_customer_profile",
        "sample_segment_members",
        "campaign_performance",
        "draft_campaign",
        "send_campaign",
    } <= names
    by_name = {t.name: t for t in tools}
    assert by_name["list_segments"].annotations.read_only_hint is True
    assert by_name["send_campaign"].annotations.destructive_hint is True


def test_profiles_never_expose_email_or_surname():
    srv = load_server(False)
    p = srv.get_customer_profile("C0001")
    assert "email_hash" not in p and "last_name" not in p
    for row in srv.sample_segment_members("vip", 20):
        assert "email_hash" not in row and "last_name" not in row


def test_segment_size_respects_consent():
    srv = load_server(False)
    s = srv.segment_size("open_basket", "sms")
    assert 0 <= s["reachable_with_consent"] <= s["total_members"]


def test_unknown_segment_gives_helpful_error():
    srv = load_server(False)
    try:
        srv.segment_size("nope", "email")
    except ValueError as e:
        assert "list_segments" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_send_blocked_in_read_only_mode():
    srv = load_server(False)
    d = srv.draft_campaign("open_basket", "sms", "You left something behind! Reply STOP to opt out")
    r = srv.send_campaign(d["draft_id"], d["approval_token_for_human_reviewer"])
    assert r["sent"] is False and "read-only" in r["reason"]


def test_send_requires_correct_token_when_writes_enabled():
    srv = load_server(True)
    d = srv.draft_campaign("vip", "email", "VIP early access starts now")
    assert srv.send_campaign(d["draft_id"], "wrong")["sent"] is False
    ok = srv.send_campaign(d["draft_id"], d["approval_token_for_human_reviewer"])
    assert ok["sent"] is True
    # idempotent
    again = srv.send_campaign(d["draft_id"], d["approval_token_for_human_reviewer"])
    assert again["sent"] is True


def test_sms_draft_warnings():
    srv = load_server(False)
    d = srv.draft_campaign("lapsed_90d", "sms", "x" * 170)
    assert any(">160" in w for w in d["warnings"])
    assert any("STOP" in w for w in d["warnings"])


def test_call_tool_via_mcp_layer():
    srv = load_server(False)
    result = asyncio.run(srv.mcp.call_tool("campaign_performance", {"channel": "sms"}))
    assert result is not None

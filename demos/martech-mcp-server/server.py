"""
Martech MCP Server: a demo of how a CDP / messaging platform can expose
capabilities to AI assistants via the Model Context Protocol (MCP).

Design principles shown here (the same ones vendors like Attentive, Klaviyo
and Salesforce use for their official MCP servers):

  * Task-shaped tools, not 1:1 API mirrors
  * Read-only by default; writes need ALLOW_WRITES=true AND an approval token
  * Consent-aware: audience sizes and drafts only count consented customers
  * No raw PII returned: emails are hashed, and only names and city are shown
  * Clear tool descriptions and annotations (readOnlyHint / destructiveHint)

Data is synthetic (see data/). Runs over stdio (local) or Streamable HTTP (remote).

    python server.py                         # stdio, for Claude Desktop / Claude Code / Cursor
    python server.py --http --port 8000      # Streamable HTTP at http://localhost:8000/mcp

Requires the MCP Python SDK v2 (`pip install "mcp[cli]"`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

DATA_DIR = Path(__file__).parent / "data"
CUSTOMERS: list[dict] = json.loads((DATA_DIR / "customers.json").read_text())
CAMPAIGNS: list[dict] = json.loads((DATA_DIR / "campaigns.json").read_text())

ALLOW_WRITES = os.getenv("ALLOW_WRITES", "false").lower() == "true"

# In-memory store of drafts awaiting human approval (demo only)
DRAFTS: dict[str, dict] = {}

Channel = Literal["email", "sms", "push"]

# ---------------------------------------------------------------------------
# Segment definitions: business-friendly names over simple rules
# ---------------------------------------------------------------------------
SEGMENTS: dict[str, dict] = {
    "open_basket": {
        "description": "Customers with an open (abandoned) basket right now",
        "rule": lambda c: c["has_open_basket"],
    },
    "lapsed_90d": {
        "description": "Previous buyers with no order in the last 90 days",
        "rule": lambda c: c["orders"] > 0 and (c["days_since_last_order"] or 0) > 90,
    },
    "vip": {
        "description": "Gold tier or lifetime value above £400",
        "rule": lambda c: c["loyalty_tier"] == "Gold" or c["lifetime_value_gbp"] > 400,
    },
    "never_purchased": {
        "description": "Known profiles who have never ordered",
        "rule": lambda c: c["orders"] == 0,
    },
    "footwear_fans": {
        "description": "Buyers whose favourite category is Footwear",
        "rule": lambda c: c["favourite_category"] == "Footwear",
    },
}


def _members(segment_id: str) -> list[dict]:
    if segment_id not in SEGMENTS:
        raise ValueError(
            f"Unknown segment '{segment_id}'. Use list_segments to see valid IDs."
        )
    return [c for c in CUSTOMERS if SEGMENTS[segment_id]["rule"](c)]


def _public_profile(c: dict) -> dict:
    """Return a profile safe to show an AI assistant: no email, no surname."""
    return {
        "customer_id": c["customer_id"],
        "first_name": c["first_name"],
        "city": c["city"],
        "loyalty_tier": c["loyalty_tier"],
        "orders": c["orders"],
        "lifetime_value_gbp": c["lifetime_value_gbp"],
        "days_since_last_order": c["days_since_last_order"],
        "favourite_category": c["favourite_category"],
        "has_open_basket": c["has_open_basket"],
        "consent": c["consent"],
    }


mcp = MCPServer(
    name="martech-demo",
    title="Martech Demo CDP",
    instructions=(
        "Demo retail CDP and messaging platform. Use list_segments first, then "
        "segment_size / campaign_performance for analysis. Drafting a campaign "
        "never sends it: sending needs a human-approved token and ALLOW_WRITES=true. "
        "Always respect channel consent."
    ),
    version="1.0.0",
)

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)


# ---------------------------------------------------------------------------
# Tools (read-only)
# ---------------------------------------------------------------------------
@mcp.tool(annotations=READ_ONLY)
def list_segments() -> list[dict]:
    """List available audience segments with their IDs, descriptions and total sizes."""
    return [
        {"segment_id": sid, "description": s["description"], "size": len(_members(sid))}
        for sid, s in SEGMENTS.items()
    ]


@mcp.tool(annotations=READ_ONLY)
def segment_size(segment_id: str, channel: Channel) -> dict:
    """Count how many customers in a segment are reachable on a channel (consented).

    Args:
        segment_id: ID from list_segments, e.g. 'open_basket'.
        channel: 'email', 'sms' or 'push' (push assumes app users; demo uses email consent).
    """
    members = _members(segment_id)
    consent_key = "email" if channel == "push" else channel
    reachable = [c for c in members if c["consent"].get(consent_key)]
    return {
        "segment_id": segment_id,
        "channel": channel,
        "total_members": len(members),
        "reachable_with_consent": len(reachable),
        "reach_rate": round(len(reachable) / len(members), 3) if members else 0.0,
    }


@mcp.tool(annotations=READ_ONLY)
def get_customer_profile(customer_id: str) -> dict:
    """Get a privacy-safe unified profile for one customer (no email or surname).

    Args:
        customer_id: e.g. 'C0007'.
    """
    for c in CUSTOMERS:
        if c["customer_id"] == customer_id.upper():
            return _public_profile(c)
    raise ValueError(f"Customer '{customer_id}' not found.")


@mcp.tool(annotations=READ_ONLY)
def sample_segment_members(segment_id: str, limit: int = 5) -> list[dict]:
    """Return a small sample of privacy-safe profiles from a segment (max 20).

    Args:
        segment_id: ID from list_segments.
        limit: number of profiles to return, 1-20.
    """
    limit = max(1, min(limit, 20))
    return [_public_profile(c) for c in _members(segment_id)[:limit]]


@mcp.tool(annotations=READ_ONLY)
def campaign_performance(channel: Channel | None = None) -> dict:
    """Summarise campaign KPIs (CTR, conversion rate, revenue, incremental lift vs holdout).

    Args:
        channel: optional filter: 'email', 'sms' or 'push'.
    """
    rows = [c for c in CAMPAIGNS if channel is None or c["channel"] == channel]
    out = []
    for c in rows:
        ctr = c["clicks"] / c["delivered"] if c["delivered"] else 0
        cvr = c["conversions"] / c["delivered"] if c["delivered"] else 0
        lift = (cvr - c["holdout_conversion_rate"]) / c["holdout_conversion_rate"]
        out.append(
            {
                "campaign_id": c["campaign_id"],
                "name": c["name"],
                "channel": c["channel"],
                "delivered": c["delivered"],
                "ctr": round(ctr, 4),
                "conversion_rate": round(cvr, 4),
                "revenue_gbp": c["revenue_gbp"],
                "revenue_per_delivered_gbp": round(c["revenue_gbp"] / c["delivered"], 3),
                "incremental_lift_vs_holdout": round(lift, 2),
            }
        )
    out.sort(key=lambda r: r["revenue_gbp"], reverse=True)
    return {
        "campaigns": out,
        "totals": {
            "delivered": sum(r["delivered"] for r in out),
            "revenue_gbp": round(sum(r["revenue_gbp"] for r in out), 2),
        },
    }


# ---------------------------------------------------------------------------
# Tools (draft = safe write; send = gated write)
# ---------------------------------------------------------------------------
@mcp.tool(
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False)
)
def draft_campaign(segment_id: str, channel: Channel, message: str) -> dict:
    """Create a campaign DRAFT for human review. Nothing is sent.

    Returns a draft_id and an approval_token that a human must supply to send_campaign.
    SMS messages over 160 characters are flagged.

    Args:
        segment_id: ID from list_segments.
        channel: 'email', 'sms' or 'push'.
        message: message body (for email, the subject line plus a short body).
    """
    size = segment_size(segment_id, channel)
    warnings = []
    if channel == "sms" and len(message) > 160:
        warnings.append(f"SMS is {len(message)} chars (>160: multiple segments, higher cost).")
    if channel == "sms" and "stop" not in message.lower():
        warnings.append("SMS should include opt-out wording, e.g. 'Reply STOP to opt out'.")
    draft_id = "DRF-" + hashlib.sha1(f"{segment_id}{channel}{message}".encode()).hexdigest()[:8]
    token = secrets.token_hex(4)
    DRAFTS[draft_id] = {
        "segment_id": segment_id,
        "channel": channel,
        "message": message,
        "recipients": size["reachable_with_consent"],
        "approval_token": token,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "awaiting_approval",
    }
    return {
        "draft_id": draft_id,
        "status": "awaiting_approval",
        "recipients_with_consent": size["reachable_with_consent"],
        "warnings": warnings,
        "next_step": (
            "A human must review this draft. If approved, call send_campaign with the "
            "draft_id and the approval_token shown to the human reviewer."
        ),
        "approval_token_for_human_reviewer": token,
    }


@mcp.tool(
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True)
)
def send_campaign(draft_id: str, approval_token: str) -> dict:
    """Send an approved draft. Disabled unless the server runs with ALLOW_WRITES=true.

    Args:
        draft_id: from draft_campaign.
        approval_token: the token a human reviewer confirmed.
    """
    if not ALLOW_WRITES:
        return {
            "sent": False,
            "reason": "Server is in read-only mode (ALLOW_WRITES is not 'true'). "
            "This mirrors vendor MCP servers that default to read-only.",
        }
    draft = DRAFTS.get(draft_id)
    if not draft:
        raise ValueError(f"Draft '{draft_id}' not found.")
    if not secrets.compare_digest(approval_token, draft["approval_token"]):
        return {"sent": False, "reason": "Approval token does not match. Ask the human reviewer."}
    if draft["status"] == "sent":
        return {"sent": True, "draft_id": draft_id, "note": "Already sent (idempotent)."}
    draft["status"] = "sent"
    draft["sent_at"] = datetime.now(timezone.utc).isoformat()
    return {"sent": True, "draft_id": draft_id, "recipients": draft["recipients"]}


# ---------------------------------------------------------------------------
# Resources & prompts
# ---------------------------------------------------------------------------
@mcp.resource("martech://data-model")
def data_model() -> str:
    """Describes the demo data model so the assistant can reason about fields."""
    return (
        "# Demo data model\n"
        "Customer: customer_id, first_name, city, loyalty_tier (None/Bronze/Silver/Gold), "
        "orders, lifetime_value_gbp, days_since_last_order, favourite_category, "
        "has_open_basket, consent{email, sms, ads_personalisation}.\n"
        "Campaign: campaign_id, name, channel, sent, delivered, clicks, conversions, "
        "revenue_gbp, holdout_conversion_rate.\n"
        "Lift = (conversion_rate - holdout_conversion_rate) / holdout_conversion_rate.\n"
    )


@mcp.prompt()
def weekly_performance_review(channel: str = "all") -> str:
    """A reusable prompt for a weekly CRM performance review."""
    scope = "all channels" if channel == "all" else f"the {channel} channel"
    return (
        f"Review campaign performance for {scope} using campaign_performance. "
        "Identify the top and bottom campaigns by revenue per delivered message and by "
        "incremental lift. Check the size of the open_basket and lapsed_90d segments with "
        "consent for SMS and email. Recommend one test to run next week, then create a "
        "draft_campaign for it. Do NOT send. End with a short summary for a CMO."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Martech demo MCP server")
    parser.add_argument("--http", action="store_true", help="Serve Streamable HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.http:
        mcp.run(transport="streamable-http", host=args.host, port=args.port)
    else:
        mcp.run()


if __name__ == "__main__":
    main()

"""Tools the campaign-analyst agent can call. They query the repo's synthetic ESP Lab data.

Each tool has a JSON Schema (what the model sees) and a Python function (what actually runs).
Write tools are flagged so the loop can require human approval before executing them.
"""
from __future__ import annotations

import json
import uuid
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[3] / "sql" / "data"


@lru_cache(maxsize=None)
def _df(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv")


def campaign_performance(brand_id: int, limit: int = 5) -> dict:
    campaigns = _df("campaigns")
    campaigns = campaigns[campaigns.brand_id == brand_id]
    if campaigns.empty:
        return {"error": f"No campaigns for brand_id {brand_id}. Valid brand_ids: {sorted(_df('brands').brand_id.tolist())}"}
    sends = _df("sends").merge(campaigns[["campaign_id", "name", "channel"]], on="campaign_id")
    events = _df("events").merge(sends[["send_id", "campaign_id"]], on="send_id")
    counts = events.pivot_table(index="campaign_id", columns="event_type", values="event_id", aggfunc="count", fill_value=0)
    orders = _df("orders").dropna(subset=["attributed_campaign_id"]).groupby("attributed_campaign_id").revenue_gbp.sum()
    out = []
    for cid, grp in sends.groupby("campaign_id"):
        c = counts.loc[cid] if cid in counts.index else {}
        delivered = int(c.get("delivered", 0))
        out.append(
            {
                "campaign_id": int(cid),
                "name": grp.name.iloc[0],
                "channel": grp.channel.iloc[0],
                "sends": int(len(grp)),
                "delivered": delivered,
                "unique_open_rate": round(events[(events.campaign_id == cid) & (events.event_type == "open")].send_id.nunique() / delivered, 3) if delivered else None,
                "click_rate": round(events[(events.campaign_id == cid) & (events.event_type == "click")].send_id.nunique() / delivered, 3) if delivered else None,
                "attributed_revenue_gbp": round(float(orders.get(cid, 0.0)), 2),
            }
        )
    out.sort(key=lambda r: r["attributed_revenue_gbp"], reverse=True)
    return {"brand_id": brand_id, "campaigns": out[:limit]}


def consented_audience_size(brand_id: int, channel: str) -> dict:
    contacts = _df("contacts")
    consents = _df("consents")
    latest = consents.sort_values("updated_at").groupby(["contact_id", "channel"]).tail(1)
    ids = set(contacts[contacts.brand_id == brand_id].contact_id)
    ok = latest[(latest.channel == channel) & (latest.status == "opted_in") & latest.contact_id.isin(ids)]
    return {"brand_id": brand_id, "channel": channel, "contacts": len(ids), "consented": int(ok.contact_id.nunique())}


DRAFTS: dict[str, dict] = {}


def create_campaign_draft(brand_id: int, channel: str, subject: str, body: str) -> dict:
    draft_id = f"draft_{uuid.uuid4().hex[:8]}"
    DRAFTS[draft_id] = {"brand_id": brand_id, "channel": channel, "subject": subject, "body": body, "status": "draft"}
    return {"draft_id": draft_id, "status": "draft", "note": "Draft only. A human must schedule it in the ESP."}


TOOLS = [
    {
        "name": "campaign_performance",
        "description": "Top campaigns for a brand by attributed revenue, with delivery, unique open rate and click rate. Use before recommending anything.",
        "input_schema": {
            "type": "object",
            "properties": {"brand_id": {"type": "integer", "description": "Brand ID (1-8)"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5}},
            "required": ["brand_id"],
        },
    },
    {
        "name": "consented_audience_size",
        "description": "How many of a brand's contacts are currently opted in for a channel.",
        "input_schema": {
            "type": "object",
            "properties": {"brand_id": {"type": "integer"}, "channel": {"type": "string", "enum": ["email", "sms", "push"]}},
            "required": ["brand_id", "channel"],
        },
    },
    {
        "name": "create_campaign_draft",
        "description": "Create a campaign DRAFT in the ESP. Requires human approval. Never schedules or sends.",
        "input_schema": {
            "type": "object",
            "properties": {
                "brand_id": {"type": "integer"},
                "channel": {"type": "string", "enum": ["email", "sms"]},
                "subject": {"type": "string", "maxLength": 120},
                "body": {"type": "string", "maxLength": 2000},
            },
            "required": ["brand_id", "channel", "subject", "body"],
        },
    },
]

FUNCTIONS = {"campaign_performance": campaign_performance, "consented_audience_size": consented_audience_size, "create_campaign_draft": create_campaign_draft}
WRITE_TOOLS = {"create_campaign_draft"}


def run_tool(name: str, args: dict) -> str:
    if name not in FUNCTIONS:
        return json.dumps({"error": f"unknown tool {name}"})
    try:
        return json.dumps(FUNCTIONS[name](**args), default=str)
    except TypeError as e:  # bad arguments from the model → tell it, so it can retry
        return json.dumps({"error": f"bad arguments: {e}"})

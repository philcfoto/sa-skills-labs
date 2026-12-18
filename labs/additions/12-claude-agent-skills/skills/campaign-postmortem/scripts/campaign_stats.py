"""Stats for the campaign-postmortem skill. Usage: python campaign_stats.py --brand 1 [--campaign 4]"""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from agent.tools import campaign_performance  # noqa: E402


def stats(brand: int, campaign: int | None = None) -> dict:
    rows = campaign_performance(brand, limit=100)["campaigns"]
    for r in rows:
        r["delivery_rate"] = round(r["delivered"] / r["sends"], 3) if r["sends"] else None
        r["click_to_open_rate"] = round(r["click_rate"] / r["unique_open_rate"], 3) if r["unique_open_rate"] else None
    chosen = next((r for r in rows if r["campaign_id"] == campaign), rows[0]) if rows else None
    med = lambda k: statistics.median([r[k] for r in rows if r[k] is not None]) if rows else None  # noqa: E731
    return {"campaign": chosen, "brand_median": {k: med(k) for k in ("delivery_rate", "unique_open_rate", "click_to_open_rate", "attributed_revenue_gbp")}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", type=int, required=True)
    ap.add_argument("--campaign", type=int)
    a = ap.parse_args()
    print(json.dumps(stats(a.brand, a.campaign), indent=2))

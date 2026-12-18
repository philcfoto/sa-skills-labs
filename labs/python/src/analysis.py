"""
Lab P5: pandas analysis of the ESP Lab data: campaign KPIs, RFM segments, and a
markdown report you could paste into a QBR deck. (Same questions as the SQL lab,
answered in pandas, so you can compare the two approaches.)

    python labs/python/src/analysis.py   →  writes labs/python/output/report.md
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "sql" / "data"
OUT = Path(__file__).resolve().parents[1] / "output"
AS_OF = pd.Timestamp("2026-11-30")


def load() -> dict[str, pd.DataFrame]:
    dates = {"contacts": ["created_at"], "campaigns": ["sent_at"], "sends": ["sent_at"],
             "events": ["event_at"], "orders": ["order_at"]}
    return {t: pd.read_csv(DATA / f"{t}.csv", parse_dates=dates.get(t))
            for t in ["providers", "brands", "contacts", "consents", "campaigns", "sends", "events", "orders"]}


def campaign_kpis(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    flags = (d["events"].assign(v=1)
             .pivot_table(index="send_id", columns="event_type", values="v", aggfunc="max", fill_value=0))
    s = d["sends"].merge(flags, left_on="send_id", right_index=True, how="left").fillna(0)
    k = s.groupby("campaign_id").agg(sends=("send_id", "count"), delivered=("delivered", "sum"),
                                     opens=("open", "sum"), clicks=("click", "sum"))
    k["ctr_pct"] = (100 * k["clicks"] / k["delivered"]).round(1)
    rev = d["orders"].groupby("attributed_campaign_id")["revenue_gbp"].sum().rename("attributed_revenue")
    k = k.join(rev).fillna({"attributed_revenue": 0})
    k["revenue_per_send"] = (k["attributed_revenue"] / k["sends"]).round(2)
    return d["campaigns"].set_index("campaign_id")[["brand_id", "name", "channel"]].join(k).sort_values(
        "attributed_revenue", ascending=False)


def rfm(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    o = d["orders"]
    r = o.groupby("contact_id").agg(last_order=("order_at", "max"), frequency=("order_id", "count"),
                                    monetary=("revenue_gbp", "sum"))
    r["recency_days"] = (AS_OF - r["last_order"]).dt.days
    r["R"] = pd.qcut(r["recency_days"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    r["F"] = pd.qcut(r["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    r["M"] = pd.qcut(r["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

    def segment(row) -> str:
        if row.R >= 4 and row.F >= 4:
            return "Champions"
        if row.R >= 3 and row.F >= 3:
            return "Loyal"
        if row.R >= 4 and row.F <= 2:
            return "New / promising"
        if row.R <= 2 and row.F >= 3:
            return "At risk"
        if row.R <= 2:
            return "Hibernating"
        return "Needs attention"

    r["segment"] = r.apply(segment, axis=1)
    return r


def report() -> str:
    d = load()
    k = campaign_kpis(d)
    r = rfm(d)
    seg = r.groupby("segment").agg(customers=("frequency", "size"), revenue=("monetary", "sum"),
                                   avg_recency=("recency_days", "mean")).round(1).sort_values("revenue", ascending=False)
    lines = ["# ESP Lab: campaign & customer report\n",
             f"As of {AS_OF:%d %b %Y}. Synthetic data.\n",
             "## Top 10 campaigns by attributed revenue\n", k.head(10).to_markdown(), "\n",
             "## Channel summary\n",
             k.groupby("channel")[["sends", "delivered", "clicks", "attributed_revenue"]].sum().to_markdown(), "\n",
             "## RFM segments\n", seg.to_markdown(), "\n"]
    return "\n".join(lines)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "report.md").write_text(report())
    print(f"wrote {OUT / 'report.md'}")

"""
Lab A1: the programmatic plumbing every adtech platform sits on.

A publisher page runs Prebid.js, which sends an OpenRTB 2.6 bid request to SSPs. They pass it to DSPs
such as The Trade Desk, DV360 and Amazon DSP, which bid; the highest first-price bid wins in the ad server.

This module builds and validates that bid request (identity in user.eids, consent in regs/user,
supply chain in source.schain), runs a tiny DSP bidder (targeting, frequency caps, pacing, bid shading),
runs a first-price auction, and turns the winning CPM into Prebid's hb_pb price bucket.
Everything is synthetic; the field names follow OpenRTB 2.6 and the Prebid docs.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from decimal import ROUND_FLOOR, Decimal


# ------------------------------------------------------------------ bid request
def build_bid_request(*, page: str, domain: str, publisher_id: str, slots: list[tuple[str, int, int, float]],
                      ua: str, ip: str, country: str, gdpr: bool, tcf_consent: str | None = None,
                      gpp: str | None = None, gpp_sid: list[int] | None = None,
                      eids: list[dict] | None = None, schain_nodes: list[dict] | None = None,
                      tmax: int = 300, request_id: str | None = None) -> dict:
    """slots: (tag_id, width, height, floor_cpm). Returns an OpenRTB 2.6 BidRequest as a dict."""
    req = {
        "id": request_id or str(uuid.uuid4()),
        "at": 1,                        # 1 = first price (the norm since header bidding)
        "tmax": tmax,                   # ms the exchange will wait
        "cur": ["USD"],
        "imp": [{
            "id": str(i + 1), "tagid": tag,
            "banner": {"format": [{"w": w, "h": h}]},
            "bidfloor": floor, "bidfloorcur": "USD", "secure": 1,
        } for i, (tag, w, h, floor) in enumerate(slots)],
        "site": {"page": page, "domain": domain, "publisher": {"id": publisher_id}},
        "device": {"ua": ua, "ip": ip, "geo": {"country": country}},
        "user": {},
        "regs": {"gdpr": 1 if gdpr else 0},
        "source": {"tid": str(uuid.uuid4())},
    }
    if tcf_consent:
        req["user"]["consent"] = tcf_consent        # 2.6 promotes this out of user.ext
    if gpp:
        req["regs"]["gpp"], req["regs"]["gpp_sid"] = gpp, gpp_sid or []
    if eids:
        req["user"]["eids"] = eids
    if schain_nodes is not None:
        req["source"]["schain"] = {"complete": 1, "ver": "1.0", "nodes": schain_nodes}
    return req


def eid(source: str, id_value: str, atype: int = 3) -> dict:
    """An extended ID, e.g. eid('uidapi.com', advertising_token) for UID2 or eid('liveramp.com', envelope)."""
    return {"source": source, "uids": [{"id": id_value, "atype": atype}]}


def validate_bid_request(req: dict) -> list[str]:
    """The checks an SA runs when 'bids are low' or 'the DSP isn't bidding'."""
    errors: list[str] = []
    for k in ("id", "imp"):
        if k not in req:
            errors.append(f"missing {k}")
    if not req.get("imp"):
        errors.append("imp must have at least one impression")
    ids = [imp.get("id") for imp in req.get("imp", [])]
    if len(ids) != len(set(ids)):
        errors.append("imp.id values must be unique within a request")
    if "site" in req and "app" in req:
        errors.append("send site OR app, never both")
    if req.get("regs", {}).get("gdpr") == 1 and not req.get("user", {}).get("consent"):
        errors.append("regs.gdpr=1 but no TCF consent string: most EU DSPs will not bid")
    for e in req.get("user", {}).get("eids", []):
        if not e.get("source") or not e.get("uids"):
            errors.append("each eid needs source and uids")
    sc = req.get("source", {}).get("schain")
    if sc is None:
        errors.append("no source.schain: buyers using supply-path optimisation may drop this request")
    elif sc.get("complete") != 1:
        errors.append("schain.complete != 1: the chain is not traceable to the publisher")
    return errors


def check_schain(schain: dict, sellers_json: dict[str, dict]) -> list[str]:
    """Cross-check each schain node against that exchange's sellers.json (the IAB transparency files).
    sellers_json maps advertising system domain -> {seller_id: seller_type}."""
    problems = []
    for i, node in enumerate(schain.get("nodes", [])):
        listing = sellers_json.get(node["asi"])
        if listing is None:
            problems.append(f"node {i}: no sellers.json for {node['asi']}")
            continue
        seller_type = listing.get(node["sid"])
        if seller_type is None:
            problems.append(f"node {i}: seller {node['sid']} not listed in {node['asi']}/sellers.json")
        elif i == 0 and seller_type == "INTERMEDIARY":
            problems.append(f"node 0: {node['asi']} lists {node['sid']} as INTERMEDIARY, not the publisher")
    return problems


# ------------------------------------------------------------------ a tiny DSP
@dataclass
class LineItem:
    id: str
    base_bid: float                      # CPM in USD the buyer is willing to pay
    daily_budget: float
    sizes: set[tuple[int, int]]
    countries: set[str]
    needs_id: bool = False               # only bid on addressable (UID2 / RampID) traffic
    freq_cap: int = 3                    # impressions per user per day
    spent: float = 0.0
    seen: dict[str, int] = field(default_factory=dict)


def user_key(req: dict) -> str | None:
    for e in req.get("user", {}).get("eids", []):
        return f"{e['source']}:{e['uids'][0]['id']}"
    return None


def shade(bid: float, floor: float, factor: float = 0.85) -> float:
    """First-price bid shading: pay less than the true value but never below the floor."""
    return round(max(floor, bid * factor), 2)


def dsp_bid(req: dict, items: list[LineItem], seat: str = "dsp-lab") -> dict | None:
    """Return an OpenRTB BidResponse or None (a 204 No Bid in real life)."""
    country = req.get("device", {}).get("geo", {}).get("country")
    uk = user_key(req)
    bids = []
    for imp in req["imp"]:
        sizes = {(f["w"], f["h"]) for f in imp["banner"]["format"]}
        floor = imp.get("bidfloor", 0.0)
        best = None
        for li in items:
            if country not in li.countries or not (sizes & li.sizes):
                continue
            if li.needs_id and uk is None:
                continue
            if uk and li.seen.get(uk, 0) >= li.freq_cap:
                continue
            if li.spent + li.base_bid / 1000 > li.daily_budget:
                continue                          # pacing: out of budget for today
            if li.base_bid < floor:
                continue
            price = shade(li.base_bid, floor)
            if best is None or price > best[1]:
                best = (li, price)
        if best:
            li, price = best
            w, h = next(iter(sizes & li.sizes))
            bids.append({"id": str(uuid.uuid4()), "impid": imp["id"], "price": price,
                         "w": w, "h": h, "crid": f"cr-{li.id}", "adomain": ["example-brand.com"],
                         "ext": {"line_item": li.id}})
    if not bids:
        return None
    return {"id": req["id"], "cur": "USD", "seatbid": [{"seat": seat, "bid": bids}]}


def record_win(items: list[LineItem], req: dict, bid: dict) -> None:
    """On a win notice (nurl/burl), charge the budget and count the frequency."""
    li = next(i for i in items if i.id == bid["ext"]["line_item"])
    li.spent += bid["price"] / 1000
    uk = user_key(req)
    if uk:
        li.seen[uk] = li.seen.get(uk, 0) + 1


# ------------------------------------------------------------------ auction + Prebid buckets
def first_price_auction(responses: list[dict], imp_id: str, floor: float) -> dict | None:
    """Highest bid at or above the floor wins and pays what it bid."""
    cands = [b for r in responses if r for sb in r["seatbid"] for b in sb["bid"]
             if b["impid"] == imp_id and b["price"] >= floor]
    return max(cands, key=lambda b: b["price"], default=None)


# Prebid "medium" granularity: $0.10 increments up to $20 (bids above the cap go into the cap bucket)
GRANULARITY = {
    "low": [(5, Decimal("0.50"))],
    "medium": [(20, Decimal("0.10"))],
    "high": [(20, Decimal("0.01"))],
    "dense": [(3, Decimal("0.01")), (8, Decimal("0.05")), (20, Decimal("0.50"))],
}


def hb_pb(cpm: float, granularity: str = "medium") -> str:
    """The hb_pb key-value Prebid sends to Google Ad Manager. Rounds DOWN, so the ad server never
    believes a bid is worth more than it is. That is why the line item set has to match the granularity."""
    c = Decimal(str(cpm))
    buckets = GRANULARITY[granularity]
    cap = Decimal(buckets[-1][0])
    if c >= cap:
        return f"{cap:.2f}"
    for upper, inc in buckets:
        if c < upper:
            return f"{(c / inc).to_integral_value(rounding=ROUND_FLOOR) * inc:.2f}"
    return f"{cap:.2f}"


if __name__ == "__main__":
    req = build_bid_request(page="https://news.example.co.uk/sport", domain="news.example.co.uk",
                            publisher_id="pub-123", slots=[("mpu-1", 300, 250, 0.80)],
                            ua="Mozilla/5.0", ip="203.0.113.7", country="GBR", gdpr=True,
                            tcf_consent="CQ_lab_consent_string", eids=[eid("uidapi.com", "AT_demo")],
                            schain_nodes=[{"asi": "ssp.example", "sid": "pub-123", "hp": 1}])
    print("request issues:", validate_bid_request(req) or "none")
    items = [LineItem("uk-uid2-retarget", 4.20, 50, {(300, 250)}, {"GBR"}, needs_id=True),
             LineItem("broad-reach", 1.10, 200, {(300, 250), (728, 90)}, {"GBR", "IRL"})]
    resp = dsp_bid(req, items)
    win = first_price_auction([resp], "1", 0.80)
    print(f"winner {win['ext']['line_item']} at ${win['price']} CPM -> hb_pb={hb_pb(win['price'])}")
    print("same request with no UID2:", dsp_bid({**req, "user": {"consent": "x"}}, items)["seatbid"][0]["bid"][0]["ext"])

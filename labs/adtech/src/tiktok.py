"""
Lab A5: TikTok Events API 2.0 (server-side), and one purchase fanned out to three ad platforms.

The repo already has Meta CAPI and Google Enhanced Conversions. TikTok uses the same idea (browser pixel
plus a server event, deduplicated by event_id) with different details, and those details are where
integrations break:

  * Endpoint POST https://business-api.tiktok.com/open_api/v1.3/event/track/ with an Access-Token header.
  * event_source + event_source_id (web + pixel code, app + app ID, offline + offline event set ID).
  * Standard event names differ from Meta ('CompletePayment' vs 'Purchase').
  * Dedup window: same event + event_id within 48 hours; TikTok keeps the first event received.
    A pixel/server pair is merged, so the server copy can enrich the pixel hit (e.g. add a hashed
    email). TikTok's help page and partner docs (Tealium) describe the 5-minute timing differently,
    so the lab models the part they agree on and the README tells you to test with Test Events.

`fan_out()` turns one canonical purchase into Meta, TikTok and Google payloads so the differences
are visible side by side. That's the conversation an SA has when a client asks "can we just send
the same event everywhere?"
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

TIKTOK_TRACK_URL = "https://business-api.tiktok.com/open_api/v1.3/event/track/"
DEDUP_WINDOW_S = 48 * 3600

# canonical event -> platform event name
EVENT_NAMES = {
    "purchase": {"meta": "Purchase", "tiktok": "CompletePayment", "google": "purchase"},
    "add_to_cart": {"meta": "AddToCart", "tiktok": "AddToCart", "google": "add_to_cart"},
    "view_item": {"meta": "ViewContent", "tiktok": "ViewContent", "google": "view_item"},
    "begin_checkout": {"meta": "InitiateCheckout", "tiktok": "InitiateCheckout", "google": "begin_checkout"},
}


def sha256_hex(v: str) -> str:
    return hashlib.sha256(v.encode("utf-8")).hexdigest()


def is_hashed(v: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-f]{64}", v))


def norm_email(e: str) -> str:
    return e.strip().lower()


def norm_e164(p: str) -> str:
    p = p.strip()
    if not re.fullmatch(r"\+[1-9]\d{9,14}", p):
        raise ValueError(f"phone must be E.164 before hashing, e.g. +447700900123 (got {p!r})")
    return p


def _h(v: str | None, normaliser) -> str | None:
    if not v:
        return None
    return v if is_hashed(v) else sha256_hex(normaliser(v))    # never double-hash


# ------------------------------------------------------------------ canonical purchase
@dataclass
class Purchase:
    order_id: str
    event_time: int                     # unix seconds
    currency: str
    value: float
    items: list[dict]                   # {"sku", "qty", "price"}
    email: str | None = None
    phone: str | None = None            # E.164
    external_id: str | None = None      # your customer ID
    ip: str | None = None
    user_agent: str | None = None
    page_url: str | None = None
    ttclid: str | None = None           # TikTok click ID from the landing page URL
    ttp: str | None = None              # TikTok _ttp first-party cookie
    fbp: str | None = None
    fbc: str | None = None
    gclid: str | None = None
    consent_ads: bool = True
    extra: dict = field(default_factory=dict)

    @property
    def event_id(self) -> str:
        """Use the order ID as event_id on both pixel and server so either side can be de-duplicated."""
        return f"purchase-{self.order_id}"


# ------------------------------------------------------------------ TikTok Events API 2.0
def tiktok_event(p: Purchase) -> dict:
    user = {k: v for k, v in {
        "email": _h(p.email, norm_email), "phone": _h(p.phone, norm_e164),
        "external_id": _h(p.external_id, str.strip),
        "ttclid": p.ttclid, "ttp": p.ttp, "ip": p.ip, "user_agent": p.user_agent,
    }.items() if v}
    return {
        "event": EVENT_NAMES["purchase"]["tiktok"],
        "event_time": p.event_time,
        "event_id": p.event_id,
        "user": user,
        "properties": {
            "currency": p.currency, "value": p.value, "order_id": p.order_id, "content_type": "product",
            "contents": [{"content_id": i["sku"], "quantity": i["qty"], "price": i["price"]} for i in p.items],
        },
        "page": {"url": p.page_url} if p.page_url else {},
    }


def tiktok_request(pixel_code: str, events: list[dict], *, test_event_code: str | None = None,
                   batch_size: int = 50) -> list[dict]:
    """Split events into request bodies. Batch size is a config value: check the current limit in the docs."""
    if not pixel_code:
        raise ValueError("event_source_id (pixel code) is required for web events")
    bodies = []
    for i in range(0, len(events), batch_size):
        b = {"event_source": "web", "event_source_id": pixel_code, "data": events[i:i + batch_size]}
        if test_event_code:
            b["test_event_code"] = test_event_code
        bodies.append(b)
    return bodies


def match_keys(evt: dict) -> list[str]:
    """Which matching signals an event carries: the TikTok equivalent of Meta's EMQ conversation."""
    return sorted(k for k in ("email", "phone", "external_id", "ttclid", "ttp", "ip", "user_agent") if evt["user"].get(k))


# ------------------------------------------------------------------ dedup simulator
@dataclass
class Received:
    channel: str          # "pixel" or "server"
    event: str
    event_id: str
    t: int                # arrival, seconds
    fields: dict


def dedupe(stream: list[Received]) -> list[dict]:
    """Same event + event_id within 48h counts once, and the first one received is kept.
    A duplicate from the *other* channel enriches the kept event (merge); a duplicate from the same
    channel is simply dropped."""
    kept: dict[tuple[str, str], dict] = {}
    out = []
    for r in sorted(stream, key=lambda x: x.t):
        key = (r.event, r.event_id)
        first = kept.get(key)
        if first is None or r.t - first["t"] > DEDUP_WINDOW_S:
            rec = {"event": r.event, "event_id": r.event_id, "t": r.t, "channels": [r.channel],
                   "fields": dict(r.fields), "outcome": "counted"}
            kept[key] = rec
            out.append(rec)
            continue
        cross = r.channel not in first["channels"]
        if cross:
            for k, v in r.fields.items():
                first["fields"].setdefault(k, v)
            first["channels"].append(r.channel)
            first["outcome"] = "merged"
        else:
            first.setdefault("dropped", []).append(r.channel)
    return out


# ------------------------------------------------------------------ one purchase, three platforms
def meta_event(p: Purchase) -> dict:
    ph = None
    if p.phone:
        ph = sha256_hex(norm_e164(p.phone).lstrip("+"))     # Meta: digits with country code, no '+'
    ud = {k: [v] for k, v in {"em": _h(p.email, norm_email), "ph": ph,
                               "external_id": _h(p.external_id, str.strip)}.items() if v}
    ud.update({k: v for k, v in {"client_ip_address": p.ip, "client_user_agent": p.user_agent,
                                  "fbp": p.fbp, "fbc": p.fbc}.items() if v})
    return {"event_name": "Purchase", "event_time": p.event_time, "event_id": p.event_id,
            "action_source": "website", "event_source_url": p.page_url, "user_data": ud,
            "custom_data": {"currency": p.currency, "value": p.value, "order_id": p.order_id,
                            "content_ids": [i["sku"] for i in p.items], "content_type": "product"}}


def google_ec(p: Purchase) -> dict:
    """Google Ads click conversion with Enhanced Conversions user identifiers (E.164 *with* '+')."""
    ids = []
    if p.email:
        ids.append({"hashedEmail": _h(p.email, norm_email)})
    if p.phone:
        ids.append({"hashedPhoneNumber": sha256_hex(norm_e164(p.phone))})
    when = datetime.fromtimestamp(p.event_time, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00")
    out = {"orderId": p.order_id, "conversionValue": p.value, "currencyCode": p.currency,
           "conversionDateTime": when, "userIdentifiers": ids,
           "consent": {"adUserData": "GRANTED" if p.consent_ads else "DENIED"}}
    if p.gclid:
        out["gclid"] = p.gclid
    return out


def fan_out(p: Purchase) -> dict:
    """Respect consent once, centrally: no ad-platform events at all without ads consent."""
    if not p.consent_ads:
        return {"meta": None, "tiktok": None, "google": google_ec(p)}   # Google gets the DENIED signal only
    return {"meta": meta_event(p), "tiktok": tiktok_event(p), "google": google_ec(p)}


if __name__ == "__main__":
    p = Purchase(order_id="ORD-1001", event_time=1_797_595_200, currency="GBP", value=89.50,
                 items=[{"sku": "SKU-RED-42", "qty": 1, "price": 89.50}], email=" Jane@Example.co.uk ",
                 phone="+447700900123", external_id="cust-778", ip="203.0.113.7", user_agent="Mozilla/5.0",
                 page_url="https://shop.example.co.uk/thanks", ttclid="E.C.P.lab", ttp="lab-ttp")
    out = fan_out(p)
    print("event names:", out["meta"]["event_name"], "|", out["tiktok"]["event"], "| Google: purchase")
    print("phone hash differs between Meta and Google:",
          out["meta"]["user_data"]["ph"][0][:12], "vs", out["google"]["userIdentifiers"][1]["hashedPhoneNumber"][:12])
    print("TikTok match keys:", match_keys(out["tiktok"]))
    stream = [Received("pixel", "CompletePayment", p.event_id, 0, {"ttp": "lab-ttp"}),
              Received("server", "CompletePayment", p.event_id, 40, {"email": "<hash>"}),
              Received("server", "CompletePayment", p.event_id, 3_600, {"email": "<hash>"})]
    for r in dedupe(stream):
        print("dedupe:", r["outcome"], r["channels"], "dropped:", r.get("dropped"), "fields:", sorted(r["fields"]))

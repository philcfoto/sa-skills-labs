"""
Lab A3: Google Marketing Platform: Campaign Manager 360 (ad server + Floodlight) and Display & Video 360.

CM360 is where many enterprise advertisers keep the "source of truth" for impressions, clicks and
conversions across every DSP and publisher. DV360 is Google's DSP. This lab covers the API work an SA is
asked about:

  * Floodlight tags: what the URL carries and why `ord` matters (cache-busting vs de-duplication).
  * Offline conversions: building a CM360 API v5 `conversions.batchinsert` body with exactly one
    identifier, and reading per-row errors from the response (one bad row does not fail the batch).
  * DV360 API v4: advertiser -> campaign -> insertion order -> line item, with the checks that
    make uploads fail (missing EU political ads declaration, budgets, flights, frequency caps).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timezone
from urllib.parse import quote

CM360_API = "https://dfareporting.googleapis.com/dfareporting/v5"
DV360_API = "https://displayvideo.googleapis.com/v4"

# Identifiers CM360 accepts on an offline conversion. Exactly one per conversion.
CONVERSION_IDS = ("gclid", "dclid", "encryptedUserId", "encryptedUserIdCandidates", "matchId",
                  "mobileDeviceId", "impressionId", "userIdentifiers")


# ------------------------------------------------------------------ Floodlight
def floodlight_url(src: str, type_: str, cat: str, *, counting: str = "standard",
                   order_id: str | None = None, revenue: float | None = None, qty: int | None = None,
                   u_vars: dict[int, str] | None = None, rng: random.Random | None = None) -> str:
    """Build the image-tag URL a Floodlight activity fires (what gtag.js/GTM send under the hood).

    counting='standard' -> counter tag: ord is a random number (cache-busting, counts every hit).
    counting='transactions' -> sales tag: ord is the order ID, so a refresh of the thank-you page is
    de-duplicated, and cost/qty carry revenue and quantity.
    """
    rng = rng or random.Random()
    parts = [f"src={src}", f"type={type_}", f"cat={cat}"]
    if counting == "transactions":
        if not order_id:
            raise ValueError("sales (transactions) tags need the order ID in ord")
        if revenue is None:
            raise ValueError("sales tags need revenue (cost)")
        parts += [f"qty={qty or 1}", f"cost={revenue:.2f}", f"ord={quote(order_id)}"]
    else:
        parts.append(f"ord={rng.randrange(10**12, 10**13)}")
    for n, v in sorted((u_vars or {}).items()):
        parts.append(f"u{n}={quote(str(v))}")
    return "https://ad.doubleclick.net/activity;" + ";".join(parts) + "?"


# ------------------------------------------------------------------ offline conversions
def micros(dt: datetime) -> int:
    if dt.tzinfo is None:
        raise ValueError("use timezone-aware datetimes; CM360 timestampMicros is UTC epoch microseconds")
    return int(dt.timestamp() * 1_000_000)


def conversion(*, activity_id: int, config_id: int, ordinal: str, when: datetime,
               value: float = 0.0, quantity: int = 1, **identifier) -> dict:
    """One Conversion resource. `ordinal` de-duplicates: same ordinal + same identifier = same conversion."""
    ids = {k: v for k, v in identifier.items() if k in CONVERSION_IDS and v}
    unknown = set(identifier) - set(CONVERSION_IDS)
    if unknown:
        raise ValueError(f"unknown identifier field(s): {sorted(unknown)}")
    if len(ids) != 1:
        raise ValueError(f"exactly one identifier is required, got {sorted(ids) or 'none'}")
    return {"floodlightActivityId": str(activity_id), "floodlightConfigurationId": str(config_id),
            "ordinal": ordinal, "timestampMicros": str(micros(when)), "value": value,
            "quantity": quantity, "kind": "dfareporting#conversion", **ids}


def batchinsert_body(conversions: list[dict], *, encryption: dict | None = None) -> dict:
    """Body for POST {CM360_API}/userprofiles/{profileId}/conversions/batchinsert.
    encryptedUserId rows also need encryptionInfo (entity type/id and source)."""
    seen, body = set(), []
    for c in conversions:
        key = (c["floodlightActivityId"], c["ordinal"],
               next(v for k, v in c.items() if k in CONVERSION_IDS))
        if key in seen:
            continue                       # drop exact repeats before they cost quota
        seen.add(key)
        body.append(c)
    if any("encryptedUserId" in c for c in body) and not encryption:
        raise ValueError("encryptedUserId conversions need encryptionInfo")
    out = {"conversions": body, "kind": "dfareporting#conversionsBatchInsertRequest"}
    if encryption:
        out["encryptionInfo"] = encryption
    return out


def failed_rows(response: dict) -> list[tuple[str, str, str]]:
    """CM360 returns hasFailures plus a status per conversion. Retry only what is retryable."""
    out = []
    for st in response.get("status", []):
        for err in st.get("errors", []):
            out.append((st["conversion"]["ordinal"], err["code"], err.get("message", "")))
    return out


RETRYABLE = {"INTERNAL"}


# ------------------------------------------------------------------ DV360 structure
@dataclass
class LineItemPlan:
    name: str
    budget_micros: int
    start: date
    end: date
    bid_cpm: float
    freq_cap: tuple[int, str] | None = (3, "DAYS")   # (impressions, time unit)


def dv360_line_item(advertiser_id: str, campaign_id: str, io_id: str, plan: LineItemPlan,
                    *, eu_political_ads: str | None, advertiser_declaration: str | None = None) -> dict:
    """A DV360 API v4 lineItems.create body (display, fixed CPM). Validates the things that make uploads fail.
    If the line item doesn't declare, it inherits a DOES_NOT_CONTAIN declaration set on the advertiser."""
    if eu_political_ads is None and advertiser_declaration == "DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING":
        eu_political_ads = advertiser_declaration
    if eu_political_ads not in ("CONTAINS_EU_POLITICAL_ADVERTISING", "DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING"):
        raise ValueError("since Sept 2025 new DV360 line items must declare whether they contain EU political ads")
    if plan.end < plan.start:
        raise ValueError("flight end is before start")
    if plan.budget_micros <= 0:
        raise ValueError("budget must be positive (micros of advertiser currency)")
    li = {
        "advertiserId": advertiser_id, "campaignId": campaign_id, "insertionOrderId": io_id,
        "displayName": plan.name, "lineItemType": "LINE_ITEM_TYPE_DISPLAY_DEFAULT",
        "entityStatus": "ENTITY_STATUS_DRAFT",          # create paused/draft, activate after QA
        "flight": {"flightDateType": "LINE_ITEM_FLIGHT_DATE_TYPE_CUSTOM",
                   "dateRange": {"startDate": _d(plan.start), "endDate": _d(plan.end)}},
        "budget": {"budgetAllocationType": "LINE_ITEM_BUDGET_ALLOCATION_TYPE_FIXED",
                   "maxAmount": str(plan.budget_micros)},
        "pacing": {"pacingPeriod": "PACING_PERIOD_FLIGHT", "pacingType": "PACING_TYPE_EVEN"},
        "bidStrategy": {"fixedBid": {"bidAmountMicros": str(int(round(plan.bid_cpm * 1_000_000)))}},
        "partnerRevenueModel": {"markupType": "PARTNER_REVENUE_MODEL_MARKUP_TYPE_TOTAL_MEDIA_COST_MARKUP",
                                "markupAmount": "0"},
        "containsEuPoliticalAds": eu_political_ads,
    }
    if plan.freq_cap:
        n, unit = plan.freq_cap
        li["frequencyCap"] = {"maxImpressions": n, "timeUnit": f"TIME_UNIT_{unit}", "timeUnitCount": 1}
    else:
        li["frequencyCap"] = {"unlimited": True}
    return li


def _d(d: date) -> dict:
    return {"year": d.year, "month": d.month, "day": d.day}


def ad_server_vs_dsp(cm360_impressions: int, dsp_impressions: int, tolerance: float = 0.10) -> str:
    """The perennial discrepancy question. Under ~10% is normal (counting method, timing, filtering)."""
    if dsp_impressions == 0:
        return "no DSP delivery"
    gap = abs(cm360_impressions - dsp_impressions) / dsp_impressions
    verdict = "within normal range" if gap <= tolerance else "investigate: tags, IVT filtering, time zones, trafficking"
    return f"{gap:.1%} gap, {verdict}"


if __name__ == "__main__":
    rng = random.Random(7)
    print(floodlight_url("1234567", "sales0", "purch0", counting="transactions", order_id="ORD-1001",
                         revenue=89.5, u_vars={1: "new_customer", 3: "basket:2"}))
    print(floodlight_url("1234567", "visit0", "lpage0", rng=rng))
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    rows = [conversion(activity_id=111, config_id=222, ordinal="ORD-1001", when=now, value=89.5, gclid="EAIaIQ_demo"),
            conversion(activity_id=111, config_id=222, ordinal="ORD-1001", when=now, value=89.5, gclid="EAIaIQ_demo"),
            conversion(activity_id=111, config_id=222, ordinal="ORD-1002", when=now, value=40, matchId="crm-778")]
    print("batch size after de-dupe:", len(batchinsert_body(rows)["conversions"]))
    try:
        conversion(activity_id=111, config_id=222, ordinal="X", when=now, gclid="a", dclid="b")
    except ValueError as e:
        print("rejected:", e)
    print(ad_server_vs_dsp(948_000, 1_000_000))

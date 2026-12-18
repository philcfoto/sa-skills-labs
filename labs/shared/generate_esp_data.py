"""
Generate the synthetic "ESP Lab" dataset used by the SQL, Python, JavaScript and API labs.

The model mirrors how email/SMS service providers (Adobe Campaign, Acoustic, Dotdigital,
Klaviyo) store data: brands on a provider, contacts, per-channel consent, campaigns,
sends, engagement events and attributed orders.

Deterministic (seeded) so exercise answers never change.

    python labs/shared/generate_esp_data.py            # writes CSVs to labs/sql/data/
"""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 20261218
OUT = Path(__file__).resolve().parents[1] / "sql" / "data"
START = datetime(2026, 1, 1)
END = datetime(2026, 11, 30)

PROVIDERS = [
    (1, "Adobe Campaign", "US", "Enterprise"),
    (2, "Acoustic", "US", "Enterprise"),
    (3, "Dotdigital", "GB", "Mid-market"),
    (4, "Klaviyo", "US", "Mid-market"),
]
BRANDS = [
    (1, "Northwind Outfitters", "Apparel", 4),
    (2, "Harbour & Hearth", "Homeware", 3),
    (3, "Pennine Pet Supplies", "Pets", 4),
    (4, "Thameside Bank", "Financial Services", 1),
    (5, "Kestrel Travel", "Travel", 2),
    (6, "Oakleaf Beauty", "Beauty", 3),
    (7, "Granite Telecom", "Telecoms", 1),
    (8, "Bramble Books", "Retail", 2),
]
FIRST = ["Amelia", "Oliver", "Isla", "George", "Ava", "Noah", "Mia", "Leo", "Grace", "Arthur",
         "Freya", "Harry", "Lily", "Jack", "Ella", "Oscar", "Sophie", "Theo", "Evie", "Alfie",
         "Priya", "Mohammed", "Aisha", "Hamza", "Zara", "Chen", "Sofia", "Luca", "Maya", "Ethan"]
COUNTRIES = ["GB"] * 7 + ["IE", "FR", "DE", "US", "NL"]
SOURCES = ["web_signup", "checkout", "popup", "in_store", "import", "competition"]
DOMAINS = ["example.com", "example.co.uk", "mail.example.net", "example.org"]
CAMPAIGN_NAMES = ["Welcome", "Flash Sale", "New Arrivals", "Basket Reminder", "Winback",
                  "Loyalty Update", "Seasonal Edit", "Back in Stock", "Newsletter", "Birthday"]


def rand_dt(rng: random.Random, start: datetime, end: datetime) -> datetime:
    span = int((end - start).total_seconds())
    return start + timedelta(seconds=rng.randint(0, span))


def fmt(dt: datetime | None) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""


def write(name: str, header: list[str], rows: list[tuple]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"{name:<12} {len(rows):>6} rows")


def main() -> None:
    rng = random.Random(SEED)

    write("providers", ["provider_id", "name", "hq_country", "segment"], PROVIDERS)
    brands = [(b[0], b[1], b[2], b[3], fmt(datetime(2024, rng.randint(1, 12), rng.randint(1, 28))))
              for b in BRANDS]
    write("brands", ["brand_id", "name", "sector", "provider_id", "onboarded_at"], brands)

    # Contacts (a few deliberate data-quality issues: mixed-case emails, duplicates, NULL names)
    contacts = []
    cid = 0
    for b in BRANDS:
        for _ in range(rng.randint(120, 260)):
            cid += 1
            fn = rng.choice(FIRST)
            email = f"{fn.lower()}.{cid}@{rng.choice(DOMAINS)}"
            if rng.random() < 0.04:
                email = email.upper()
            created = rand_dt(rng, datetime(2025, 1, 1), END)
            contacts.append([cid, b[0], email, fn if rng.random() > 0.03 else "",
                             rng.choice(COUNTRIES), fmt(created), rng.choice(SOURCES)])
    # duplicate emails within the same brand (for de-dup exercises)
    for _ in range(15):
        src = rng.choice(contacts)
        cid += 1
        contacts.append([cid, src[1], src[2].lower(), src[3], src[4],
                         fmt(datetime.strptime(src[5], "%Y-%m-%d %H:%M:%S") + timedelta(days=rng.randint(1, 60))),
                         "import"])
    write("contacts", ["contact_id", "brand_id", "email", "first_name", "country", "created_at", "source"],
          [tuple(c) for c in contacts])

    # Consent per channel
    consents = []
    for c in contacts:
        created = datetime.strptime(c[5], "%Y-%m-%d %H:%M:%S")
        for ch, p in (("email", 0.82), ("sms", 0.38), ("push", 0.25)):
            status = "opted_in" if rng.random() < p else rng.choice(["opted_out", "unknown"])
            consents.append((c[0], ch, status, fmt(created + timedelta(minutes=rng.randint(0, 5)))))
    write("consents", ["contact_id", "channel", "status", "updated_at"], consents)
    consent_ok = {(c[0], c[1]) for c in consents if c[2] == "opted_in"}

    # Campaigns
    campaigns = []
    camp_id = 0
    for b in BRANDS:
        for _ in range(rng.randint(3, 6)):
            camp_id += 1
            ch = rng.choices(["email", "sms", "push"], weights=[6, 3, 1])[0]
            ctype = rng.choice(["broadcast", "broadcast", "triggered"])
            sent_at = rand_dt(rng, datetime(2026, 2, 1), datetime(2026, 11, 15))
            campaigns.append((camp_id, b[0], f"{rng.choice(CAMPAIGN_NAMES)} {sent_at:%b}", ch, ctype, fmt(sent_at)))
    write("campaigns", ["campaign_id", "brand_id", "name", "channel", "campaign_type", "sent_at"], campaigns)

    # Sends and events
    by_brand: dict[int, list] = {}
    for c in contacts:
        by_brand.setdefault(c[1], []).append(c)
    sends, events = [], []
    send_id = event_id = 0
    rates = {"email": (0.97, 0.32, 0.09), "sms": (0.985, 0.0, 0.14), "push": (0.93, 0.0, 0.06)}
    for camp in campaigns:
        cid_, brand, _, ch, _, sent_s = camp
        sent_at = datetime.strptime(sent_s, "%Y-%m-%d %H:%M:%S")
        audience = [c for c in by_brand[brand]
                    if (c[0], ch) in consent_ok and datetime.strptime(c[5], "%Y-%m-%d %H:%M:%S") < sent_at]
        for c in audience:
            if rng.random() < 0.15:  # not every eligible contact is targeted
                continue
            send_id += 1
            t = sent_at + timedelta(seconds=rng.randint(0, 3600))
            sends.append((send_id, cid_, c[0], fmt(t)))
            deliv, open_r, click_r = rates[ch]
            if rng.random() > deliv:
                event_id += 1
                events.append((event_id, send_id, "bounce", fmt(t + timedelta(seconds=rng.randint(5, 120)))))
                continue
            event_id += 1
            events.append((event_id, send_id, "delivered", fmt(t + timedelta(seconds=rng.randint(1, 60)))))
            opened = ch == "email" and rng.random() < open_r
            if opened:
                event_id += 1
                events.append((event_id, send_id, "open", fmt(t + timedelta(minutes=rng.randint(1, 2880)))))
                if rng.random() < 0.2:  # repeat opens
                    event_id += 1
                    events.append((event_id, send_id, "open", fmt(t + timedelta(minutes=rng.randint(60, 4000)))))
            if (opened or ch != "email") and rng.random() < (click_r / (open_r or 1) if ch == "email" else click_r):
                event_id += 1
                events.append((event_id, send_id, "click", fmt(t + timedelta(minutes=rng.randint(2, 3000)))))
            if rng.random() < 0.004:
                event_id += 1
                events.append((event_id, send_id, "unsubscribe", fmt(t + timedelta(minutes=rng.randint(5, 3000)))))
            if ch == "email" and rng.random() < 0.0008:
                event_id += 1
                events.append((event_id, send_id, "complaint", fmt(t + timedelta(minutes=rng.randint(5, 3000)))))
    write("sends", ["send_id", "campaign_id", "contact_id", "sent_at"], sends)
    write("events", ["event_id", "send_id", "event_type", "event_at"], events)

    # Orders: some attributed to a clicked campaign (within 7 days), many organic
    clicks = {}
    send_lookup = {s[0]: s for s in sends}
    for e in events:
        if e[2] == "click":
            s = send_lookup[e[1]]
            clicks.setdefault(s[2], []).append((datetime.strptime(e[3], "%Y-%m-%d %H:%M:%S"), s[1]))
    orders = []
    oid = 0
    for c in contacts:
        n = rng.choices([0, 1, 2, 3, 5], weights=[45, 28, 14, 8, 5])[0]
        for _ in range(n):
            oid += 1
            when = rand_dt(rng, datetime.strptime(c[5], "%Y-%m-%d %H:%M:%S"), END)
            attributed = ""
            if c[0] in clicks and rng.random() < 0.5:
                click_at, camp = rng.choice(clicks[c[0]])
                when = click_at + timedelta(hours=rng.randint(1, 160))
                if when > END:
                    when = END - timedelta(hours=1)
                attributed = camp
            orders.append((oid, c[0], fmt(when), round(rng.lognormvariate(3.8, 0.6), 2), attributed))
    write("orders", ["order_id", "contact_id", "order_at", "revenue_gbp", "attributed_campaign_id"], orders)


if __name__ == "__main__":
    main()

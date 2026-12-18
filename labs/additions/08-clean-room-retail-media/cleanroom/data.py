"""Synthetic data for two parties that must not see each other's rows:

  * RETAILER (e.g. a grocer running a retail media network): loyalty customers and their purchases
  * BRAND (e.g. a CPG advertiser): its CRM plus who it exposed to a campaign

Exposure is randomised against a held-out control group so incrementality can be measured.
A true lift is planted so the tests can check the method recovers it.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass


def hashed_email(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


@dataclass
class Party:
    name: str
    rows: list[dict]


def generate(seed: int = 7, n_retailer: int = 60000, overlap: float = 0.35, base_rate: float = 0.12, true_lift: float = 0.25):
    rng = random.Random(seed)
    regions = ["London", "North West", "Scotland", "Midlands", "South West"]
    retailer, brand = [], []
    for i in range(n_retailer):
        email = f"shopper{i}@example.com"
        region = rng.choice(regions)
        in_brand_crm = rng.random() < overlap
        exposed = in_brand_crm and rng.random() < 0.7  # 30% of the overlap is held out as control
        p = base_rate * (1 + true_lift) if exposed else base_rate
        purchased = rng.random() < p
        retailer.append({"hem": hashed_email(email), "region": region, "loyalty_tier": rng.choice(["std", "plus"]), "purchased_brand": purchased, "basket_gbp": round(rng.uniform(5, 80), 2) if purchased else 0.0})
        if in_brand_crm:
            brand.append({"hem": hashed_email(email), "exposed": exposed, "age_band": rng.choice(["18-34", "35-54", "55+"])})
    # Brand-only customers the retailer doesn't know
    for j in range(3000):
        brand.append({"hem": hashed_email(f"brandonly{j}@example.org"), "exposed": rng.random() < 0.5, "age_band": rng.choice(["18-34", "35-54", "55+"])})
    return Party("retailer", retailer), Party("brand", brand)

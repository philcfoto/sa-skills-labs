"""
Lab A6: identity and data collaboration: the ideas behind LiveRamp (RampID, ATS, Clean Room),
Amazon Marketing Cloud and Google Ads Data Hub.

This is a *concept model*, not LiveRamp's algorithm. It shows four things an SA must be able to explain:

  1. A plain SHA-256 email hash is pseudonymous, not anonymous: anyone with a list of emails can
     re-identify it (dictionary attack). That's why "we only share hashed emails" isn't a privacy design.
  2. Partner-encoded IDs: an identity provider keeps one maintained ID per person, but hands each
     partner a *different* encoding of it. Two partners can't join their files directly; only the
     provider (or a clean room it runs) can translate between them. RampIDs work on this principle.
  3. Clean-room rules: only approved aggregate queries run, output rows need a minimum number of people,
     and noise can be added (differential privacy) so repeated queries can't single anyone out.
  4. Closed-loop measurement: exposed vs. holdout conversion rates, which is what retail media
     networks sell.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import random
import re
from dataclasses import dataclass


def norm(email: str) -> str:
    return email.strip().lower()


def sha256(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()


# ------------------------------------------------------------------ 1. hashes are not anonymous
def dictionary_attack(hashed: list[str], candidate_emails: list[str]) -> dict[str, str]:
    lookup = {sha256(norm(e)): norm(e) for e in candidate_emails}
    return {h: lookup[h] for h in hashed if h in lookup}


# ------------------------------------------------------------------ 2. partner-encoded identifiers
class IdentityProvider:
    """Holds a secret graph key and one secret key per partner (a stand-in for an identity graph)."""

    def __init__(self, graph_key: bytes, rng: random.Random | None = None):
        self._graph_key = graph_key
        self._partner_keys: dict[str, bytes] = {}
        self._rng = rng or random.Random()

    def onboard_partner(self, name: str) -> None:
        self._partner_keys[name] = self._rng.randbytes(32)

    def _maintained(self, email: str) -> str:
        return hmac.new(self._graph_key, norm(email).encode(), hashlib.sha256).hexdigest()

    def resolve(self, email: str, partner: str) -> str:
        """What a partner receives back from onboarding: an ID only meaningful inside its own namespace."""
        m = self._maintained(email)
        return "XY" + hmac.new(self._partner_keys[partner], m.encode(), hashlib.sha256).hexdigest()[:40]

    def translate(self, partner_id: str, from_partner: str, to_partner: str, universe: list[str]) -> str | None:
        """Only the provider can translate (here by brute force over its own universe; a real graph indexes it)."""
        for e in universe:
            if self.resolve(e, from_partner) == partner_id:
                return self.resolve(e, to_partner)
        return None


# ------------------------------------------------------------------ 3. clean room
ALLOWED = {
    "overlap": "COUNT of people present in both datasets",
    "lift": "conversion rate of exposed vs holdout, by campaign",
}
FORBIDDEN = re.compile(r"\b(email|phone|user_id|rampid|select \*)\b", re.I)


@dataclass
class CleanRoom:
    min_people: int = 50
    epsilon: float | None = None          # set to add Laplace noise (smaller = more private, noisier)
    rng: random.Random | None = None

    def _noise(self, n: float, sensitivity: float = 1.0) -> float:
        if self.epsilon is None:
            return n
        rng = self.rng or random.Random()
        u = rng.random() - 0.5
        return n - (sensitivity / self.epsilon) * math.copysign(1, u) * math.log(1 - 2 * abs(u))

    def check_query(self, template: str, free_text: str = "") -> None:
        if template not in ALLOWED:
            raise PermissionError(f"query template {template!r} is not on the allow-list")
        if FORBIDDEN.search(free_text):
            raise PermissionError("row-level identifiers can't be selected out of the clean room")

    def overlap(self, a_ids: set[str], b_ids: set[str]) -> int | None:
        self.check_query("overlap")
        n = len(a_ids & b_ids)
        return None if n < self.min_people else round(self._noise(n))

    def lift(self, exposed: dict[str, set[str]], holdout: set[str], converters: set[str]) -> list[dict]:
        """exposed: campaign -> people who saw it. Rows under min_people are suppressed."""
        self.check_query("lift")
        out = []
        base_n = len(holdout)
        base_rate = len(holdout & converters) / base_n if base_n else 0.0
        for camp, people in sorted(exposed.items()):
            if len(people) < self.min_people or base_n < self.min_people:
                out.append({"campaign": camp, "suppressed": True})
                continue
            rate = max(0.0, self._noise(len(people & converters))) / len(people)
            out.append({"campaign": camp, "exposed": len(people), "exposed_rate": round(rate, 4),
                        "holdout_rate": round(base_rate, 4),
                        "lift": round((rate - base_rate) / base_rate, 3) if base_rate else None})
        return out


# ------------------------------------------------------------------ synthetic world
def synthetic_world(seed: int = 7, people: int = 5_000):
    """A retailer (customer file + purchases) and a publisher (logged-in readers who saw ads)."""
    rng = random.Random(seed)
    emails = [f"person{i}@example.com" for i in range(people)]
    retailer = set(rng.sample(emails, 3_000))
    publisher = set(rng.sample(emails, 2_500))
    holdout = set(rng.sample(sorted(publisher), 800))        # randomly held back from seeing ads
    exposed_pool = sorted(publisher - holdout)
    exposed = {"Winter_Sale_Video": set(rng.sample(exposed_pool, 1_200)),
               "Tiny_Test_Campaign": set(rng.sample(exposed_pool, 30))}
    converters = set()
    for e in sorted(retailer):           # sorted: set order changes between runs
        p = 0.04
        if any(e in s for s in exposed.values()):
            p += 0.03                                         # the true effect we hope to recover
        if rng.random() < p:
            converters.add(e)
    return emails, retailer, publisher, holdout, exposed, converters


if __name__ == "__main__":
    emails, retailer, publisher, holdout, exposed, converters = synthetic_world()
    leaked = [sha256(norm(e)) for e in sorted(retailer)[:5]]
    print("re-identified from 'anonymous' hashes:", len(dictionary_attack(leaked, emails)), "of", len(leaked))

    idp = IdentityProvider(b"graph-secret", random.Random(1))
    for partner in ("retailer", "publisher"):
        idp.onboard_partner(partner)
    e = "person42@example.com"
    print("same person, retailer ID :", idp.resolve(e, "retailer")[:18], "...")
    print("same person, publisher ID:", idp.resolve(e, "publisher")[:18], "...  (can't be joined directly)")

    room = CleanRoom(min_people=50)
    r_ids = {idp.resolve(x, "retailer") for x in retailer}
    p_as_r = {idp.resolve(x, "retailer") for x in publisher}  # the provider translates inside the room
    print("overlap retailer x publisher:", room.overlap(r_ids, p_as_r))
    for row in room.lift(exposed, holdout, converters):
        print("lift:", row)
    try:
        room.check_query("overlap", "SELECT email FROM retailer")
    except PermissionError as err:
        print("blocked:", err)

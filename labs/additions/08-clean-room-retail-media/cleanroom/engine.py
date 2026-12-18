"""A minimal data clean room.

Enforces the controls real clean rooms (Snowflake, AWS Clean Rooms, Ads Data Hub, LiveRamp, InfoSum) offer:
  1. Only pre-approved query templates can run (no SELECT *)
  2. Joins only on an agreed identity key (hashed email here; RampID / UID2 in practice)
  3. Aggregation threshold: groups smaller than k are suppressed
  4. Optional differential privacy: Laplace noise on counts with a per-party epsilon budget
  5. Every query is logged for both parties to audit
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .data import Party


class CleanRoomError(Exception):
    pass


@dataclass
class Policy:
    join_key: str = "hem"
    min_group_size: int = 50
    allowed_templates: tuple[str, ...] = ("overlap", "overlap_by", "lift")
    allowed_dimensions: frozenset = frozenset({"region", "loyalty_tier", "age_band"})
    epsilon_budget: float = 3.0


@dataclass
class CleanRoom:
    a: Party
    b: Party
    policy: Policy = field(default_factory=Policy)
    seed: int = 0
    audit_log: list[dict] = field(default_factory=list)
    epsilon_spent: float = 0.0

    def __post_init__(self):
        self._rng = random.Random(self.seed)
        b_index = {r[self.policy.join_key]: r for r in self.b.rows}
        # The matched table never leaves the room; only aggregates do.
        self._matched = [{**ra, **b_index[ra[self.policy.join_key]]} for ra in self.a.rows if ra[self.policy.join_key] in b_index]

    # --- controls -----------------------------------------------------------------
    def _authorise(self, template: str, requester: str, epsilon: float | None, dims=()):
        if template not in self.policy.allowed_templates:
            raise CleanRoomError(f"template '{template}' is not approved by both parties")
        bad = set(dims) - self.policy.allowed_dimensions
        if bad:
            raise CleanRoomError(f"dimension(s) not allowed: {sorted(bad)}")
        if epsilon is not None:
            if self.epsilon_spent + epsilon > self.policy.epsilon_budget:
                raise CleanRoomError("privacy budget exhausted")
            self.epsilon_spent += epsilon
        self.audit_log.append({"at": datetime.now(timezone.utc).isoformat(), "by": requester, "template": template, "dims": list(dims), "epsilon": epsilon})

    def _noisy(self, count: int, epsilon: float | None) -> float:
        if epsilon is None:
            return count
        u = self._rng.random() - 0.5  # Laplace(0, 1/epsilon) via inverse CDF, sensitivity 1
        return count - (1 / epsilon) * math.copysign(1, u) * math.log(1 - 2 * abs(u))

    def _threshold(self, groups: dict) -> dict:
        k = self.policy.min_group_size
        return {g: v for g, v in groups.items() if v["n"] >= k}

    # --- approved templates -------------------------------------------------------
    def overlap(self, requester: str, epsilon: float | None = None) -> dict:
        self._authorise("overlap", requester, epsilon)
        n = len(self._matched)
        return {"matched": round(self._noisy(n, epsilon)), "match_rate_b": round(n / len(self.b.rows), 3)}

    def overlap_by(self, dim: str, requester: str, epsilon: float | None = None) -> dict:
        self._authorise("overlap_by", requester, epsilon, [dim])
        groups = defaultdict(lambda: {"n": 0})
        for r in self._matched:
            groups[r[dim]]["n"] += 1
        return {g: round(self._noisy(v["n"], epsilon)) for g, v in self._threshold(groups).items()}

    def lift(self, requester: str, by: str | None = None) -> dict:
        """Closed-loop incrementality: exposed vs held-out control, among matched customers."""
        self._authorise("lift", requester, None, [by] if by else [])
        groups = defaultdict(lambda: {"n": 0, "exp_n": 0, "exp_buy": 0, "ctl_n": 0, "ctl_buy": 0, "exp_rev": 0.0})
        for r in self._matched:
            g = groups[r[by] if by else "all"]
            g["n"] += 1
            if r["exposed"]:
                g["exp_n"] += 1
                g["exp_buy"] += r["purchased_brand"]
                g["exp_rev"] += r["basket_gbp"]
            else:
                g["ctl_n"] += 1
                g["ctl_buy"] += r["purchased_brand"]
        out = {}
        for key, g in self._threshold(groups).items():
            if g["exp_n"] < self.policy.min_group_size or g["ctl_n"] < self.policy.min_group_size:
                continue  # each arm must clear the threshold too
            pe, pc = g["exp_buy"] / g["exp_n"], g["ctl_buy"] / g["ctl_n"]
            se = math.sqrt(pe * (1 - pe) / g["exp_n"] + pc * (1 - pc) / g["ctl_n"])
            out[key] = {
                "exposed_rate": round(pe, 4),
                "control_rate": round(pc, 4),
                "relative_lift": round((pe - pc) / pc, 3) if pc else None,
                "z": round((pe - pc) / se, 2) if se else None,
                "exposed_n": g["exp_n"],
                "exposed_buyers": g["exp_buy"],
                "incremental_buyers": round((pe - pc) * g["exp_n"]),
                "exposed_revenue_gbp": round(g["exp_rev"], 2),
            }
        return out

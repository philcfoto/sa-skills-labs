import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cleanroom.data import generate  # noqa: E402
from cleanroom.engine import CleanRoom, CleanRoomError, Policy  # noqa: E402
from cleanroom.retail_media import media_plan_summary  # noqa: E402

RETAILER, BRAND = generate()


@pytest.fixture
def room():
    return CleanRoom(RETAILER, BRAND, seed=1)


def test_overlap_matches_on_hashed_email_only(room):
    res = room.overlap("brand")
    assert 19000 < res["matched"] < 23000  # ~35% of 60k
    assert all(len(r["hem"]) == 64 for r in BRAND.rows)  # no plaintext identifiers in either input


def test_unapproved_templates_and_identifiers_are_blocked(room):
    with pytest.raises(CleanRoomError, match="not approved"):
        room._authorise("select_star", "brand", None)
    with pytest.raises(CleanRoomError, match="not allowed"):
        room.overlap_by("hem", "brand")  # grouping by the ID would leak row-level data


def test_small_groups_are_suppressed():
    strict = CleanRoom(RETAILER, BRAND, policy=Policy(min_group_size=4250))
    groups = strict.overlap_by("region", "brand")
    assert all(v >= 4250 for v in groups.values())
    assert len(groups) < 5  # at least one region suppressed


def test_differential_privacy_adds_noise_and_spends_budget(room):
    exact = room.overlap("brand")["matched"]
    noisy = [room.overlap("brand", epsilon=0.5)["matched"] for _ in range(6)]
    assert any(n != exact for n in noisy)
    assert room.epsilon_spent == pytest.approx(3.0)
    with pytest.raises(CleanRoomError, match="budget"):
        room.overlap("brand", epsilon=0.1)


def test_lift_recovers_planted_effect(room):
    res = room.lift("brand")["all"]
    assert 0.10 < res["relative_lift"] < 0.45  # planted true lift = 25%
    assert res["z"] > 2  # statistically distinguishable from zero
    assert res["incremental_buyers"] > 0


def test_iroas_is_lower_than_platform_roas(room):
    summary = media_plan_summary(room.lift("brand")["all"], 25000)
    assert summary["iroas"] < summary["platform_roas"]
    assert 0 < summary["share_of_credit_that_is_incremental"] < 0.5


def test_every_query_is_audited(room):
    room.overlap("retailer")
    room.lift("brand", by="region")
    assert [e["template"] for e in room.audit_log] == ["overlap", "lift"]
    assert room.audit_log[1]["dims"] == ["region"]

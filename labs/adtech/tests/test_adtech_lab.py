# Run from repo root:  pytest labs/adtech -q
import base64
import gzip
import json
import os
import random
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "src"))

import amazon_ads as amz  # noqa: E402
import cleanroom as cr  # noqa: E402
import gmp  # noqa: E402
import openrtb as ortb  # noqa: E402
import tiktok as tt  # noqa: E402
import uid2  # noqa: E402


# ---------------------------------------------------------------- A1 OpenRTB / Prebid
def _req(**kw):
    base = dict(page="https://news.example.co.uk/sport", domain="news.example.co.uk", publisher_id="pub-1",
                slots=[("mpu", 300, 250, 0.80)], ua="UA", ip="203.0.113.7", country="GBR", gdpr=True,
                tcf_consent="CQ_consent", eids=[ortb.eid("uidapi.com", "AT_x")],
                schain_nodes=[{"asi": "ssp.example", "sid": "pub-1", "hp": 1}])
    base.update(kw)
    return ortb.build_bid_request(**base)


def test_bid_request_is_valid_openrtb_26_shape():
    r = _req()
    assert ortb.validate_bid_request(r) == []
    assert r["at"] == 1 and r["user"]["consent"] == "CQ_consent" and r["source"]["schain"]["complete"] == 1


def test_gdpr_without_consent_and_missing_schain_are_flagged():
    errs = ortb.validate_bid_request(_req(tcf_consent=None, schain_nodes=None))
    assert any("TCF" in e for e in errs) and any("schain" in e for e in errs)


def test_schain_checked_against_sellers_json():
    sc = {"nodes": [{"asi": "ssp.example", "sid": "pub-1"}, {"asi": "reseller.example", "sid": "r-9"}]}
    sellers = {"ssp.example": {"pub-1": "INTERMEDIARY"}, "reseller.example": {}}
    probs = ortb.check_schain(sc, sellers)
    assert any("INTERMEDIARY" in p for p in probs) and any("r-9" in p for p in probs)


def test_dsp_prefers_addressable_line_item_and_respects_freq_cap():
    items = [ortb.LineItem("id-only", 4.0, 100, {(300, 250)}, {"GBR"}, needs_id=True, freq_cap=2),
             ortb.LineItem("broad", 1.0, 100, {(300, 250)}, {"GBR"})]
    r = _req()
    for expected in ("id-only", "id-only", "broad"):       # third time the cap is hit
        bid = ortb.dsp_bid(r, items)["seatbid"][0]["bid"][0]
        assert bid["ext"]["line_item"] == expected
        ortb.record_win(items, r, bid)


def test_no_bid_below_floor_or_wrong_geo():
    items = [ortb.LineItem("cheap", 0.5, 100, {(300, 250)}, {"GBR"}),
             ortb.LineItem("us-only", 5.0, 100, {(300, 250)}, {"USA"})]
    assert ortb.dsp_bid(_req(), items) is None


def test_bid_shading_never_below_floor():
    assert ortb.shade(1.0, 0.95) == 0.95 and ortb.shade(4.2, 0.8) == 3.57


def test_first_price_auction_and_prebid_buckets_round_down():
    resp = [{"seatbid": [{"bid": [{"impid": "1", "price": 2.37}]}]},
            {"seatbid": [{"bid": [{"impid": "1", "price": 3.99}]}]}]
    assert ortb.first_price_auction(resp, "1", 1.0)["price"] == 3.99
    assert ortb.hb_pb(3.99) == "3.90"
    assert ortb.hb_pb(3.99, "dense") == "3.95"
    assert ortb.hb_pb(27.0) == "20.00"
    assert ortb.hb_pb(0.49, "low") == "0.00"


# ---------------------------------------------------------------- A2 UID2
def test_uid2_normalisation_matches_published_test_vectors():
    # From the UID2 'Normalization and Encoding' docs
    assert uid2.email_hash("JANESaoirse@gmail.com") == "ku4mBX7Z3qJTXWyLFB1INzkyR2WZGW4ANSJUiW21iI8="
    assert uid2.email_hash("JaneSaoirse+Work@gmail.com") == "ku4mBX7Z3qJTXWyLFB1INzkyR2WZGW4ANSJUiW21iI8="
    assert uid2.email_hash("MyEmail@example.com") == "FsGNM28LJQ8OLZB0Us65ZYp07NrovJSGTCMSKnLMJ6U="


def test_gmail_rules_only_apply_to_gmail():
    assert uid2.normalize_email("first.last+x@gmail.com") == "firstlast@gmail.com"
    assert uid2.normalize_email("first.last+x@example.com") == "first.last+x@example.com"


def test_phone_must_already_be_e164():
    assert uid2.normalize_phone("+447700900123") == "+447700900123"
    with pytest.raises(ValueError):
        uid2.normalize_phone("07700 900123")


def test_envelope_layout_and_round_trip():
    secret = base64.b64encode(os.urandom(32)).decode()
    body, nonce = uid2.encrypt_request({"email_hash": "x", "optout_check": 1}, secret)
    raw = base64.b64decode(body)
    assert raw[0] == 1 and len(raw) > 1 + 12 + 16        # version, IV, ciphertext, tag
    op = uid2.FakeOperator(secret)
    resp = uid2.decrypt_response(op.token_generate(body), secret, nonce)
    assert resp["status"] == "success" and resp["body"]["advertising_token"].startswith("AT_")


def test_operator_rejects_stale_and_replayed_requests_and_honours_optout():
    secret = base64.b64encode(os.urandom(32)).decode()
    op = uid2.FakeOperator(secret, clock=lambda: 1_000_000_000_000)
    stale, _ = uid2.encrypt_request({"email_hash": "x", "optout_check": 1}, secret, now_ms=1_000_000_000_000 - 61_000)
    with pytest.raises(PermissionError):
        op.token_generate(stale)
    body, nonce = uid2.encrypt_request({"email": "optout@example.com", "optout_check": 1}, secret,
                                       now_ms=1_000_000_000_000)
    assert uid2.decrypt_response(op.token_generate(body), secret, nonce)["status"] == "optout"
    with pytest.raises(PermissionError):
        op.token_generate(body)


def test_wrong_nonce_is_detected():
    secret = base64.b64encode(os.urandom(32)).decode()
    body, _ = uid2.encrypt_request({"email_hash": "x", "optout_check": 1}, secret)
    with pytest.raises(ValueError):
        uid2.decrypt_response(uid2.FakeOperator(secret).token_generate(body), secret, b"\x00" * 8)


def test_token_lifecycle_actions():
    ident = uid2.Identity("AT", "RT", identity_expires=300, refresh_from=100, refresh_expires=1_000,
                          refresh_response_key="k")
    assert [uid2.next_action(ident, t) for t in (50, 150, 1_000)] == ["use", "refresh", "regenerate"]
    assert uid2.next_action(None, 0) == "generate"


# ---------------------------------------------------------------- A3 CM360 / DV360
NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)


def test_floodlight_sales_tag_uses_order_id_for_ord():
    url = gmp.floodlight_url("123", "sales0", "purch0", counting="transactions", order_id="ORD 1", revenue=10)
    assert "ord=ORD%201" in url and "cost=10.00" in url
    with pytest.raises(ValueError):
        gmp.floodlight_url("123", "sales0", "purch0", counting="transactions", revenue=10)


def test_counter_tag_ord_is_random_cache_buster():
    a = gmp.floodlight_url("1", "t", "c", rng=random.Random(1))
    b = gmp.floodlight_url("1", "t", "c", rng=random.Random(2))
    assert a != b


def test_conversion_needs_exactly_one_identifier_and_utc_time():
    c = gmp.conversion(activity_id=1, config_id=2, ordinal="o1", when=NOW, gclid="g")
    assert c["timestampMicros"] == str(int(NOW.timestamp() * 1_000_000))
    with pytest.raises(ValueError):
        gmp.conversion(activity_id=1, config_id=2, ordinal="o1", when=NOW)
    with pytest.raises(ValueError):
        gmp.conversion(activity_id=1, config_id=2, ordinal="o1", when=datetime(2026, 1, 1), gclid="g")


def test_batchinsert_dedupes_and_requires_encryption_info():
    rows = [gmp.conversion(activity_id=1, config_id=2, ordinal="o1", when=NOW, gclid="g")] * 2
    assert len(gmp.batchinsert_body(rows)["conversions"]) == 1
    enc = [gmp.conversion(activity_id=1, config_id=2, ordinal="o2", when=NOW, encryptedUserId="e")]
    with pytest.raises(ValueError):
        gmp.batchinsert_body(enc)


def test_partial_failures_are_read_per_row():
    resp = {"hasFailures": True, "status": [
        {"conversion": {"ordinal": "o1"}, "errors": []},
        {"conversion": {"ordinal": "o2"}, "errors": [{"code": "NOT_FOUND", "message": "click not found"}]}]}
    assert gmp.failed_rows(resp) == [("o2", "NOT_FOUND", "click not found")]


def test_dv360_line_item_needs_eu_political_declaration():
    plan = gmp.LineItemPlan("UK prospecting", 5_000_000_000, date(2027, 1, 5), date(2027, 1, 31), 2.5)
    with pytest.raises(ValueError):
        gmp.dv360_line_item("a", "c", "io", plan, eu_political_ads=None)
    li = gmp.dv360_line_item("a", "c", "io", plan, eu_political_ads=None,
                             advertiser_declaration="DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING")
    assert li["entityStatus"] == "ENTITY_STATUS_DRAFT"
    assert li["bidStrategy"]["fixedBid"]["bidAmountMicros"] == "2500000"
    assert li["frequencyCap"]["maxImpressions"] == 3


# ---------------------------------------------------------------- A4 Amazon Ads + AMC
def test_report_request_rejects_ranges_over_31_days():
    with pytest.raises(ValueError):
        amz.sp_campaign_report_request(date(2026, 10, 1), date(2026, 11, 15))


def test_async_report_polls_until_completed_with_backoff():
    rows = [{"cost": 50.0, "sales14d": 200.0, "clicks": 100, "date": "2026-12-01"}]
    states = iter(["PENDING", "PROCESSING", "COMPLETED"])
    sleeps = []

    def transport(method, path, body):
        if method == "POST":
            return {"reportId": "r1", "status": "PENDING"}
        if method == "GET":
            s = next(states)
            return {"status": s, "url": "https://example/r1.json.gz"} if s == "COMPLETED" else {"status": s}
        return {"bytes": gzip.compress(json.dumps(rows).encode())}

    out = amz.run_report(transport, {}, sleep=sleeps.append)
    assert out == rows and sleeps == [5.0, 10.0]
    assert amz.kpis(out) == {"cost": 50.0, "sales": 200.0, "acos": 0.25, "roas": 4.0, "cpc": 0.5}


def test_failed_report_raises():
    def transport(method, path, body):
        return {"reportId": "r"} if method == "POST" else {"status": "FAILED", "failureReason": "bad column"}
    with pytest.raises(RuntimeError, match="bad column"):
        amz.run_report(transport, {}, sleep=lambda s: None)


def test_amc_path_to_conversion_and_threshold_suppression():
    con = amz.synthetic_amc()
    paths = {r["path"]: r for r in amz.amc_query(con, amz.PATH_TO_CONVERSION).rows}
    assert paths["DSP + Sponsored Products"]["conv_rate"] > paths["DSP only"]["conv_rate"]
    detailed = amz.amc_query(con, amz.BY_POSTCODE_AND_DEVICE)
    assert detailed.filtered > len(detailed.rows)           # detail kills rows
    assert all(r["users"] >= amz.AMC_MIN_USERS for r in detailed.rows)
    assert detailed.filtered_summary and detailed.filtered_summary["users"] >= amz.AMC_MIN_USERS


def test_amc_audience_minimum():
    con = amz.synthetic_amc()
    ok, n = amz.audience_ok(con, "SELECT user_id FROM sponsored_ads_traffic")
    assert ok and n >= 2_000
    ok, _ = amz.audience_ok(con, "SELECT user_id FROM amazon_attributed_events_by_conversion_time WHERE asin='B0LAB0001'")
    assert not ok


# ---------------------------------------------------------------- A5 TikTok + fan-out
def _purchase(**kw):
    base = dict(order_id="ORD-1", event_time=1_797_595_200, currency="GBP", value=89.5,
                items=[{"sku": "S1", "qty": 1, "price": 89.5}], email=" Jane@Example.co.uk ",
                phone="+447700900123", ip="203.0.113.7", user_agent="UA", ttclid="E.C.P.x")
    base.update(kw)
    return tt.Purchase(**base)


def test_tiktok_event_shape_and_hashing():
    e = tt.tiktok_event(_purchase())
    assert e["event"] == "CompletePayment" and e["event_id"] == "purchase-ORD-1"
    assert e["user"]["email"] == tt.sha256_hex("jane@example.co.uk")
    assert e["user"]["phone"] == tt.sha256_hex("+447700900123")
    assert "ttclid" in tt.match_keys(e)


def test_already_hashed_values_are_not_double_hashed():
    h = tt.sha256_hex("jane@example.co.uk")
    assert tt.tiktok_event(_purchase(email=h))["user"]["email"] == h


def test_tiktok_request_batches_and_requires_pixel():
    evts = [tt.tiktok_event(_purchase(order_id=str(i))) for i in range(120)]
    bodies = tt.tiktok_request("PIXEL123", evts, test_event_code="TEST1")
    assert [len(b["data"]) for b in bodies] == [50, 50, 20] and bodies[0]["event_source"] == "web"
    with pytest.raises(ValueError):
        tt.tiktok_request("", evts)


def test_dedupe_keeps_first_merges_cross_channel_and_resets_after_48h():
    eid = "purchase-ORD-1"
    stream = [tt.Received("pixel", "CompletePayment", eid, 0, {"ttp": "c"}),
              tt.Received("server", "CompletePayment", eid, 120, {"email": "h"}),
              tt.Received("pixel", "CompletePayment", eid, 300, {}),
              tt.Received("server", "CompletePayment", eid, 49 * 3600, {})]
    out = tt.dedupe(stream)
    assert len(out) == 2
    assert out[0]["outcome"] == "merged" and set(out[0]["fields"]) == {"ttp", "email"}
    assert out[0]["dropped"] == ["pixel"]


def test_fan_out_platform_differences_and_consent_gate():
    out = tt.fan_out(_purchase())
    assert out["meta"]["event_name"] == "Purchase" and out["tiktok"]["event"] == "CompletePayment"
    meta_ph = out["meta"]["user_data"]["ph"][0]
    google_ph = out["google"]["userIdentifiers"][1]["hashedPhoneNumber"]
    assert meta_ph == tt.sha256_hex("447700900123") and google_ph == tt.sha256_hex("+447700900123")
    assert out["google"]["conversionDateTime"] == "2026-12-18 12:00:00+00:00"
    denied = tt.fan_out(_purchase(consent_ads=False))
    assert denied["meta"] is None and denied["tiktok"] is None
    assert denied["google"]["consent"]["adUserData"] == "DENIED"


# ---------------------------------------------------------------- A6 identity + clean room
def test_sha256_emails_are_reidentifiable():
    emails = [f"p{i}@example.com" for i in range(100)]
    leaked = [cr.sha256(e) for e in emails[:10]]
    assert len(cr.dictionary_attack(leaked, emails)) == 10


def test_partner_encoded_ids_differ_but_translate_via_provider():
    idp = cr.IdentityProvider(b"k", random.Random(1))
    idp.onboard_partner("a")
    idp.onboard_partner("b")
    universe = [f"p{i}@example.com" for i in range(50)]
    a_id, b_id = idp.resolve("p7@example.com", "a"), idp.resolve("p7@example.com", "b")
    assert a_id != b_id and idp.resolve(" P7@example.com", "a") == a_id
    assert idp.translate(a_id, "a", "b", universe) == b_id


def test_clean_room_thresholds_allowlist_and_lift():
    emails, retailer, publisher, holdout, exposed, converters = cr.synthetic_world()
    room = cr.CleanRoom(min_people=50)
    assert room.overlap(retailer, publisher) > 1_000
    assert room.overlap(set(list(retailer)[:10]), retailer) is None
    rows = {r["campaign"]: r for r in room.lift(exposed, holdout, converters)}
    assert rows["Tiny_Test_Campaign"]["suppressed"] is True
    assert rows["Winter_Sale_Video"]["lift"] > 0
    with pytest.raises(PermissionError):
        room.check_query("overlap", "select email from customers")
    with pytest.raises(PermissionError):
        room.check_query("export_rows")


def test_differential_privacy_noise_is_bounded_and_nonzero():
    room = cr.CleanRoom(min_people=1, epsilon=1.0, rng=random.Random(3))
    a = set(range(1_000))
    vals = [room.overlap(a, a) for _ in range(200)]
    assert len(set(vals)) > 1
    assert abs(sum(vals) / len(vals) - 1_000) < 1.0

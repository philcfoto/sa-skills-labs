"""Tests for the Python labs. Run from repo root:  pytest labs/python -q"""

from __future__ import annotations

import json
import time
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

import labs.shared.mock_api.app as mock
from labs.python.src import analysis, conversions, hashing, portfolio_fx, webhooks
from labs.python.src.api_client import ApiError, LabApiClient


@pytest.fixture()
def client():
    mock._hits.clear()
    mock._flaky_calls.clear()
    return LabApiClient(client=TestClient(mock.app), sleep=lambda s: None)


# ---------------------------------------------------------------- P1 API client
def test_cursor_pagination_returns_every_contact(client):
    got = list(client.iter_contacts(brand_id=1, page_size=37))
    expected = [c for c in mock.CONTACTS if c["brand_id"] == "1"]
    assert len(got) == len(expected)
    assert len({c["contact_id"] for c in got}) == len(got)  # no duplicates across pages


def test_page_pagination(client):
    assert len(list(client.iter_products(per_page=13))) == len(mock.PRODUCTS)


def test_retries_on_503_then_succeeds(client):
    body = client.request("GET", "/v1/flaky", params={"key": "t1", "failures": 2}).json()
    assert body["ok"] and client.retries_made == 2


def test_gives_up_after_max_retries(client):
    client.max_retries = 1
    with pytest.raises(ApiError) as e:
        client.request("GET", "/v1/flaky", params={"key": "t2", "failures": 5})
    assert e.value.status == 503


def test_rate_limit_429_honours_retry_after(client, monkeypatch):
    monkeypatch.setattr(mock, "RATE_LIMIT", 2)
    waits = []

    def fake_sleep(seconds):          # "waiting" lets the rate-limit window pass
        waits.append(seconds)
        mock._hits.clear()

    client.sleep = fake_sleep
    for _ in range(3):
        client.request("GET", "/v1/products")
    assert client.retries_made == 1 and waits and waits[0] >= 1  # used the Retry-After header


def test_bad_key_is_not_retried():
    c = LabApiClient(client=TestClient(mock.app), api_key="wrong", sleep=lambda s: None)
    with pytest.raises(ApiError) as e:
        c.request("GET", "/v1/products")
    assert e.value.status == 401 and c.retries_made == 0


def test_idempotency_key_replays(client):
    a = client.track("Order Completed", "U1", {"value": 10}, idempotency_key="abc-123")
    b = client.track("Order Completed", "U1", {"value": 10}, idempotency_key="abc-123")
    assert a["status"] == 202 and b["status"] == 200 and b["replayed"]
    assert a["message_id"] == b["message_id"]


# ---------------------------------------------------------------- P2 hashing
def test_email_normalisation_changes_the_hash():
    assert hashing.normalise_email("  Jane.Doe@Example.COM ") == "jane.doe@example.com"
    assert hashing.sha256("jane.doe@example.com") != hashing.sha256("Jane.Doe@Example.COM")


def test_gmail_rules_for_google_only():
    assert hashing.normalise_email("Jane.Doe+promo@gmail.com", google_gmail_rules=True) == "janedoe@gmail.com"
    assert hashing.normalise_email("Jane.Doe+promo@gmail.com") == "jane.doe+promo@gmail.com"


@pytest.mark.parametrize("raw,expected", [("07700 900123", "447700900123"), ("+44 7700 900123", "447700900123"),
                                          ("0044 7700 900123", "447700900123")])
def test_uk_phone_normalisation(raw, expected):
    assert hashing.normalise_phone(raw) == expected
    assert hashing.to_e164(raw) == "+" + expected


def test_meta_user_data_hashes_pii_but_not_fbp():
    ud = hashing.meta_user_data(email="a@b.com", fbp="fb.1.1.1", client_ip="1.2.3.4")
    assert len(ud["em"][0]) == 64 and ud["fbp"] == "fb.1.1.1" and ud["client_ip_address"] == "1.2.3.4"


# ---------------------------------------------------------------- P3 conversions → mocks
def test_conversions_accepted_by_meta_and_google_mocks():
    res = conversions.send(conversions.SAMPLE_ORDER, client=TestClient(mock.app), event_id="evt-1")
    assert res["meta"]["status"] == 200 and res["meta"]["events_received"] == 1
    assert res["meta"]["messages"] == []                       # no hashing / EMQ / dedupe warnings
    assert res["google_ads"]["status"] == 200
    assert "partialFailureError" not in res["google_ads"]


def test_meta_mock_flags_unhashed_email():
    c = TestClient(mock.app)
    r = c.post("/mock/meta/v26.0/1/events", params={"access_token": "x"},
               json={"data": [{"event_name": "Purchase", "event_time": int(time.time()), "action_source": "website",
                               "event_source_url": "https://x", "event_id": "1",
                               "user_data": {"em": ["jane@example.com"], "fbp": "fb.1"}}]})
    assert any("SHA-256" in m for m in r.json()["messages"])


# ---------------------------------------------------------------- P4 webhooks
def _signed(body: dict, ts: int | None = None) -> tuple[bytes, str]:
    raw = json.dumps(body, separators=(",", ":")).encode()
    ts = ts or int(time.time())
    return raw, f"t={ts},v1={webhooks.compute_signature(raw, ts)}"


def test_webhook_valid_then_duplicate():
    webhooks.SEEN_EVENT_IDS.clear()
    c = TestClient(webhooks.app)
    raw, sig = _signed({"id": "evt_1", "type": "order.created"})
    assert c.post("/webhooks/orders", content=raw, headers={"X-Lab-Signature": sig}).json() == \
        {"received": True, "duplicate": False}
    assert c.post("/webhooks/orders", content=raw, headers={"X-Lab-Signature": sig}).json()["duplicate"]


def test_webhook_rejects_tampered_and_stale():
    c = TestClient(webhooks.app)
    raw, sig = _signed({"id": "evt_2"})
    assert c.post("/webhooks/orders", content=raw + b" ", headers={"X-Lab-Signature": sig}).status_code == 401
    raw, sig = _signed({"id": "evt_3"}, ts=int(time.time()) - 3600)
    assert c.post("/webhooks/orders", content=raw, headers={"X-Lab-Signature": sig}).status_code == 401


def test_mock_sample_webhook_verifies_with_lab_code():
    c = TestClient(mock.app)
    s = c.get("/v1/webhooks/sample", headers={"X-API-Key": "lab-key"}).json()
    assert webhooks.verify(s["raw_body"].encode(), s["headers"]["X-Lab-Signature"])


# ---------------------------------------------------------------- P5 analysis
def test_campaign_kpis_and_rfm():
    d = analysis.load()
    k = analysis.campaign_kpis(d)
    assert len(k) == len(d["campaigns"]) and (k["ctr_pct"] >= 0).all()
    r = analysis.rfm(d)
    assert set(r["R"]).issubset({1, 2, 3, 4, 5}) and r["segment"].notna().all()
    assert "RFM segments" in analysis.report()


# ---------------------------------------------------------------- P6 portfolio
def test_pence_conversion_and_fx():
    res = portfolio_fx.value_in_gbp(
        [{"symbol": "VOD.L", "price": 100, "currency": "GBX"}, {"symbol": "AAPL", "price": 127, "currency": "USD"}],
        {"USD": 1.27}, {"VOD.L": 10, "AAPL": 1})
    assert res["total_gbp"] == Decimal("110.00")  # 10 × £1.00 + 1 × £100.00


def test_portfolio_against_mock(client):
    assert portfolio_fx.run(client)["total_gbp"] > 0

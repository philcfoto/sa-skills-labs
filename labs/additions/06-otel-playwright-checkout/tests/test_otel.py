import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from service import telemetry  # noqa: E402

EXPORTER = InMemorySpanExporter()
READER = InMemoryMetricReader()
telemetry.configure(span_exporter=EXPORTER, metric_reader=READER)

from service.app import create_app  # noqa: E402

client = TestClient(create_app())
CART = {"lines": [{"sku": "trail-jacket", "qty": 1}, {"sku": "wool-socks", "qty": 2}]}


@pytest.fixture(autouse=True)
def clear():
    EXPORTER.clear()


def spans_by_name():
    return {s.name: s for s in EXPORTER.get_finished_spans()}


def test_successful_checkout_produces_one_trace_with_child_spans():
    r = client.post("/api/checkout", json=CART)
    assert r.status_code == 200 and r.json()["amount"] == 157.0
    spans = spans_by_name()
    for name in ("checkout.process", "inventory.reserve", "payment.authorise"):
        assert name in spans, name
    trace_ids = {s.context.trace_id for s in EXPORTER.get_finished_spans()}
    assert len(trace_ids) == 1
    assert format(next(iter(trace_ids)), "032x") == r.json()["trace_id"]
    assert spans["payment.authorise"].parent.span_id == spans["checkout.process"].context.span_id
    assert spans["checkout.process"].attributes["app.order.amount"] == 157.0
    assert spans["checkout.process"].resource.attributes["service.name"] == "checkout"


def test_payment_failure_marks_spans_as_errors_and_records_exception():
    r = client.post("/api/checkout?fail=payment", json=CART)
    assert r.status_code == 402
    spans = spans_by_name()
    assert spans["payment.authorise"].status.status_code == StatusCode.ERROR
    assert any(e.name == "exception" for e in spans["payment.authorise"].events)
    assert spans["checkout.process"].status.status_code == StatusCode.ERROR


def test_incoming_w3c_traceparent_is_continued():
    trace_id = "4bf92f3577b34da6a3ce929d0e0e4736"
    client.post("/api/checkout", json=CART, headers={"traceparent": f"00-{trace_id}-00f067aa0ba902b7-01"})
    assert {format(s.context.trace_id, "032x") for s in EXPORTER.get_finished_spans()} == {trace_id}


def test_no_raw_pii_on_spans():
    client.post("/api/checkout", json={**CART, "email_hash": "a" * 64})
    for s in EXPORTER.get_finished_spans():
        assert not any("@" in str(v) for v in s.attributes.values())


def test_business_metrics_emitted():
    client.post("/api/checkout", json=CART)
    names = set()
    for rm in READER.get_metrics_data().resource_metrics:
        for sm in rm.scope_metrics:
            names.update(m.name for m in sm.metrics)
    assert {"checkout.completed", "checkout.revenue", "checkout.duration"} <= names

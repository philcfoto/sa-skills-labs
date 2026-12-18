import json
import os
import sys
import time
from pathlib import Path

import pytest

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "src"))
os.environ.setdefault("AWS_DEFAULT_REGION", "eu-west-2")

from pipeline.core import WebhookError, normalise, sign, to_ndjson, verify_signature  # noqa: E402

SECRET = "test-secret"


def body(**over):
    b = {"id": "evt_1", "type": "order.created", "created_at": "2026-12-18T10:00:00Z", "data": {"order_id": 1}}
    b.update(over)
    return json.dumps(b).encode()


def signed_headers(raw: bytes, secret=SECRET, ts=None):
    ts = str(int(time.time())) if ts is None else ts
    return {"x-webhook-timestamp": ts, "x-webhook-signature": sign(secret, ts, raw)}


def test_signature_valid_tampered_and_replayed():
    raw = body()
    h = signed_headers(raw)
    verify_signature(SECRET, h["x-webhook-timestamp"], h["x-webhook-signature"], raw)
    with pytest.raises(WebhookError, match="bad signature"):
        verify_signature(SECRET, h["x-webhook-timestamp"], h["x-webhook-signature"], raw + b" ")
    old = signed_headers(raw, ts=str(int(time.time()) - 3600))
    with pytest.raises(WebhookError, match="replay"):
        verify_signature(SECRET, old["x-webhook-timestamp"], old["x-webhook-signature"], raw)


def test_validation_errors_map_to_http_status():
    with pytest.raises(WebhookError) as e:
        normalise(b"{not json", "shopify")
    assert e.value.status == 400
    with pytest.raises(WebhookError) as e:
        normalise(body(type="cart.exploded"), "shopify")
    assert e.value.status == 422


def test_partitioning_and_dedupe():
    e1 = normalise(body(), "shopify")
    e2 = normalise(body(id="evt_2", type="message.clicked"), "klaviyo")
    files = to_ndjson([e1, e1, e2])  # e1 delivered twice
    assert set(files) == {"source=shopify/event_type=order.created/dt=2026-12-18", "source=klaviyo/event_type=message.clicked/dt=2026-12-18"}
    assert files["source=shopify/event_type=order.created/dt=2026-12-18"].count("\n") == 1


def test_local_app_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("WEBHOOK_SECRET", SECRET)
    monkeypatch.setenv("LANDING_DIR", str(tmp_path))
    monkeypatch.setenv("BATCH_SECONDS", "0.1")
    sys.modules.pop("local_app", None)
    import local_app
    from fastapi.testclient import TestClient

    client = TestClient(local_app.app)
    raw = body()
    assert client.post("/webhooks/shopify", content=raw, headers=signed_headers(raw)).status_code == 202
    assert client.post("/webhooks/shopify", content=raw, headers={"x-webhook-timestamp": "1", "x-webhook-signature": "x"}).status_code == 401
    for _ in range(30):
        files = list(tmp_path.rglob("*.ndjson"))
        if files:
            break
        time.sleep(0.1)
    assert files and "dt=2026-12-18" in str(files[0])


class FakeSQS:
    def __init__(self):
        self.sent = []

    def send_message(self, **kw):
        self.sent.append(kw)


class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, **kw):
        self.objects[kw["Key"]] = kw["Body"]


def test_lambda_ingest_then_process(monkeypatch):
    import lambda_ingest
    import lambda_process

    sqs, s3 = FakeSQS(), FakeS3()
    monkeypatch.setattr(lambda_ingest, "_sqs", sqs)
    monkeypatch.setattr(lambda_ingest, "_secret", lambda: SECRET)
    monkeypatch.setattr(lambda_process, "_s3", s3)
    monkeypatch.setenv("QUEUE_URL", "https://sqs.example/q")
    monkeypatch.setenv("BUCKET", "landing-bucket")

    raw = body()
    res = lambda_ingest.handler({"body": raw.decode(), "headers": signed_headers(raw), "pathParameters": {"source": "shopify"}}, None)
    assert res["statusCode"] == 202 and len(sqs.sent) == 1

    records = [{"messageId": "m1", "body": sqs.sent[0]["MessageBody"]}, {"messageId": "m2", "body": "garbage"}]
    out = lambda_process.handler({"Records": records}, None)
    assert out == {"batchItemFailures": [{"itemIdentifier": "m2"}]}  # only the bad message is retried
    assert len(s3.objects) == 1 and next(iter(s3.objects)).startswith("landing/source=shopify/")


def test_terraform_parses_and_follows_guardrails():
    import hcl2

    main = hcl2.loads((LAB / "terraform/modules/webhook_pipeline/main.tf").read_text())
    resources = {}
    for block in main["resource"]:
        for rtype, named in block.items():
            # newer python-hcl2 versions keep the quotes on block labels
            resources.setdefault(rtype.strip('"'), []).extend(k.strip('"') for k in named)
    for required in ["aws_s3_bucket_public_access_block", "aws_s3_bucket_server_side_encryption_configuration", "aws_sqs_queue", "aws_cloudwatch_metric_alarm", "aws_secretsmanager_secret"]:
        assert required in resources, required
    assert set(resources["aws_sqs_queue"]) == {"events", "dlq"}
    for f in (LAB / "terraform").rglob("*.tf"):
        hcl2.loads(f.read_text())  # every file is valid HCL

"""Send a correctly signed test webhook to the local stack: python src/send_test_webhook.py"""
import json
import sys
import time
import urllib.request
import uuid

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from pipeline.core import sign  # noqa: E402

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/webhooks/shopify"
secret = sys.argv[2] if len(sys.argv) > 2 else "dev-secret-change-me"
body = json.dumps({"id": str(uuid.uuid4()), "type": "order.created", "created_at": "2026-12-18T10:00:00Z", "data": {"order_id": 1001, "total": 129.0}}).encode()
ts = str(int(time.time()))
req = urllib.request.Request(url, data=body, method="POST", headers={"content-type": "application/json", "x-webhook-timestamp": ts, "x-webhook-signature": sign(secret, ts, body)})
print(urllib.request.urlopen(req).read().decode())

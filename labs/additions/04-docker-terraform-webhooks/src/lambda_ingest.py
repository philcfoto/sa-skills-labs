"""AWS Lambda behind API Gateway (HTTP API, payload v2): verify, normalise, enqueue to SQS."""
import base64
import json
import os

import boto3

from pipeline.core import WebhookError, normalise, verify_signature

_sqs = boto3.client("sqs")
_secrets = boto3.client("secretsmanager")
_secret_cache: dict[str, str] = {}


def _secret() -> str:
    arn = os.environ["WEBHOOK_SECRET_ARN"]
    if arn not in _secret_cache:
        _secret_cache[arn] = _secrets.get_secret_value(SecretId=arn)["SecretString"]
    return _secret_cache[arn]


def handler(event, context):
    body = event.get("body") or ""
    raw = base64.b64decode(body) if event.get("isBase64Encoded") else body.encode()
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    source = event.get("pathParameters", {}).get("source", "unknown")
    try:
        verify_signature(_secret(), headers.get("x-webhook-timestamp"), headers.get("x-webhook-signature"), raw)
        e = normalise(raw, source)
    except WebhookError as err:
        return {"statusCode": err.status, "body": json.dumps({"error": str(err)})}
    _sqs.send_message(
        QueueUrl=os.environ["QUEUE_URL"],
        MessageBody=json.dumps(e.__dict__),
        MessageAttributes={"event_type": {"DataType": "String", "StringValue": e.event_type}},
    )
    # Acknowledge fast: vendors retry on slow or non-2xx responses.
    return {"statusCode": 202, "body": json.dumps({"accepted": e.event_id})}

"""AWS Lambda triggered by SQS: batch events into partitioned NDJSON in S3. Partial batch failures are reported."""
import json
import os
import uuid

import boto3

from pipeline.core import Event, to_ndjson

_s3 = boto3.client("s3")


def handler(event, context):
    events, failures = [], []
    for record in event["Records"]:
        try:
            events.append(Event(**json.loads(record["body"])))
        except Exception:  # malformed message → retried, then dead-lettered
            failures.append({"itemIdentifier": record["messageId"]})
    for partition, body in to_ndjson(events).items():
        _s3.put_object(
            Bucket=os.environ["BUCKET"],
            Key=f"landing/{partition}/{uuid.uuid4()}.ndjson",
            Body=body.encode(),
            ContentType="application/x-ndjson",
        )
    return {"batchItemFailures": failures}

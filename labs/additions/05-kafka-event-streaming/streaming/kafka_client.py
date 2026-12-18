"""The same producer/consumer against a real Kafka API (Redpanda via docker compose, Confluent Cloud, MSK).

    docker compose up -d
    python -m streaming.kafka_client produce --n 200
    python -m streaming.kafka_client consume
"""
from __future__ import annotations

import argparse
import json
import os
import random
import uuid
from datetime import datetime, timezone

from .schema_registry import SchemaError, load_default_registry

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "localhost:19092")
TOPIC = "orders.created"


def produce(n: int) -> None:
    from confluent_kafka import Producer

    reg = load_default_registry()
    # Idempotent producer: retries can't create duplicates or reorder within a partition.
    p = Producer({"bootstrap.servers": BOOTSTRAP, "enable.idempotence": True, "acks": "all", "linger.ms": 20})
    for _ in range(n):
        customer = f"c{random.randint(1, 50)}"
        event = {"event_id": str(uuid.uuid4()), "customer_id": customer, "order_id": str(uuid.uuid4())[:8], "total_gbp": round(random.uniform(10, 250), 2), "occurred_at": datetime.now(timezone.utc).isoformat()}
        reg.validate(f"{TOPIC}-value", event)
        p.produce(TOPIC, key=customer, value=json.dumps(event))
        p.poll(0)
    p.flush()
    print(f"produced {n} events to {TOPIC}")


def consume() -> None:
    from confluent_kafka import Consumer, Producer

    reg = load_default_registry()
    c = Consumer({"bootstrap.servers": BOOTSTRAP, "group.id": "cdp-profile-builder", "auto.offset.reset": "earliest", "enable.auto.commit": False})
    dlq = Producer({"bootstrap.servers": BOOTSTRAP})
    c.subscribe([TOPIC])
    totals: dict[str, float] = {}
    try:
        while True:
            msg = c.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                print("error:", msg.error())
                continue
            try:
                event = json.loads(msg.value())
                reg.validate(f"{TOPIC}-value", event)
                totals[event["customer_id"]] = totals.get(event["customer_id"], 0) + event["total_gbp"]
                print(f"p{msg.partition()}@{msg.offset()} {event['customer_id']} total={totals[event['customer_id']]:.2f}")
            except (json.JSONDecodeError, SchemaError) as e:
                dlq.produce(f"{TOPIC}.dlq", key=msg.key(), value=json.dumps({"error": str(e)}))
            c.commit(msg, asynchronous=False)
    except KeyboardInterrupt:
        pass
    finally:
        c.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["produce", "consume"])
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args()
    produce(a.n) if a.cmd == "produce" else consume()

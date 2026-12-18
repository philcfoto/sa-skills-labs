# Lab 05 · Event streaming with Kafka / Redpanda (skill 8)

> Shows the real-time CDP pattern: keyed order events on a partitioned log, schema-validated, consumed by a group that builds profiles and fires "became VIP" triggers, with replay.

## The customer problem
Batch audiences are hours late. The brand wants to message a customer the moment they cross a spend threshold, and to replay history when a new use case appears, without losing ordering per customer.

## Architecture
```mermaid
flowchart LR
  P[Producers<br/>checkout · webhooks] -->|key = customer_id<br/>idempotent, acks=all| T[(orders.created<br/>6 partitions)]
  SR[Schema registry<br/>BACKWARD compat] -.-> P
  T --> G([consumer group<br/>cdp-profile-builder])
  G -->|valid| S[profile state]
  G -->|invalid| DLQ[(orders.created.dlq)]
  S -->|threshold crossed| TR[(messaging.triggers)] --> ESP[ESP / SMS]
```

## What this proves
- Topics, partitions, offsets, consumer groups and rebalancing, plus **replay** via `seek_to_beginning`
- **Kafka's murmur2 partitioner**, ported byte-for-byte and verified against Apache Kafka's own test vectors
- Schema registry semantics: validation + **backward compatibility** checks
- Processing guarantees: idempotent on `event_id`, commit **after** side effects, poison messages to a DLQ
- Real broker path: `docker compose up` (Redpanda + Console) and `streaming/kafka_client.py` (confluent-kafka)

## Run it
```bash
cd labs/additions/05-kafka-event-streaming
pytest -q tests                                     # 5 tests (+1 integration test when KAFKA_BOOTSTRAP is set)
docker compose up -d                                # Redpanda on :19092, Console on http://localhost:8081
pip install confluent-kafka
python -m streaming.kafka_client produce --n 500 && python -m streaming.kafka_client consume
KAFKA_BOOTSTRAP=localhost:19092 pytest -q tests     # include the integration test
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Managed options | Confluent Cloud, AWS MSK, Azure Event Hubs (Kafka API), Redpanda Cloud |
| Schemas | Avro/Protobuf with a registry; compatibility enforced in CI |
| Exactly-once | Transactions for read-process-write, or idempotent sinks |
| Operations | Alert on consumer lag; DLQ triage runbook; retention sized for replay needs |

## Interview talking points
- "Kafka vs a queue: Kafka keeps the log, so a new consumer can replay last month; a queue forgets on consume."
- "Ordering is per partition, so I key by customer to keep each customer's events in order."

import copy
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from streaming.memory_broker import MemoryBroker  # noqa: E402
from streaming.partitioner import murmur2, partition_for  # noqa: E402
from streaming.processor import OrderProcessor  # noqa: E402
from streaming.schema_registry import SchemaError, load_default_registry  # noqa: E402


def order(i, customer="c1", total=100.0):
    return {"event_id": f"evt-{i:06d}", "customer_id": customer, "order_id": f"o{i}", "total_gbp": total, "occurred_at": "2026-12-18T10:00:00Z"}


@pytest.fixture
def broker():
    b = MemoryBroker()
    b.create_topic("orders.created", 6)
    b.create_topic("orders.created.dlq", 1)
    b.create_topic("messaging.triggers", 6)
    return b


def test_murmur2_matches_java_client():
    # Vectors from Apache Kafka's UtilsTest.testMurmur2
    assert murmur2(b"21") == -973932308
    assert murmur2(b"foobar") == -790332482
    assert murmur2(b"a-little-bit-long-string") == -985981536
    assert murmur2(b"a-little-bit-longer-string") == -1486304829
    assert murmur2(b"lkjh234lh9fiuh90y23oiuhsafujhadof229phr9h19h89h8") == -58897971
    assert murmur2(b"abc") == 479470107


def test_same_key_same_partition_preserves_order(broker):
    msgs = [broker.produce("orders.created", "c42", order(i, "c42")) for i in range(10)]
    assert len({m.partition for m in msgs}) == 1
    assert [m.offset for m in msgs] == list(range(10))


def test_schema_registry_validation_and_compatibility():
    reg = load_default_registry()
    reg.validate("orders.created-value", order(1))
    with pytest.raises(SchemaError):
        reg.validate("orders.created-value", {**order(1), "total_gbp": -5})
    v1 = reg.subjects["orders.created-value"][0]
    v2_ok = copy.deepcopy(v1)
    v2_ok["properties"]["channel"] = {"type": "string"}  # new optional field
    assert reg.register("orders.created-value", v2_ok) == 2
    v3_bad = copy.deepcopy(v2_ok)
    v3_bad["required"] = v3_bad["required"] + ["channel"]  # new required field breaks old data
    with pytest.raises(SchemaError, match="backward"):
        reg.register("orders.created-value", v3_bad)


def test_processor_dlq_idempotency_and_triggers(broker):
    for i in range(4):
        broker.produce("orders.created", "c1", order(i, "c1", 150.0))
    broker.produce("orders.created", "c1", order(2, "c1", 150.0))  # duplicate delivery of evt-000002
    broker.produce("orders.created", "c2", {"customer_id": "c2", "bad": True})  # schema violation

    proc = OrderProcessor(broker, load_default_registry())
    assert proc.run_once() == 6
    assert proc.state["c1"].orders == 4 and proc.state["c1"].lifetime_gbp == 600.0
    assert sum(len(p) for p in broker.topics["orders.created.dlq"]) == 1
    triggers = [m.value for p in broker.topics["messaging.triggers"] for m in p]
    assert triggers == [{"trigger": "became_vip", "customer_id": "c1", "lifetime_gbp": 600.0}]
    assert broker.lag(proc.group, proc.topic) == 0
    assert proc.run_once() == 0  # offsets committed: nothing re-read


def test_consumer_group_rebalance_and_replay(broker):
    for i in range(60):
        broker.produce("orders.created", f"c{i}", order(i, f"c{i}"))
    g, t = "analytics", "orders.created"
    broker.join(g, t, "a")
    broker.join(g, t, "b")
    pa, pb = broker.assignment(g, t, "a"), broker.assignment(g, t, "b")
    assert set(pa) | set(pb) == set(range(6)) and not set(pa) & set(pb)
    broker.leave(g, t, "b")
    assert broker.assignment(g, t, "a") == list(range(6))  # a takes over b's partitions
    for m in broker.poll(g, t, "a"):
        broker.commit(g, m)
    assert broker.lag(g, t) == 0
    broker.seek_to_beginning(g, t)  # Kafka retains events: a new use case can replay history
    assert broker.lag(g, t) == 60


@pytest.mark.skipif(not os.environ.get("KAFKA_BOOTSTRAP"), reason="set KAFKA_BOOTSTRAP to run against Redpanda/Kafka")
def test_real_broker_roundtrip():
    from confluent_kafka.admin import AdminClient

    md = AdminClient({"bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"]}).list_topics(timeout=10)
    assert "orders.created" in md.topics

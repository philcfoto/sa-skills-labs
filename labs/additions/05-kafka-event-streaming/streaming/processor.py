"""Real-time CDP processor: consume order events, update per-customer state, trigger messaging.

Patterns shown:
  * validate against the registry, route bad records to a dead-letter topic (never block the partition)
  * idempotent processing keyed on event_id (Kafka delivers at least once)
  * commit offsets only AFTER side effects succeed
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .memory_broker import MemoryBroker
from .schema_registry import SchemaError, SchemaRegistry

VIP_THRESHOLD_GBP = 500.0


@dataclass
class CustomerState:
    lifetime_gbp: float = 0.0
    orders: int = 0
    is_vip: bool = False


@dataclass
class OrderProcessor:
    broker: MemoryBroker
    registry: SchemaRegistry
    group: str = "cdp-profile-builder"
    topic: str = "orders.created"
    dlq_topic: str = "orders.created.dlq"
    trigger_topic: str = "messaging.triggers"
    state: dict[str, CustomerState] = field(default_factory=dict)
    processed_ids: set[str] = field(default_factory=set)

    def handle(self, msg) -> None:
        try:
            self.registry.validate(f"{self.topic}-value", msg.value)
        except SchemaError as e:
            self.broker.produce(self.dlq_topic, msg.key, {"error": str(e), "original": msg.value, "source_offset": msg.offset})
            return
        if msg.value["event_id"] in self.processed_ids:
            return  # duplicate delivery: already applied
        s = self.state.setdefault(msg.value["customer_id"], CustomerState())
        was_vip = s.is_vip
        s.lifetime_gbp += msg.value["total_gbp"]
        s.orders += 1
        s.is_vip = s.lifetime_gbp >= VIP_THRESHOLD_GBP
        if s.is_vip and not was_vip:
            self.broker.produce(self.trigger_topic, msg.value["customer_id"], {"trigger": "became_vip", "customer_id": msg.value["customer_id"], "lifetime_gbp": round(s.lifetime_gbp, 2)})
        self.processed_ids.add(msg.value["event_id"])

    def run_once(self, member: str = "worker-1") -> int:
        self.broker.join(self.group, self.topic, member)
        batch = self.broker.poll(self.group, self.topic, member)
        for msg in batch:
            self.handle(msg)
            self.broker.commit(self.group, msg)  # after the side effect
        return len(batch)

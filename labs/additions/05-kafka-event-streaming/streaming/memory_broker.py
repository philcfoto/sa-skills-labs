"""An in-memory stand-in for Kafka, good enough to demonstrate (and test) the core semantics:
partitioned append-only logs, retention-based replay, consumer groups with committed offsets,
and partition rebalancing across group members. Swap for confluent-kafka against Redpanda for the real thing.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .partitioner import partition_for


@dataclass(frozen=True)
class Message:
    topic: str
    partition: int
    offset: int
    key: str
    value: dict


class MemoryBroker:
    def __init__(self):
        self.topics: dict[str, list[list[Message]]] = {}
        self.committed: dict[tuple[str, str, int], int] = defaultdict(int)  # (group, topic, partition) → next offset
        self.members: dict[tuple[str, str], list[str]] = defaultdict(list)

    def create_topic(self, name: str, partitions: int) -> None:
        self.topics[name] = [[] for _ in range(partitions)]

    def produce(self, topic: str, key: str, value: dict) -> Message:
        parts = self.topics[topic]
        p = partition_for(key, len(parts))
        msg = Message(topic, p, len(parts[p]), key, value)
        parts[p].append(msg)
        return msg

    # ----- consumer groups -----
    def join(self, group: str, topic: str, member: str) -> None:
        if member not in self.members[(group, topic)]:
            self.members[(group, topic)].append(member)

    def leave(self, group: str, topic: str, member: str) -> None:
        self.members[(group, topic)].remove(member)

    def assignment(self, group: str, topic: str, member: str) -> list[int]:
        """Range-style assignment: partitions spread across the group's current members."""
        members = sorted(self.members[(group, topic)])
        n = len(self.topics[topic])
        return [p for p in range(n) if members and members[p % len(members)] == member]

    def poll(self, group: str, topic: str, member: str, max_records: int = 100) -> list[Message]:
        out: list[Message] = []
        for p in self.assignment(group, topic, member):
            start = self.committed[(group, topic, p)]
            out.extend(self.topics[topic][p][start : start + max_records])
        return out

    def commit(self, group: str, msg: Message) -> None:
        key = (group, msg.topic, msg.partition)
        self.committed[key] = max(self.committed[key], msg.offset + 1)

    def seek_to_beginning(self, group: str, topic: str) -> None:
        for p in range(len(self.topics[topic])):
            self.committed[(group, topic, p)] = 0

    def lag(self, group: str, topic: str) -> int:
        return sum(len(log) - self.committed[(group, topic, p)] for p, log in enumerate(self.topics[topic]))

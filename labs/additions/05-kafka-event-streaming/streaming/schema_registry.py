"""A tiny schema registry: versioned JSON Schemas with a backward-compatibility check.

Real options: Confluent Schema Registry, Redpanda's built-in registry, AWS Glue Schema Registry.
"""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schemas"


class SchemaError(ValueError):
    pass


class SchemaRegistry:
    def __init__(self):
        self.subjects: dict[str, list[dict]] = {}

    def register(self, subject: str, schema: dict) -> int:
        versions = self.subjects.setdefault(subject, [])
        if versions and not self.is_backward_compatible(versions[-1], schema):
            raise SchemaError(f"{subject}: new schema is not backward compatible")
        versions.append(schema)
        return len(versions)

    @staticmethod
    def is_backward_compatible(old: dict, new: dict) -> bool:
        """BACKWARD: consumers on the new schema can read data written with the old one.
        So the new schema must not require fields the old one didn't, or remove existing fields."""
        added_required = set(new.get("required", [])) - set(old.get("required", []))
        removed = set(old.get("properties", {})) - set(new.get("properties", {}))
        return not added_required and not removed

    def validate(self, subject: str, record: dict, version: int | None = None) -> None:
        versions = self.subjects.get(subject)
        if not versions:
            raise SchemaError(f"unknown subject {subject}")
        schema = versions[(version or len(versions)) - 1]
        errors = sorted(Draft202012Validator(schema).iter_errors(record), key=str)
        if errors:
            raise SchemaError("; ".join(e.message for e in errors))


def load_default_registry() -> SchemaRegistry:
    reg = SchemaRegistry()
    reg.register("orders.created-value", json.loads((SCHEMA_DIR / "order_created.v1.json").read_text()))
    return reg

"""
N5 · Bulk and streaming: NDJSON (JSON Lines), per-record errors, and batching to API limits.

One bad record must not sink a 50,000-event file. Read line by line, quarantine failures with
their line number, then batch the good records under BOTH a count limit and a byte limit
(e.g. Meta CAPI: up to 1,000 events per request; many APIs also cap body size).

Run:  python labs/json/src/bulk.py
"""
from __future__ import annotations

import gzip
import io
import json
from pathlib import Path
from typing import Any, Iterable, Iterator

from pitfalls import JSONContractError, safe_dumps, strict_loads

LAB = Path(__file__).resolve().parents[1]


def read_ndjson(lines: Iterable[str]) -> tuple[list[Any], list[tuple[int, str]]]:
    good, bad = [], []
    for n, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            good.append(strict_loads(line))
        except (json.JSONDecodeError, JSONContractError) as e:
            bad.append((n, str(e)))
    return good, bad


def write_ndjson(records: Iterable[Any]) -> str:
    return "".join(safe_dumps(r) + "\n" for r in records)


def batches(records: Iterable[Any], max_items: int = 1000, max_bytes: int = 1_000_000,
            envelope: str = "data") -> Iterator[list[Any]]:
    """Yield lists whose serialised envelope {"data":[...]} stays within both limits."""
    overhead = len(f'{{"{envelope}":[]}}')
    batch: list[Any] = []
    size = overhead
    for r in records:
        rsize = len(safe_dumps(r).encode()) + (1 if batch else 0)  # comma
        if overhead + rsize > max_bytes:
            raise JSONContractError(f"single record of {rsize} bytes exceeds max_bytes")
        if batch and (len(batch) >= max_items or size + rsize > max_bytes):
            yield batch
            batch, size = [], overhead
            rsize -= 1
        batch.append(r)
        size += rsize
    if batch:
        yield batch


def gzip_body(obj: Any) -> bytes:
    """Compress a request body (send with Content-Encoding: gzip where the API supports it)."""
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
        gz.write(safe_dumps(obj).encode())
    return buf.getvalue()


if __name__ == "__main__":
    path = LAB / "samples" / "events.ndjson"
    with path.open() as fh:
        good, bad = read_ndjson(fh)
    print(f"{len(good)} good records, {len(bad)} quarantined:")
    for n, err in bad:
        print(f"  line {n}: {err}")
    for i, b in enumerate(batches(good, max_items=10, max_bytes=2_000), 1):
        body = safe_dumps({"data": b})
        print(f"batch {i}: {len(b)} events, {len(body.encode())} bytes, gzip {len(gzip_body({'data': b}))} bytes")

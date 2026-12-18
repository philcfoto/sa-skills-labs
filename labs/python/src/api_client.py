"""
Lab P1: a production-shaped API client.

What an SA should be able to explain (and code) for any vendor API:
  * auth headers kept out of code (env vars)
  * timeouts on every call
  * retries with exponential backoff + jitter on 429/5xx, honouring Retry-After
  * cursor and page pagination as generators
  * idempotency keys so retried POSTs don't create duplicates
"""

from __future__ import annotations

import os
import random
import time
import uuid
from collections.abc import Iterator
from typing import Any

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


class ApiError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status = status


class LabApiClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 client: httpx.Client | None = None, max_retries: int = 4,
                 backoff_base: float = 0.5, sleep=time.sleep):
        self.base_url = (base_url or os.getenv("LAB_API_URL", "http://localhost:8080")).rstrip("/")
        self.api_key = api_key or os.getenv("LAB_API_KEY", "lab-key")
        self.http = client or httpx.Client(base_url=self.base_url, timeout=10.0)
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.sleep = sleep  # injectable for tests
        self.retries_made = 0

    # -- core -----------------------------------------------------------------
    def request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        headers = {"X-API-Key": self.api_key, **kwargs.pop("headers", {})}
        for attempt in range(self.max_retries + 1):
            resp = self.http.request(method, path, headers=headers, **kwargs)
            if resp.status_code not in RETRYABLE or attempt == self.max_retries:
                break
            self.retries_made += 1
            self.sleep(self._delay(attempt, resp.headers.get("Retry-After")))
        if resp.status_code >= 400:
            raise ApiError(resp.status_code, resp.text)
        return resp

    def _delay(self, attempt: int, retry_after: str | None) -> float:
        if retry_after:
            try:
                return float(retry_after)
            except ValueError:
                pass
        return self.backoff_base * (2 ** attempt) + random.uniform(0, 0.1)

    # -- pagination -------------------------------------------------------------
    def iter_contacts(self, brand_id: int | None = None, page_size: int = 100) -> Iterator[dict]:
        """Cursor pagination: keep calling until has_more is false."""
        cursor = None
        while True:
            params: dict[str, Any] = {"limit": page_size}
            if brand_id is not None:
                params["brand_id"] = brand_id
            if cursor:
                params["cursor"] = cursor
            page = self.request("GET", "/v1/contacts", params=params).json()
            yield from page["data"]
            if not page["has_more"]:
                return
            cursor = page["next_cursor"]

    def iter_products(self, per_page: int = 50, category: str | None = None) -> Iterator[dict]:
        """Page-number pagination using total_pages."""
        page = 1
        while True:
            params: dict[str, Any] = {"page": page, "per_page": per_page}
            if category:
                params["category"] = category
            body = self.request("GET", "/v1/products", params=params).json()
            yield from body["data"]
            if page >= body["total_pages"]:
                return
            page += 1

    # -- writes -------------------------------------------------------------------
    def track(self, event: str, user_id: str, properties: dict | None = None,
              idempotency_key: str | None = None) -> dict:
        key = idempotency_key or str(uuid.uuid4())
        resp = self.request("POST", "/v1/events", headers={"Idempotency-Key": key},
                            json={"event": event, "user_id": user_id, "properties": properties or {}})
        return {"status": resp.status_code, "replayed": resp.headers.get("Idempotent-Replayed") == "true",
                **resp.json()}


if __name__ == "__main__":
    c = LabApiClient()
    contacts = list(c.iter_contacts(brand_id=1))
    print(f"brand 1 contacts: {len(contacts)}")
    print(f"products: {sum(1 for _ in c.iter_products())}")
    print(c.request("GET", "/v1/flaky", params={"key": str(uuid.uuid4())}).json(), "retries:", c.retries_made)

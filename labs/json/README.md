# JSON Lab: data contracts and payload design for Solutions Architects

> Shows how a Solutions Architect gets JSON payloads from a source platform to a CDP, ad platforms and an ESP **without losing money, IDs, consent or trust**: contracts, mapping, partial updates, bulk files, signatures, jq and SQL.

Almost every integration in this repo moves JSON: webhooks, Conversions API events, CDP profile updates, MCP tool calls. Most production incidents aren't "the API is down". They're payload problems: a float total, an order ID JavaScript rounded, a `null` that wiped a field, a signature that broke because someone re-serialised the body. This lab works through each one with tested code.

Everything uses **synthetic data**. The order webhook is Shopify-shaped (Shopify really does send 18-digit numeric IDs); nothing here comes from a real store.

## The customer problem
A retailer sends Shopify orders to a CDP, Meta CAPI, Google Ads and Klaviyo. Revenue in the ad platforms doesn't match finance, some customers' order IDs don't match between systems, and a "profile sync" sometimes blanks out loyalty data. Each of these is a JSON design issue, and an SA should be able to spot it in discovery and prevent it in the design.

## Architecture
```mermaid
flowchart LR
  SRC[Shopify-shaped<br/>order webhook] -->|raw bytes + HMAC| EDGE{Edge checks<br/>size, depth, signature}
  EDGE -->|strict parse<br/>Decimal, no NaN, no dup keys| MAP[Declarative mapping]
  MAP --> C{JSON Schema<br/>contract v1}
  C -->|valid| BUS[(Canonical purchase event)]
  C -->|invalid| DLQ[Quarantine + line no.]
  BUS --> CAPI[Meta CAPI / Google Ads]
  BUS --> CDP[CDP profile<br/>merge patch]
  BUS --> WH[(Warehouse<br/>NDJSON → DuckDB / SQL Server)]
```

## Labs
| Lab | File | What it proves |
|---|---|---|
| N1 | [`contracts.py`](src/contracts.py) + [`schemas/`](schemas/) | JSON Schema 2020-12 contract for a canonical purchase event; reports **every** error with its path; RFC 3339 check that rejects naive timestamps; **breaking-change detector** (v1 → v1.1 additive is fine, v2 rename/retype is not) |
| N2 | [`pitfalls.py`](src/pitfalls.py) | `Decimal` money, minor units per ISO 4217 exponent (GBP 2, JPY 0, KWD 3), IDs above 2^53 that JavaScript rounds, `NaN`/duplicate-key rejection, UTC normalisation, size and depth caps before parsing |
| N3 | [`transform.py`](src/transform.py) | Declarative mapping from a vendor payload to the canonical event (hashed email, string-safe IDs from the GraphQL GID, UTMs, click IDs), plus `flatten` / `explode` for warehouse rows |
| N4 | [`patching.py`](src/patching.py) | **Merge Patch** (RFC 7396: `null` deletes, arrays replace) vs **JSON Patch** (RFC 6902: `test` op for optimistic concurrency, atomic apply) with JSON Pointer escaping (RFC 6901) |
| N5 | [`bulk.py`](src/bulk.py) | NDJSON reader that quarantines bad lines with line numbers, batching under **both** a count and a byte limit, gzip bodies |
| N6 | [`canonical.py`](src/canonical.py) | Canonical JSON (RFC 8785 core rules) for idempotency keys; HMAC webhook signatures with a replay window. Shows a re-serialised body **fails** verification |
| N7 | [`jq/exercises.json`](jq/exercises.json) | 10 jq tasks for discovery and debugging: safe IDs, net line revenue, PII redaction, NDJSON counts that skip corrupt lines, CSV export. The exercises file is itself JSON, and CI checks every expected output |
| N8 | [`sql/json_queries.duckdb.sql`](sql/json_queries.duckdb.sql) | Schema-on-read in DuckDB: typed columns from nested JSON, `UNNEST` line items, path extraction, lenient NDJSON loads, with SQL Server equivalents below |

## Run
From the repo root:
```bash
pip install -r labs/json/requirements.txt
pytest labs/json -q                      # 30 tests (jq tests skip if jq isn't installed)

python labs/json/src/contracts.py        # valid vs invalid payload, compatible vs breaking schema
python labs/json/src/pitfalls.py         # 0.1+0.2, an order ID JavaScript rounds, NaN, minor units
python labs/json/src/transform.py        # order webhook -> canonical event, validated
python labs/json/src/patching.py         # merge patch vs JSON patch on a CDP profile
python labs/json/src/bulk.py             # NDJSON quarantine + batching
python labs/json/src/canonical.py        # why you verify raw bytes

cd labs/json && jq -c '.note_attributes | from_entries' samples/order_webhook.json
python -m duckdb < sql/json_queries.duckdb.sql     # or: duckdb < sql/json_queries.duckdb.sql
```

### What you'll see
```text
order id 820982911946154508 in a browser becomes 820982911946154496
strict_loads rejected '{"value": 1, "value": 2}': duplicate key 'value'
v1 -> purchase-event.v2-breaking.schema.json: BREAKING
  - $.order_id: type changed string -> integer
  - $.value: removed (and additionalProperties is false, so old payloads now fail)
25 good records, 2 quarantined:  line 7 (trailing comma), line 15 (NaN)
verify re-serialised body:  False <- same JSON, different bytes
```
One finding worth discussing: DuckDB's lenient reader **accepts** both lines that Python rejects (11 purchases instead of 10). Different parsers disagree about what JSON is valid, so validate once, strictly, at the edge.

### SQL Server equivalents (N8)
The SQL lab runs SQL Server 2022 in Docker, so you can try these against the same document:
```sql
DECLARE @j NVARCHAR(MAX) = N'...order_webhook.json contents...';

-- Q1 typed columns
SELECT JSON_VALUE(@j, '$.admin_graphql_api_id')                    AS gid,
       CAST(JSON_VALUE(@j, '$.total_price') AS DECIMAL(12,2))       AS total_price,
       JSON_VALUE(@j, '$.customer.default_address.city')            AS city;

-- Q2 explode line items
SELECT li.sku, li.quantity, li.price * li.quantity AS line_gross
FROM OPENJSON(@j, '$.line_items')
     WITH (sku VARCHAR(50) '$.sku', quantity INT '$.quantity', price DECIMAL(12,2) '$.price') AS li;

-- Guard a landing table
ALTER TABLE raw_orders ADD CONSTRAINT ck_is_json CHECK (ISJSON(payload) = 1);
```

## Discovery questions I ask about any JSON integration
- Can you share a **real, redacted sample** of each payload, including edge cases (refund, partial shipment, guest checkout, zero-value order)?
- Is there a published schema or OpenAPI spec, and how are **breaking changes** announced? Is there a sunset policy for API versions?
- How are **money, currency, IDs and timestamps** represented? (Strings? Minor units? Time zone?)
- Does a missing field mean "unchanged", "unknown" or "delete"? Which update semantics does the destination use?
- What are the **payload size, batch size and rate limits**, and are errors reported per record or per request?
- Are webhooks **signed**, retried, and possibly delivered out of order or more than once?
- Where does **consent** travel in the payload, and which fields count as PII?

## Production considerations
| Area | What I'd do for real |
|---|---|
| Contracts | Schemas in a registry (Git, Confluent/Apicurio, or the CDP's own, such as Segment Protocols or AEP XDM); CI fails on breaking changes; additive-only minor versions |
| Security | Verify signatures on raw bytes; cap body size and depth; reject duplicate keys; never `eval`; guard against prototype pollution in JS (`__proto__` keys) |
| Privacy | Hash or drop PII at the edge; redact before logging; consent flags travel with the event |
| Scale | NDJSON + gzip for bulk; batch to count and byte limits; per-record error reports; dead-letter queue |
| Operations | Log the schema version and event_id; alert on validation-failure rate, not just HTTP 5xx |

---

## Top 10 Solutions Architect questions: JSON

### JSON for Solutions Architects
1. **When would you choose JSON over XML, Protobuf or Avro?** JSON for public and partner APIs, webhooks and browser clients, because it's human-readable, tooling is everywhere and it's the default for REST, GraphQL and MCP. Protobuf or Avro for high-volume internal streams (Kafka, gRPC), where binary size, speed and a schema registry with enforced evolution matter. XML only where the ecosystem demands it (SOAP, some banking, retail EDI and older ESPs). A common pattern is JSON at the edge and Avro or Protobuf inside the platform.
2. **How do you stop a JSON integration breaking every time a team changes a payload?** Agree a written contract (JSON Schema or OpenAPI) and keep it in version control. Validate at the edge and quarantine failures instead of dropping them silently. Allow only additive, optional changes in minor versions; renames, type changes, newly required fields and removed enum values are breaking and need a new major version with a deprecation window. Consumers should be tolerant readers that ignore unknown fields. CI runs a compatibility check like N1's.
3. **How should money be represented in JSON?** Never as a binary float, because 0.1 + 0.2 ≠ 0.3 and totals drift. Use either an integer in minor units (Stripe: 21799 = £217.99) or a decimal string ("217.99"), always with an ISO 4217 currency code, and remember not every currency has 2 decimals (JPY 0, KWD 3). Parse into a Decimal type and keep it exact through to the warehouse.
4. **Why should IDs be strings even when they look like numbers?** JSON numbers have no precision limit, but JavaScript and many low-code and BI tools parse them as IEEE-754 doubles, which are exact only up to 2^53 − 1. An 18-digit order ID such as 820982911946154508 silently becomes 820982911946154496 in a browser, so joins and dedupe fail with no error. That's why platforms add string forms (Twitter's id_str, Shopify's GraphQL GIDs). Leading zeros, postcodes and phone numbers also have to be strings.
5. **How do you handle dates and time zones in payloads?** Use RFC 3339 / ISO 8601 with an explicit offset, store and compare in UTC, and convert to local time only for display. Reject naive timestamps instead of guessing a zone, because a one-hour BST error moves orders across days and breaks attribution windows. Watch for epoch seconds vs milliseconds; ad APIs differ (Meta CAPI's event_time is Unix seconds).
6. **What's the difference between null, a missing field and an empty value, and why does it matter for updates?** Missing usually means "not sent / unchanged", null means "explicitly no value" and "" or [] is a real empty value. The update semantics must be agreed: with JSON Merge Patch (RFC 7396) null deletes the field and arrays are replaced whole; with PUT the whole resource is replaced; JSON Patch (RFC 6902) uses explicit operations, can change one array element and can test a value first for optimistic concurrency. Getting this wrong is how a profile sync wipes loyalty points.
7. **How do you get deeply nested JSON into a warehouse or CDP?** Land the raw payload first (VARIANT in Snowflake, JSON in BigQuery or DuckDB, NVARCHAR + ISJSON in SQL Server) so you can replay it. Then model it with schema-on-read: extract typed columns and explode arrays into child tables (UNNEST, LATERAL FLATTEN, OPENJSON) in dbt. Keep the event's natural keys (order_id, event_id) on every child row, cast money to DECIMAL and track schema drift. Flatten only what the use case needs.
8. **How do you design for bulk loads and high volumes of JSON?** Use NDJSON (one JSON object per line) so files can be streamed, split and processed in parallel, and gzip them. Validate per record, quarantine bad lines with their line numbers and report partial success instead of failing the whole file. Batch to the destination's limits on both event count and bytes (for example, Meta CAPI's 1,000 events per request). Use streaming parsers for very large documents and an idempotency key per record so retries don't duplicate.
9. **A customer's webhook signature verification keeps failing. What do you check?** Most often their framework parsed the body and they're computing the HMAC over a re-serialised version (different key order, whitespace or Unicode escaping), so verify the raw bytes exactly as received. Then check the right secret per environment, the exact signed string (often timestamp + "." + body), hex vs base64, a constant-time comparison, and clock skew against the replay window. For idempotency keys derived from content, canonicalise first (sorted keys, no whitespace, as in RFC 8785).
10. **What security risks come with accepting JSON, and how do you mitigate them?** Denial of service from huge or deeply nested bodies (cap size and depth before parsing), duplicate keys that two parsers read differently (reject them), prototype pollution in JavaScript via __proto__ keys, mass assignment when a payload is bound straight to a model, and injection when JSON values are concatenated into SQL, HTML or LLM prompts. Validate against an allow-list schema, set additionalProperties to false at trust boundaries, never eval, redact PII before logging and verify webhook signatures.

*These 10 Q&As are also in [`qa-flashcards.csv`](../../qa-flashcards.csv) under category `labs-json`.*

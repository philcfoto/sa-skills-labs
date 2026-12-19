# Postman expert lab: contract-first API testing, workflows and CI

The [API lab](../apis) covers integration basics with an API key. This lab is the **expert track**: one OpenAPI 3.1 contract drives the mock, the Postman collection, the Python tests and the governance rules, and the whole thing runs in CI with Newman and the Postman CLI.

**38 requests · 7 folders · 154 assertions (Newman) · 33 more from 8 CSV rows · 16 pytest tests · 0 failures**

```mermaid
flowchart LR
  SPEC[OpenAPI 3.1<br/>esp-v2.openapi.yaml] -->|Spectral rules| GOV[Governance lint]
  SPEC -->|schemas inlined,<br/>coverage gate| BUILD[build_collection.py]
  BUILD --> COL[Postman collection<br/>+ environment]
  SPEC -->|openapi-to-postmanv2| GEN[Generated collection]
  SPEC -->|jsonschema| PY[pytest contract tests]
  COL --> NEWMAN[Newman<br/>JUnit + HTML]
  COL --> PCLI[Postman CLI]
  COL -->|Postman API| WS[Postman workspace]
  MOCK[FastAPI mock v2] --- NEWMAN & PCLI & PY
```

## What it proves

| Folder | Expert skill |
|---|---|
| **00 Setup** | Repeatable runs: reset state, unset variables |
| **01 OAuth 2.0 and token lifecycle** | Client credentials grant; **token cache in the collection pre-request** (`pm.sendRequest`, refresh 30 s before expiry, one token call per run); scopes and least privilege; HTTP Basic client auth; RFC 6750 `invalid_token` / `insufficient_scope`; **self-healing 401**: drop the token and re-run once with `pm.execution.setNextRequest` |
| **02 CRUD, caching and concurrency** | Request chaining with collection variables; 201 + `Location`; **ETag / If-None-Match → 304**; **If-Match → 412 / 428** (optimistic locking); **JSON Merge Patch** (RFC 7396) incl. null-deletes; 415 + `Accept-Patch`; cursor pagination; dynamic variables; **Visualizer** report |
| **03 Validation and negative tests** | 400 malformed JSON; **422 problem details with JSON Pointers**; immutable fields; range checks; 404; injection-shaped input stored verbatim |
| **04 Async export workflow** | 202 → **polling loop** on one request with a max-attempts guard, honouring `Retry-After`; verify NDJSON (row count, hashed PII only, rules honoured) |
| **05 Data-driven** | One request, 8 CSV rows (`pm.iterationData`): valid, invalid and conflicting cases, each with its expected status and pointer |
| **06 Cleanup** | Delete, prove 404, prove dependants fail cleanly |
| **Collection level** | Bearer auth inherited by every request; **global tests** on every response: latency budget, no 5xx, v2 errors are RFC 9457 `application/problem+json` |
| **Contract tests** | Every success response checked with `pm.response.to.have.jsonSchema` against schemas **read from the OpenAPI spec** at build time |

Around the collection:

| File | Skill |
|---|---|
| [`openapi/esp-v2.openapi.yaml`](openapi/esp-v2.openapi.yaml) | Design-first OpenAPI 3.1: OAuth2 security scheme with scopes, reusable responses/headers/parameters, problem+json, merge-patch media type |
| [`openapi/.spectral.yaml`](openapi/.spectral.yaml) | **API governance**: 7 custom Spectral rules (versioned paths, problem+json errors, 401 documented, `Location` on 201/202, no secrets in examples). Postman's governance uses Spectral too |
| [`scripts/build_collection.py`](scripts/build_collection.py) | **Collections as code**; a **coverage gate** fails the build if any `operationId` in the spec has no request; `--check` fails CI if the committed collection is stale |
| [`tests/test_contract.py`](tests/test_contract.py) | Same contract from Python: spec ↔ implementation drift both ways, responses validated with `jsonschema` |
| [`scripts/postman_sync.py`](scripts/postman_sync.py) | **Postman API**: upsert the collection and environment into a workspace by name, secrets blanked; dry run by default; tested against a fake Postman API |
| [`data/audiences.csv`](data/audiences.csv) | Iteration data for folder 05 |
| [`../shared/mock_api/v2.py`](../shared/mock_api/v2.py) | The API under test: OAuth2, ETags, merge-patch, async jobs, problem+json |

## Run it

```bash
pip install -r labs/postman-expert/requirements.txt
uvicorn labs.shared.mock_api.app:app --port 8080          # repo root; Swagger at /docs
```

**In Postman:** Import `postman/postman-expert.postman_collection.json` and `postman/local.postman_environment.json`, select **ESP Lab v2 (local)**, then **Run collection**. For the data-driven folder, choose `data/audiences.csv` as the data file. Open the *Visualize* tab on "Report: audiences".

**Command line:**
```bash
C=labs/postman-expert/postman/postman-expert.postman_collection.json
E=labs/postman-expert/postman/local.postman_environment.json

# Postman CLI (recommended by Postman; no login needed for local files)
postman collection run $C -e $E
postman collection run $C -e $E -i "05 Data-driven (run with -d data/audiences.csv)" -d labs/postman-expert/data/audiences.csv

# Newman (v2.1 JSON collections only)
npx newman run $C -e $E -r cli,junit --reporter-junit-export reports/junit.xml
npx newman run $C -e $E --folder "05 Data-driven (run with -d data/audiences.csv)" -d labs/postman-expert/data/audiences.csv

# Everything else CI runs
npx @stoplight/spectral-cli lint labs/postman-expert/openapi/esp-v2.openapi.yaml --ruleset labs/postman-expert/openapi/.spectral.yaml
python labs/postman-expert/scripts/build_collection.py --check
pytest labs/postman-expert -q
```

**Postman 12 / Collection v3:** `postman collection migrate` converts this v2.1 JSON file to the v3 YAML format that Postman 12's Git-native Local View uses. The generator keeps v2.1 so Newman can still run it; try the migration and commit the YAML alongside it as an exercise.

## CI
`.github/workflows/tests.yml` has two jobs:
- **postman-expert** (blocking): Spectral lint → stale-collection check → pytest → Newman full run (JUnit + htmlextra report uploaded as an artifact) → Newman data-driven run → OpenAPI → collection conversion. On `main`, if `POSTMAN_API_KEY` and `POSTMAN_WORKSPACE_ID` secrets exist, it publishes to your workspace.
- **postman-cli** (non-blocking, because it downloads the installer at run time): the same collection with `postman collection run`.

## Exercises (do these on camera)
1. Change `min_orders` maximum to 50 in the spec, rebuild, and watch which tests catch it.
2. Add a `GET /v2/audiences/{id}/members` operation to the spec only. Watch the coverage gate fail, then add the request.
3. Move the token logic into a **Package Library** package (`pm.require('@your-team/oauth')`) and run it with the Postman CLI. Explain why Newman can't run it.
4. Create a Postman **mock server** from the collection's saved examples and point the environment at it.
5. Set up a **monitor** on the public workspace copy, or schedule the Postman CLI job, and alert to Slack on failure.
6. Add an **MCP request** in Postman to the repo's [`martech-mcp-server`](../../demos/martech-mcp-server) (`python server.py --http --port 8000` → `http://localhost:8000/mcp`) and list its tools.
7. Run `migrate` to Collection v3 and open a PR that shows the YAML diff of a test change.

## Interview talking points
- **Contract first:** the spec is the source of truth; tests, mocks and docs are generated or checked from it, so drift fails CI instead of surprising a customer.
- **Token handling:** cache tokens, refresh before expiry, retry exactly once on 401, never log them; least-privilege scopes per client.
- **Concurrency:** ETags for caching (304) and for safe updates (412/428). That's how you avoid lost updates when two systems edit one record.
- **Errors:** one error shape (RFC 9457) with JSON Pointers lets clients map errors to fields without parsing strings.
- **Async:** 202 + `Location` + `Retry-After`, poll with a cap, then download. Don't hold an HTTP request open for minutes.
- **Newman vs Postman CLI:** Newman is open source and runs v2.1 JSON; the Postman CLI is Postman's supported runner, runs v3 collections, packages, governance and can push results to Postman.

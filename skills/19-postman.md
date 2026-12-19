# 19 · Postman (expert track) and the tools around it

Postman is often the first tool a customer opens with an SA, and the first place an integration fails. "I use Postman" is table stakes; **expert** means you can design the contract, automate the tests, run them in CI, govern them, and explain how Postman fits next to OpenAPI, Git, CI/CD, identity, observability and AI agents. This guide is the fast route there, built around the hands-on lab in [`labs/postman-expert`](../labs/postman-expert).

## Where Postman is in December 2026 (check before interviews)
- **Postman 12** is Git-native: you work on the same branch as the code, offline, in a *Local View*. **Collection 3.0** stores collections as YAML split into files instead of one JSON blob, so humans and agents can diff and review them. Specs, flows and mock servers are versioned with the code. ([heise](https://heise.de/-11198271))
- **Multi-protocol collections:** HTTP, GraphQL, gRPC, WebSocket, MQTT, MCP and AI requests in one collection. ([heise](https://heise.de/-11198271))
- **Postman CLI is the recommended runner.** Newman still works but runs only v2.1 JSON collections, can't run v3 collections, and doesn't do monitors, mocks, flows or governance. Migration is mostly `newman run` → `postman collection run`, `--folder` → `-i`, and `postman collection migrate` converts v2.1 JSON to v3 YAML. ([Postman docs](https://learning.postman.com/docs/reference/newman-cli/migrate-to-postman-cli/))
- **Local runs need no login** with the Postman CLI; results just aren't uploaded. ([Postman docs](https://learning.postman.com/docs/postman-cli/postman-cli-collections/postman-collection-run/))
- **AI:** *Agent Mode* creates and edits collections, tests and mocks and diagnoses failures; **MCP requests** let you test MCP servers; the **Postman MCP Server** lets agents (Claude, Cursor, VS Code) manage workspaces through the Postman API. ([Agent Mode](https://learning.postman.com/latest-v-12/docs/agent-mode/overview), [MCP support](https://blog.postman.com/postman-launches-full-support-for-model-context-protocol-mcp-build-better-ai-agents-faster/), [Postman MCP Server](https://learning.postman.com/docs/developer/postman-api/postman-mcp-server))
- **API Catalog** is pitched as the organisation's system of record for APIs, tracking tests, governance and production performance. ([heise](https://heise.de/-11198271))
- **Certification:** the free **Postman API Fundamentals Student Expert** badge (Postman Academy, open to anyone) is the only first-party certificate Postman has publicly confirmed; check Academy for newer ones. ([Postman blog](https://blog.postman.com/postman-student-programs-certification-update/))

## How a Solutions Architect talks about Postman
- **Contract first, then tests.** The OpenAPI spec is the agreement; Postman tests prove the running API honours it. Drift fails CI, not a customer go-live.
- **The collection is executable documentation.** A good collection is the fastest onboarding asset a customer's developers get: auth set up once, examples that run, tests that explain the rules.
- **Same tests everywhere.** Local runner → CI (Postman CLI/Newman) → monitors in production. One suite, three audiences.
- **Govern at the source.** Linting (Spectral rules) and secrets scanning stop problems before a review meeting does.
- **Git is the system of record.** Since Postman 12 the collection lives in the repo; Postman is the workbench, not the vault.

## 10-day sprint to "expert you can prove"
About 2 hours a day. Each day ends with something committed and something said out loud.

| Day | Learn | Build / prove |
|---|---|---|
| 1 | Variables and scopes (global, collection, environment, data, local), dynamic variables, auth inheritance | Run [`labs/apis`](../labs/apis) and folder 00–01 of the expert lab; explain scope precedence |
| 2 | Scripting: `pm.test`, Chai, `pm.sendRequest`, `pm.execution.setNextRequest`, Visualizer | Folder 01: token cache + self-healing 401. Rewrite one test from memory |
| 3 | HTTP semantics: 201/202/204/304/409/412/415/422/428, ETags, merge-patch, problem+json | Folder 02–03. Exercise 1 in the lab README |
| 4 | OpenAPI 3.1 design-first, JSON Schema, contract tests | Read the spec; add an operation (exercise 2); see the coverage gate fail and fix it |
| 5 | Governance: Spectral rulesets; Postman API governance; secret scanning; Vault | Add one custom Spectral rule and break it on purpose |
| 6 | Workflows: async polling, data-driven runs, Flows | Folder 04–05; add two CSV rows (one should fail) |
| 7 | CLI and CI: Postman CLI vs Newman, reporters, GitHub Actions, JUnit in CI | Get the repo's `postman-expert` job green on your fork; open the HTML report artifact |
| 8 | Postman 12: Native Git, Collection v3, Package Library, mock servers, monitors | `postman collection migrate`; move token logic into a package (exercise 3); create a mock server (exercise 4) |
| 9 | Postman API + AI: workspace automation, Postman MCP Server, MCP requests, Agent Mode | Run `postman_sync.py --apply` to a **public workspace**; MCP request to the repo's MCP server (exercise 6) |
| 10 | Story and recall | Take the Student Expert course and claim the badge; record a 5-minute walkthrough; drill the 20 flashcards |

## Proof-of-expertise checklist
Things a hiring manager can click, in order of weight:
- [ ] **Public Postman workspace** with the expert collection, environment (no secrets), docs and a green run history. Link it on your CV and LinkedIn.
- [ ] **This repo** with the CI badge green and the Newman HTML report as an artifact.
- [ ] **Postman API Fundamentals Student Expert** badge (free) on LinkedIn.
- [ ] A **5-minute recorded walkthrough**: spec → collection → run → break something → CI catches it.
- [ ] A **short write-up** (blog or LinkedIn): "Contract-first API testing with Postman 12, Spectral and GitHub Actions".
- [ ] A **customer-style collection** for one real vendor API you've used (Meta CAPI, Klaviyo, Shopify) in the public workspace, using the patterns from this lab.
- [ ] Optional: answer a few questions on the Postman Community forum; fork a public collection from a vendor and improve its tests.

## Interoperability map: what sits around Postman
| Tool / standard | How it connects to Postman | Practised in |
|---|---|---|
| **OpenAPI 3.x** | Import to generate collections; Spec Hub; contract tests against schemas | `openapi/esp-v2.openapi.yaml`, `build_collection.py`, `openapi-to-postmanv2` step in CI |
| **JSON Schema** | `pm.response.to.have.jsonSchema` (Ajv in the sandbox) | Every success test in the collection |
| **Spectral** | Postman governance rules are Spectral-based; same ruleset in CI | `openapi/.spectral.yaml` |
| **Git / GitHub** | Postman 12 Native Git and Collection v3; collections as code | Generator + `--check` stale gate |
| **CI/CD** (GitHub Actions, GitLab, Azure DevOps, Jenkins) | Postman CLI or Newman, JUnit output for test tabs | `.github/workflows/tests.yml` |
| **OAuth 2.0 / OIDC** (Auth0, Okta, Entra) | Auth helpers, token caching in scripts, scopes | Folder 01, `mock_api/v2.py` |
| **Mock servers** (Postman mocks, Prism, local code mocks) | Stub dependencies before they exist | FastAPI mock; exercise 4 |
| **Python / JS clients** | Same contract checked outside Postman | `tests/test_contract.py`, [`labs/python`](../labs/python), [`labs/javascript`](../labs/javascript) |
| **Postman API** | Automate workspaces, collections, environments, monitors | `scripts/postman_sync.py` |
| **MCP / AI agents** | MCP requests test MCP servers; Postman MCP Server lets agents use Postman | [`demos/martech-mcp-server`](../demos/martech-mcp-server), exercise 6 |
| **Observability** (Datadog, New Relic, Slack, PagerDuty) | Monitors and integrations send run results and alerts | Exercise 5; [skills 10](10-monitoring-observability.md) |
| **Performance tools** (Postman performance runs, k6) | Load-test the same requests; budgets as global tests | Global latency test in the collection |

---

## Top 20 Q&A (Postman, expert level)
1. **What are Postman's variable scopes, from broadest to narrowest?** Global, collection, environment, data (iteration) and local. The narrowest scope wins when names clash, so a data-file value overrides an environment value for that iteration.
2. **Initial value vs current value?** The initial value syncs to the Postman cloud and is shared with the team; the current value stays local. Secrets go in current values, secret-type variables or Postman Vault, never in initial values.
3. **How do you avoid fetching an OAuth token on every request?** A collection-level pre-request script that caches the token and its expiry in collection variables and refreshes with `pm.sendRequest` only when it's missing or about to expire. Requests inherit Bearer auth from the collection.
4. **How do you handle a token revoked mid-run?** On an unexpected 401, clear the cached token and re-run the request once with `pm.execution.setNextRequest(pm.info.requestName)`, with a flag so it can't loop forever.
5. **How do you build a polling loop in Postman?** A request that calls `pm.execution.setNextRequest` on itself until the job finishes, with a max-attempts guard and a wait based on `Retry-After`. It works in the Collection Runner, Postman CLI and Newman, not when you click Send.
6. **How do you contract-test a response?** Validate the body against the JSON Schema from the OpenAPI spec with `pm.response.to.have.jsonSchema(schema)`, and check status codes and headers the spec promises (`Location`, `ETag`, `Retry-After`).
7. **What's a data-driven run?** The runner, CLI or Newman takes a CSV or JSON file (`-d`) and runs the collection once per row; scripts read it with `pm.iterationData`. Put the expected status in the row so negative cases are data too.
8. **Newman or Postman CLI?** Newman is the open-source runner for v2.1 JSON collections. The Postman CLI is Postman's supported runner: it runs v3 collections from Git, packages, governance checks, mocks and monitors, and can report results to Postman. New pipelines should use the Postman CLI.
9. **What changed in Postman 12?** Git-native work in a Local View, Collection 3.0 as split YAML files, multi-protocol collections, code-based local mocks, Agent Mode and the API Catalog.
10. **How do you share reusable script code?** The Package Library (`pm.require('@team/package')`) for team code in Postman and the Postman CLI. Avoid the old `eval()` of a variable trick.
11. **Collection-level vs request-level scripts?** Collection and folder scripts run before or after every request beneath them, so put cross-cutting things there: auth, latency budgets, error-shape checks. Request scripts hold request-specific assertions.
12. **How do you test optimistic concurrency?** Read the ETag, PATCH with `If-Match`, then PATCH again with the old ETag and expect 412; PATCH with no `If-Match` and expect 428 if the API requires it.
13. **How do you keep collections reviewable in Git?** With Postman 12, use Collection v3 YAML in the repo. Before that, or for Newman, generate the JSON from code or the spec and fail CI when the committed file is stale.
14. **How do you publish a collection automatically?** From CI with the Postman API (`PUT /collections/{uid}` or `POST /collections?workspace=…`) or the Postman CLI's Git sync, with secrets stripped from environments.
15. **What does API governance look like in Postman?** Spectral-based rules on specs (naming, versioning, security schemes, error formats) plus secret scanning, enforced in the editor and in CI so problems fail early.
16. **How would you test an MCP server in Postman?** Create an MCP request, connect over STDIO or HTTP, list tools, call one with arguments, and inspect the result and errors. Then save it to the collection so it can run with the rest of the suite.
17. **How do monitors differ from CI runs?** CI runs a collection when code changes; monitors run it on a schedule against a live environment and alert (Slack, PagerDuty, email) on failure. Same tests, different trigger.
18. **When is a Postman mock better than a code mock?** Postman mocks from saved examples are quick for front-end and partner work before the API exists. Code mocks (local, in CI) are better when you need behaviour such as state, auth and errors, which is why Postman 12 added code-based mocks.
19. **What's in the Postman sandbox?** JavaScript with `pm.*`, Chai, Ajv, CryptoJS, Lodash, Moment, `xml2js`, `setTimeout`, and `pm.sendRequest`. There's no file system and no arbitrary npm packages (use the Package Library or approved external packages).
20. **A customer says "it works in Postman but not in our app". What do you check?** Postman's generated code snippet vs the app's request (headers, encoding, body type), cookies and auth Postman added automatically, environment differences (base URL, TLS, proxy), redirects, and timing (token expiry, rate limits). The Postman Console shows the exact request sent.

## Sources
- heise: [Postman becomes Git-native and gears up for AI agents](https://heise.de/-11198271)
- Postman docs: [Migrate from Newman to the Postman CLI](https://learning.postman.com/docs/reference/newman-cli/migrate-to-postman-cli/), [Run a collection with the Postman CLI](https://learning.postman.com/docs/postman-cli/postman-cli-collections/postman-collection-run/), [Postman CLI collection commands](https://learning.postman.com/docs/postman-cli/postman-cli-collections)
- Postman AI: [Agent Mode](https://learning.postman.com/latest-v-12/docs/agent-mode/overview), [MCP support](https://blog.postman.com/postman-launches-full-support-for-model-context-protocol-mcp-build-better-ai-agents-faster/), [Postman MCP Server](https://learning.postman.com/docs/developer/postman-api/postman-mcp-server)
- Certification: [Postman API Fundamentals Student Expert](https://blog.postman.com/postman-student-programs-certification-update/)

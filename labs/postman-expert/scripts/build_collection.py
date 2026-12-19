"""
Builds the Postman expert collection, environment and iteration data from code.

* Contract schemas are read from the OpenAPI spec (single source of truth), with $refs
  inlined, and stored as a collection variable for `pm.response.to.have.jsonSchema`.
* Every request names the OpenAPI operationId it exercises; the build fails if an
  operation in the spec has no request (contract coverage gate).

    python labs/postman-expert/scripts/build_collection.py          # write files
    python labs/postman-expert/scripts/build_collection.py --check  # CI: fail if files are stale
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "openapi" / "esp-v2.openapi.yaml"
OUT = ROOT / "postman"
COLLECTION = OUT / "postman-expert.postman_collection.json"
ENVIRONMENT = OUT / "local.postman_environment.json"
DATA = ROOT / "data" / "audiences.csv"


# ----------------------------------------------------------------------------- spec helpers
def load_spec() -> dict:
    return yaml.safe_load(SPEC.read_text())


def inline_schemas(spec: dict) -> dict:
    """Resolve #/components/schemas refs so each schema stands alone (Ajv in the sandbox)."""
    comps = spec["components"]["schemas"]

    def resolve(node):
        if isinstance(node, dict):
            if "$ref" in node:
                return resolve(copy.deepcopy(comps[node["$ref"].split("/")[-1]]))
            return {k: resolve(v) for k, v in node.items() if k not in ("examples",)}
        if isinstance(node, list):
            return [resolve(v) for v in node]
        return node

    return {name: resolve(s) for name, s in comps.items()}


def operation_ids(spec: dict) -> set[str]:
    return {op["operationId"] for path in spec["paths"].values() for m, op in path.items()
            if m in {"get", "post", "put", "patch", "delete"}}


# ----------------------------------------------------------------------------- collection helpers
def script(kind: str, code: str) -> dict:
    return {"listen": kind, "script": {"type": "text/javascript", "exec": code.strip().splitlines()}}


def req(name, method, path, *, op=None, headers=None, body=None, raw=None, form=None, tests="",
        pre="", desc="", auth=None):
    url = "{{base_url}}" + path
    r: dict = {"method": method, "header": [{"key": k, "value": v} for k, v in (headers or {}).items()],
               "url": url, "description": (f"**operationId:** `{op}`\n\n" if op else "") + desc}
    if body is not None:
        r["body"] = {"mode": "raw", "raw": json.dumps(body, indent=2), "options": {"raw": {"language": "json"}}}
    if raw is not None:
        r["body"] = {"mode": "raw", "raw": raw}
    if form is not None:
        r["body"] = {"mode": "urlencoded", "urlencoded": [{"key": k, "value": v} for k, v in form.items()]}
    if auth is not None:
        r["auth"] = auth
    events = []
    if pre:
        events.append(script("prerequest", pre))
    if tests:
        events.append(script("test", tests))
    item = {"name": name, "request": r, "event": events}
    if op:
        item["_op"] = op
    return item


def folder(name, desc, items):
    return {"name": name, "description": desc, "item": items}


NOAUTH = {"type": "noauth"}
JSON_H = {"Content-Type": "application/json"}
SCHEMA = "const S = JSON.parse(pm.collectionVariables.get('schemas'));\n"

# ----------------------------------------------------------------------------- collection scripts
COLLECTION_PRE = r"""
// ── Collection pre-request: OAuth 2.0 client credentials with a token cache ──────────────
// Runs before every request. Fetches a token only when there is none or it's within 30 s of
// expiry, so a 200-request run makes one token call, not 200. Requests opt out with
// auth = "No Auth" or by calling /oauth or /v2/_lab directly.
const path = pm.request.url.getPath();
const optedOut = pm.request.auth && pm.request.auth.type === 'noauth';
if (!optedOut && !path.startsWith('/oauth') && !path.startsWith('/v2/_lab') && path !== '/health') {
  const expiresAt = Number(pm.collectionVariables.get('token_expires_at') || 0);
  if (!pm.collectionVariables.get('access_token') || Date.now() > expiresAt - 30000) {
    pm.sendRequest({
      url: pm.variables.get('base_url') + '/oauth/token',
      method: 'POST',
      header: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: { mode: 'urlencoded', urlencoded: [
        { key: 'grant_type', value: 'client_credentials' },
        { key: 'client_id', value: pm.variables.get('client_id') },
        { key: 'client_secret', value: pm.variables.get('client_secret') }
      ] }
    }, (err, res) => {
      if (err || res.code !== 200) {
        console.error('Token request failed', err || res.code);
        return;
      }
      const t = res.json();
      pm.collectionVariables.set('access_token', t.access_token);
      pm.collectionVariables.set('token_expires_at', Date.now() + t.expires_in * 1000);
      pm.collectionVariables.set('token_fetches', Number(pm.collectionVariables.get('token_fetches') || 0) + 1);
    });
  }
}
"""

COLLECTION_TEST = r"""
// ── Collection tests: run after every request (cross-cutting quality gates) ────────────────
const budget = Number(pm.variables.get('latency_budget_ms') || 1500);
pm.test(`[global] responds within ${budget} ms`, () => pm.expect(pm.response.responseTime).to.be.below(budget));
pm.test('[global] no 5xx', () => pm.expect(pm.response.code).to.be.below(500));
const p = pm.request.url.getPath();
if (p.startsWith('/v2/') && !p.startsWith('/v2/_lab') && pm.response.code >= 400) {
  pm.test('[global] v2 errors are RFC 9457 problem+json', () => {
    pm.expect(pm.response.headers.get('Content-Type')).to.include('application/problem+json');
    const b = pm.response.json();
    pm.expect(b.status).to.eql(pm.response.code);
    pm.expect(b.title).to.be.a('string');
  });
}
"""

# ----------------------------------------------------------------------------- 00 setup
setup = [
    req("Reset lab state", "POST", "/v2/_lab/reset", auth=NOAUTH,
        desc="Makes runs repeatable: clears audiences, exports and tokens on the mock.",
        tests="""pm.test('reset', () => pm.expect(pm.response.json().reset).to.be.true);
['access_token', 'token_expires_at', 'aud_id', 'aud_etag', 'export_id'].forEach(k => pm.collectionVariables.unset(k));
pm.collectionVariables.set('token_fetches', 0);"""),
    req("Health check", "GET", "/health", auth=NOAUTH,
        tests="pm.test('ok', () => pm.expect(pm.response.json().status).to.eql('ok'));"),
]

# ----------------------------------------------------------------------------- 01 OAuth
oauth = [
    req("Token: unsupported grant → 400", "POST", "/oauth/token", op="createToken", auth=NOAUTH,
        form={"grant_type": "password", "client_id": "{{client_id}}", "client_secret": "{{client_secret}}"},
        tests=SCHEMA + """pm.test('400 unsupported_grant_type (RFC 6749 §5.2)', () => {
  pm.response.to.have.status(400);
  pm.response.to.have.jsonSchema(S.OAuthError);
  pm.expect(pm.response.json().error).to.eql('unsupported_grant_type');
});"""),
    req("Token: wrong secret → 401 invalid_client", "POST", "/oauth/token", op="createToken", auth=NOAUTH,
        form={"grant_type": "client_credentials", "client_id": "{{client_id}}", "client_secret": "not-the-secret"},
        tests="""pm.test('401 invalid_client, never retried', () => {
  pm.response.to.have.status(401);
  pm.expect(pm.response.json().error).to.eql('invalid_client');
});"""),
    req("Token: scope the client isn't allowed → 400 invalid_scope", "POST", "/oauth/token", op="createToken",
        auth=NOAUTH, form={"grant_type": "client_credentials", "client_id": "readonly-client",
                           "client_secret": "readonly-secret", "scope": "audiences:write"},
        tests="pm.test('400 invalid_scope', () => pm.expect(pm.response.json().error).to.eql('invalid_scope'));"),
    req("Token: read-only client via HTTP Basic", "POST", "/oauth/token", op="createToken",
        auth={"type": "basic", "basic": [{"key": "username", "value": "readonly-client"},
                                          {"key": "password", "value": "{{readonly_secret}}"}]},
        form={"grant_type": "client_credentials", "scope": "audiences:read"},
        desc="Client authentication with HTTP Basic (the RFC 6749 preferred method) instead of body params.",
        tests=SCHEMA + """pm.test('200 + Token schema', () => { pm.response.to.have.status(200); pm.response.to.have.jsonSchema(S.Token); });
pm.test('Cache-Control: no-store', () => pm.expect(pm.response.headers.get('Cache-Control')).to.eql('no-store'));
pm.test('least privilege: read scope only', () => pm.expect(pm.response.json().scope).to.eql('audiences:read'));
pm.collectionVariables.set('readonly_token', pm.response.json().access_token);"""),
    req("Read-only token creates audience → 403 insufficient_scope", "POST", "/v2/audiences",
        op="createAudience", headers=JSON_H, body={"name": "Should fail", "brand_id": 1},
        auth={"type": "bearer", "bearer": [{"key": "token", "value": "{{readonly_token}}"}]},
        tests="""pm.test('403 + WWW-Authenticate insufficient_scope (RFC 6750)', () => {
  pm.response.to.have.status(403);
  pm.expect(pm.response.headers.get('WWW-Authenticate')).to.include('insufficient_scope');
});"""),
    req("No token → 401 problem+json", "GET", "/v2/audiences", op="listAudiences", auth=NOAUTH,
        tests="pm.test('401 with WWW-Authenticate', () => { pm.response.to.have.status(401); pm.expect(pm.response.headers.has('WWW-Authenticate')).to.be.true; });"),
    req("First authed call: token fetched by collection script", "GET", "/v2/audiences", op="listAudiences",
        desc="No auth on this request: it inherits Bearer {{access_token}} from the collection, and the collection pre-request fetched the token.",
        tests=SCHEMA + """pm.test('200 + AudienceList schema', () => { pm.response.to.have.status(200); pm.response.to.have.jsonSchema(S.AudienceList); });
pm.test('exactly one token fetch so far (cache works)', () => pm.expect(Number(pm.collectionVariables.get('token_fetches'))).to.eql(1));"""),
    req("Second authed call reuses the cached token", "GET", "/v2/audiences?limit=5", op="listAudiences",
        tests="pm.test('still one token fetch', () => pm.expect(Number(pm.collectionVariables.get('token_fetches'))).to.eql(1));"),
    req("Lab: revoke every token server-side", "POST", "/v2/_lab/expire-tokens", auth=NOAUTH,
        desc="Simulates key rotation / revocation: our cached token now looks valid locally but the server rejects it.",
        tests="pm.test('expired', () => pm.expect(pm.response.json().expired).to.be.above(0));"),
    req("Stale token → 401 → refresh and retry once", "GET", "/v2/audiences", op="listAudiences",
        desc="Self-healing pattern: on an unexpected 401, drop the cached token and re-run this request once with `pm.execution.setNextRequest`. The retry flag stops an infinite loop if credentials are really wrong.",
        tests="""const retried = pm.collectionVariables.get('auth_retry') === 'yes';
if (pm.response.code === 401 && !retried) {
  pm.collectionVariables.set('auth_retry', 'yes');
  pm.collectionVariables.unset('access_token');
  pm.execution.setNextRequest(pm.info.requestName);   // run me again; pre-request fetches a new token
} else {
  pm.collectionVariables.unset('auth_retry');
  pm.test('recovered with a fresh token', () => {
    pm.response.to.have.status(200);
    pm.expect(Number(pm.collectionVariables.get('token_fetches'))).to.eql(2);
  });
}"""),
]

# ----------------------------------------------------------------------------- 02 CRUD
crud = [
    req("Create audience → 201 + Location + ETag", "POST", "/v2/audiences", op="createAudience", headers=JSON_H,
        body={"name": "GB email buyers", "brand_id": 1, "description": "Repeat buyers opted in to email",
              "rules": {"countries": ["GB"], "min_orders": 1, "consent_channel": "email"}},
        tests=SCHEMA + """pm.test('201 Created', () => pm.response.to.have.status(201));
pm.test('matches OpenAPI Audience schema', () => pm.response.to.have.jsonSchema(S.Audience));
const a = pm.response.json();
pm.test('Location points at the new resource', () => pm.expect(pm.response.headers.get('Location')).to.eql(`/v2/audiences/${a.id}`));
pm.test('strong ETag returned', () => pm.expect(pm.response.headers.get('ETag')).to.match(/^"[0-9a-f]{16}"$/));
pm.test('size computed from consented GB buyers', () => pm.expect(a.size).to.be.above(0));
pm.collectionVariables.set('aud_id', a.id);
pm.collectionVariables.set('aud_etag', pm.response.headers.get('ETag'));
pm.collectionVariables.set('aud_size_v1', a.size);"""),
    req("Create same name again → 409", "POST", "/v2/audiences", op="createAudience", headers=JSON_H,
        body={"name": "gb EMAIL buyers", "brand_id": 1},
        tests="pm.test('409 Conflict (case-insensitive uniqueness)', () => pm.response.to.have.status(409));"),
    req("Get audience → 200 + ETag", "GET", "/v2/audiences/{{aud_id}}", op="getAudience",
        tests=SCHEMA + """pm.test('200 + schema', () => { pm.response.to.have.status(200); pm.response.to.have.jsonSchema(S.Audience); });
pm.test('same ETag as create', () => pm.expect(pm.response.headers.get('ETag')).to.eql(pm.collectionVariables.get('aud_etag')));"""),
    req("Conditional GET (If-None-Match) → 304", "GET", "/v2/audiences/{{aud_id}}", op="getAudience",
        headers={"If-None-Match": "{{aud_etag}}"},
        desc="Saves bandwidth and rate-limit budget when polling for changes.",
        tests="pm.test('304 Not Modified, empty body', () => { pm.response.to.have.status(304); pm.expect(pm.response.text()).to.eql(''); });"),
    req("PATCH without If-Match → 428", "PATCH", "/v2/audiences/{{aud_id}}", op="updateAudience",
        headers={"Content-Type": "application/merge-patch+json"}, raw='{"description": "no precondition"}',
        tests="pm.test('428 Precondition Required (no lost updates)', () => pm.response.to.have.status(428));"),
    req("PATCH as application/json → 415", "PATCH", "/v2/audiences/{{aud_id}}", op="updateAudience",
        headers={"Content-Type": "application/json", "If-Match": "{{aud_etag}}"}, raw='{"description": "wrong type"}',
        tests="pm.test('415 + Accept-Patch', () => { pm.response.to.have.status(415); pm.expect(pm.response.headers.get('Accept-Patch')).to.eql('application/merge-patch+json'); });"),
    req("JSON Merge Patch with If-Match → 200", "PATCH", "/v2/audiences/{{aud_id}}", op="updateAudience",
        headers={"Content-Type": "application/merge-patch+json", "If-Match": "{{aud_etag}}"},
        raw='{\n  "rules": { "min_orders": 2 }\n}',
        desc="RFC 7396: nested objects merge, so `countries` and `consent_channel` survive; only `min_orders` changes.",
        tests=SCHEMA + """pm.test('200 + schema', () => { pm.response.to.have.status(200); pm.response.to.have.jsonSchema(S.Audience); });
const a = pm.response.json();
pm.test('nested merge kept other rules', () => pm.expect(a.rules).to.eql({ countries: ['GB'], min_orders: 2, consent_channel: 'email' }));
pm.test('stricter rule → smaller audience', () => pm.expect(a.size).to.be.below(Number(pm.collectionVariables.get('aud_size_v1'))));
pm.test('ETag changed', () => pm.expect(pm.response.headers.get('ETag')).to.not.eql(pm.collectionVariables.get('aud_etag')));
pm.collectionVariables.set('stale_etag', pm.collectionVariables.get('aud_etag'));
pm.collectionVariables.set('aud_etag', pm.response.headers.get('ETag'));"""),
    req("PATCH with a stale ETag → 412", "PATCH", "/v2/audiences/{{aud_id}}", op="updateAudience",
        headers={"Content-Type": "application/merge-patch+json", "If-Match": "{{stale_etag}}"},
        raw='{"name": "Someone else\'s edit"}',
        tests="pm.test('412 Precondition Failed (optimistic concurrency)', () => pm.response.to.have.status(412));"),
    req("Merge Patch null removes a field", "PATCH", "/v2/audiences/{{aud_id}}", op="updateAudience",
        headers={"Content-Type": "application/merge-patch+json", "If-Match": "{{aud_etag}}"},
        raw='{"description": null}',
        tests="""pm.test('description cleared', () => pm.expect(pm.response.json().description).to.be.null);
pm.collectionVariables.set('aud_etag', pm.response.headers.get('ETag'));"""),
    req("Seed a second audience (dynamic variables)", "POST", "/v2/audiences", op="createAudience",
        headers=JSON_H, body={"name": "SMS opt-ins {{$randomInt}}", "brand_id": 1, "rules": {"consent_channel": "sms"}},
        desc="`{{$randomInt}}` is a built-in dynamic variable; others include `{{$guid}}`, `{{$timestamp}}`, `{{$isoTimestamp}}`.",
        tests="pm.test('201', () => pm.response.to.have.status(201));"),
    req("List page 1 (limit=1) → cursor", "GET", "/v2/audiences?brand_id=1&limit=1", op="listAudiences",
        tests=SCHEMA + """const b = pm.response.json();
pm.test('schema', () => pm.response.to.have.jsonSchema(S.AudienceList));
pm.test('has_more + next_cursor', () => { pm.expect(b.has_more).to.be.true; pm.expect(b.next_cursor).to.eql(b.data[0].id); });
pm.collectionVariables.set('aud_cursor', b.next_cursor);"""),
    req("List page 2 with cursor", "GET", "/v2/audiences?brand_id=1&limit=1&cursor={{aud_cursor}}",
        op="listAudiences",
        tests="""const b = pm.response.json();
pm.test('continues after cursor and ends', () => { pm.expect(b.data[0].id > pm.collectionVariables.get('aud_cursor')).to.be.true; pm.expect(b.has_more).to.be.false; });"""),
    req("Report: audiences (Visualizer)", "GET", "/v2/audiences?limit=100", op="listAudiences",
        desc="Open the **Visualize** tab in Postman to see an HTML table rendered by `pm.visualizer.set`. Newman/CLI ignore it.",
        tests="""const rows = pm.response.json().data;
pm.visualizer.set(`
<style>table{font-family:sans-serif;border-collapse:collapse}td,th{border:1px solid #ccc;padding:4px 8px}</style>
<table><tr><th>ID</th><th>Name</th><th>Rules</th><th>Size</th></tr>
{{#each rows}}<tr><td>{{id}}</td><td>{{name}}</td><td>{{rulesText}}</td><td>{{size}}</td></tr>{{/each}}</table>`,
  { rows: rows.map(r => Object.assign({}, r, { rulesText: JSON.stringify(r.rules) })) });
pm.test('report has rows', () => pm.expect(rows.length).to.be.at.least(2));"""),
]

# ----------------------------------------------------------------------------- 03 validation
validation = [
    req("Malformed JSON → 400", "POST", "/v2/audiences", op="createAudience", headers=JSON_H,
        raw='{"name": "broken", ', tests="pm.test('400', () => pm.response.to.have.status(400));"),
    req("Invalid body → 422 with JSON Pointers", "POST", "/v2/audiences", op="createAudience", headers=JSON_H,
        body={"name": "", "brand_id": 999, "rules": {"countries": ["XX"], "min_orders": -1}, "colour": "red"},
        tests=SCHEMA + """pm.test('422 + ValidationProblem schema', () => { pm.response.to.have.status(422); pm.response.to.have.jsonSchema(S.ValidationProblem); });
const ptrs = pm.response.json().errors.map(e => e.pointer);
pm.test('every bad field reported at once', () => pm.expect(ptrs).to.include.members(['/name', '/brand_id', '/rules/countries', '/rules/min_orders', '/colour']));"""),
    req("brand_id is immutable → 422", "PATCH", "/v2/audiences/{{aud_id}}", op="updateAudience",
        headers={"Content-Type": "application/merge-patch+json", "If-Match": "{{aud_etag}}"}, raw='{"brand_id": 2}',
        tests="pm.test('422 /brand_id', () => pm.expect(pm.response.json().errors[0].pointer).to.eql('/brand_id'));"),
    req("limit out of range → 422", "GET", "/v2/audiences?limit=0", op="listAudiences",
        tests="pm.test('422', () => pm.response.to.have.status(422));"),
    req("Unknown audience → 404", "GET", "/v2/audiences/aud_99999", op="getAudience",
        tests="pm.test('404', () => pm.response.to.have.status(404));"),
    req("Injection-shaped input is stored as data", "POST", "/v2/audiences", op="createAudience", headers=JSON_H,
        body={"name": "x'); DROP TABLE audiences;-- <script>alert(1)</script>", "brand_id": 2},
        desc="Negative security test: the API must treat it as an opaque string and return it unchanged (encoding is the UI's job).",
        tests="pm.test('stored verbatim', () => { pm.response.to.have.status(201); pm.expect(pm.response.json().name).to.include('DROP TABLE'); });"),
]

# ----------------------------------------------------------------------------- 04 async
exports = [
    req("Start export → 202 + Location", "POST", "/v2/exports", op="createExport", headers=JSON_H,
        body={"audience_id": "{{aud_id}}", "format": "ndjson"},
        tests=SCHEMA + """pm.test('202 Accepted + schema', () => { pm.response.to.have.status(202); pm.response.to.have.jsonSchema(S.Export); });
pm.test('Location + Retry-After', () => { pm.expect(pm.response.headers.get('Location')).to.match(/^\\/v2\\/exports\\/exp_/); pm.expect(pm.response.headers.has('Retry-After')).to.be.true; });
pm.collectionVariables.set('export_id', pm.response.json().id);
pm.collectionVariables.set('poll_count', 0);"""),
    req("Poll export until done (setNextRequest loop)", "GET", "/v2/exports/{{export_id}}", op="getExport",
        pre="""// Honour Retry-After from the previous poll before calling again (sandbox supports setTimeout)
const wait = Number(pm.collectionVariables.get('retry_after_ms') || 0);
if (wait) setTimeout(() => {}, wait);""",
        desc="Workflow control: loops on itself until `status` is `succeeded`, with a max-attempts guard. In the Collection Runner, Newman and Postman CLI this runs as a real polling loop.",
        tests=SCHEMA + """const e = pm.response.json();
const n = Number(pm.collectionVariables.get('poll_count')) + 1;
pm.collectionVariables.set('poll_count', n);
pm.test(`poll ${n}: valid Export`, () => pm.response.to.have.jsonSchema(S.Export));
if (e.status !== 'succeeded' && n < 10) {
  pm.collectionVariables.set('retry_after_ms', Number(pm.response.headers.get('Retry-After') || 1) * 1000);
  pm.execution.setNextRequest(pm.info.requestName);
} else {
  pm.collectionVariables.set('retry_after_ms', 0);
  pm.test('finished within 10 polls', () => pm.expect(e.status).to.eql('succeeded'));
  pm.test('no Retry-After once done', () => pm.expect(pm.response.headers.has('Retry-After')).to.be.false);
  pm.collectionVariables.set('export_rows', e.row_count);
}"""),
    req("Download NDJSON: hashed PII only", "GET", "/v2/exports/{{export_id}}/download", op="downloadExport",
        tests="""const lines = pm.response.text().trim().split('\\n').map(JSON.parse);
pm.test('row_count matches', () => pm.expect(lines.length).to.eql(Number(pm.collectionVariables.get('export_rows'))));
pm.test('every row has a SHA-256 email and no raw email', () => lines.forEach(r => {
  pm.expect(r.email_sha256).to.match(/^[a-f0-9]{64}$/);
  pm.expect(r).to.not.have.property('email');
}));
pm.test('rules honoured (GB, ≥2 orders)', () => lines.forEach(r => { pm.expect(r.country).to.eql('GB'); pm.expect(r.orders).to.be.at.least(2); }));"""),
]

# ----------------------------------------------------------------------------- 05 data-driven
data_driven = [
    req("Create audience from data row", "POST", "/v2/audiences", op="createAudience", headers=JSON_H,
        raw="{{audience_body}}",
        pre="""// Data-driven: each CSV row (pm.iterationData) becomes one request. Without a data file it
// falls back to one valid row, so the folder also runs in a normal collection run.
const d = (k, dflt) => pm.iterationData.has(k) ? pm.iterationData.get(k) : dflt;
if (pm.info.iteration === 0) pm.collectionVariables.set('run_key', String(Date.now()).slice(-6));
const body = { name: `${d('name', 'Default row')} #${pm.collectionVariables.get('run_key')}`, brand_id: Number(d('brand_id', 3)), rules: {} };
const countries = d('countries', 'GB|IE');
if (countries) body.rules.countries = String(countries).split('|');
if (d('min_orders', '') !== '') body.rules.min_orders = Number(d('min_orders'));
if (d('consent_channel', '')) body.rules.consent_channel = d('consent_channel');
pm.variables.set('audience_body', JSON.stringify(body));   // local scope: this request only""",
        tests="""const d = (k, dflt) => pm.iterationData.has(k) ? pm.iterationData.get(k) : dflt;
const expected = Number(d('expected_status', 201));
pm.test(`row ${pm.info.iteration + 1}: ${d('case', 'valid default')} → ${expected}`, () => pm.response.to.have.status(expected));
if (expected === 422) {
  pm.test(`reports ${d('expected_pointer')}`, () => pm.expect(pm.response.json().errors.map(e => e.pointer)).to.include(d('expected_pointer')));
}"""),
]

# ----------------------------------------------------------------------------- 06 cleanup
cleanup = [
    req("Delete audience → 204", "DELETE", "/v2/audiences/{{aud_id}}", op="deleteAudience",
        tests="pm.test('204 No Content', () => pm.response.to.have.status(204));"),
    req("Deleted audience → 404", "GET", "/v2/audiences/{{aud_id}}", op="getAudience",
        tests="pm.test('404 after delete', () => pm.response.to.have.status(404));"),
    req("Export of deleted audience → 422", "POST", "/v2/exports", op="createExport", headers=JSON_H,
        body={"audience_id": "{{aud_id}}"},
        tests="pm.test('422 /audience_id', () => pm.expect(pm.response.json().errors[0].pointer).to.eql('/audience_id'));"),
]

FOLDERS = [
    folder("00 Setup", "Reset the mock so every run starts clean.", setup),
    folder("01 OAuth 2.0 and token lifecycle",
           "Client credentials, scopes, HTTP Basic client auth, RFC 6750 errors, a token cache in the collection pre-request, and self-healing refresh on 401.",
           oauth),
    folder("02 CRUD, caching and concurrency",
           "Request chaining with collection variables; 201 + Location; ETag / If-None-Match (304); If-Match (412/428); JSON Merge Patch; cursor pagination; Visualizer.",
           crud),
    folder("03 Validation and negative tests",
           "Malformed JSON, 422 problem details with JSON Pointers, immutable fields, range checks, 404, injection-shaped input.",
           validation),
    folder("04 Async export workflow",
           "202 Accepted → poll with Retry-After in a setNextRequest loop → download and verify NDJSON.", exports),
    folder("05 Data-driven (run with -d data/audiences.csv)",
           "One request, many rows: valid, invalid and conflicting audiences, each with its expected status.",
           data_driven),
    folder("06 Cleanup", "Delete and prove it's gone.", cleanup),
]


def strip_ops(node):
    if isinstance(node, dict):
        return {k: strip_ops(v) for k, v in node.items() if k != "_op"}
    if isinstance(node, list):
        return [strip_ops(v) for v in node]
    return node


def build() -> dict[Path, str]:
    spec = load_spec()
    schemas = inline_schemas(spec)
    covered = {i["_op"] for f in FOLDERS for i in f["item"] if "_op" in i}
    missing = operation_ids(spec) - covered
    if missing:
        sys.exit(f"Contract coverage gate failed: no request for {sorted(missing)}")
    unknown = covered - operation_ids(spec)
    if unknown:
        sys.exit(f"Requests reference operationIds not in the spec: {sorted(unknown)}")

    collection = {
        "info": {
            "name": "SA Labs: Postman expert (ESP API v2)",
            "_postman_id": "6f1f6c55-3d0e-4d6b-9c55-1a2b3c4d5e6f",
            "description": (
                "Expert-level Postman patterns against the local ESP Lab mock API v2.\n\n"
                "Contract: `labs/postman-expert/openapi/esp-v2.openapi.yaml`. Generated by "
                "`labs/postman-expert/scripts/build_collection.py`; edit the script, not this file.\n\n"
                "Start the mock: `uvicorn labs.shared.mock_api.app:app --port 8080`, select the "
                "**ESP Lab v2 (local)** environment and run the collection."),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{access_token}}", "type": "string"}]},
        "event": [script("prerequest", COLLECTION_PRE), script("test", COLLECTION_TEST)],
        "variable": [
            {"key": "schemas", "value": json.dumps(schemas, separators=(",", ":")),
             "description": "OpenAPI component schemas, $refs inlined. Regenerated from the spec."},
            {"key": "access_token", "value": ""},
            {"key": "token_expires_at", "value": ""},
            {"key": "token_fetches", "value": "0"},
        ],
        "item": strip_ops(FOLDERS),
    }
    environment = {
        "name": "ESP Lab v2 (local)",
        "values": [
            {"key": "base_url", "value": "http://localhost:8080", "type": "default", "enabled": True},
            {"key": "client_id", "value": "lab-client", "type": "default", "enabled": True},
            {"key": "client_secret", "value": "lab-secret", "type": "secret", "enabled": True},
            {"key": "readonly_secret", "value": "readonly-secret", "type": "secret", "enabled": True},
            {"key": "latency_budget_ms", "value": "1500", "type": "default", "enabled": True},
        ],
        "_postman_variable_scope": "environment",
    }
    return {
        COLLECTION: json.dumps(collection, indent=2, ensure_ascii=False) + "\n",
        ENVIRONMENT: json.dumps(environment, indent=2) + "\n",
    }


def main() -> None:
    files = build()
    if "--check" in sys.argv:
        stale = [str(p.relative_to(ROOT)) for p, text in files.items() if not p.exists() or p.read_text() != text]
        if stale:
            sys.exit(f"Stale generated files (run build_collection.py): {stale}")
        print("Generated Postman files are up to date.")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for p, text in files.items():
        p.write_text(text)
        print(f"wrote {p.relative_to(ROOT)}")
    n = sum(len(f["item"]) for f in FOLDERS)
    print(f"{len(FOLDERS)} folders, {n} requests; covers every operationId in the spec")


if __name__ == "__main__":
    main()

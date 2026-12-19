// Run: cd labs/databricks/js && npm test
// An in-process mock of the Statement Execution API: async states, chunking, 429s, failures.
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { DbsqlClient, DatabricksError, toParam, convert } from '../dbsqlClient.js';

const TOKEN = 'dapi-js-test';
const seen = { bodies: [], rateLimit: 0, cancels: 0 };
const statements = new Map();
let n = 0;

function view(id) {
  const s = statements.get(id);
  if (s.status.state !== 'SUCCEEDED') return { statement_id: id, status: s.status };
  return {
    statement_id: id, status: s.status,
    manifest: { schema: { columns: s.cols }, total_row_count: s.chunks.flat().length, total_chunk_count: s.chunks.length },
    result: chunk(id, 0),
  };
}
function chunk(id, i) {
  const s = statements.get(id);
  const out = { chunk_index: i, data_array: s.chunks[i] };
  if (i + 1 < s.chunks.length) out.next_chunk_internal_link = `/api/2.0/sql/statements/${id}/result/chunks/${i + 1}`;
  return out;
}

const server = http.createServer(async (req, res) => {
  const send = (code, obj, headers = {}) => { res.writeHead(code, { 'content-type': 'application/json', ...headers }); res.end(JSON.stringify(obj)); };
  if (req.headers.authorization !== `Bearer ${TOKEN}`) return send(401, { error_code: 'UNAUTHENTICATED', message: 'Invalid access token.' });
  if (seen.rateLimit > 0) { seen.rateLimit--; return send(429, { error_code: 'REQUEST_LIMIT_EXCEEDED', message: 'slow down' }, { 'retry-after': '0' }); }
  let body = '';
  for await (const c of req) body += c;
  const url = new URL(req.url, 'http://x');
  if (req.method === 'POST' && url.pathname === '/api/2.0/sql/statements') {
    const b = JSON.parse(body);
    seen.bodies.push(b);
    const id = `stmt-${++n}`;
    if (b.statement.includes('bad_table')) {
      statements.set(id, { status: { state: 'FAILED', error: { error_code: 'TABLE_OR_VIEW_NOT_FOUND', message: '[TABLE_OR_VIEW_NOT_FOUND] bad_table' } } });
    } else if (b.statement.includes('forever')) {
      statements.set(id, { status: { state: 'RUNNING' }, forever: true });
    } else {
      const cols = [{ name: 'contact_id', type_name: 'LONG' }, { name: 'revenue', type_name: 'DECIMAL' }, { name: 'opted_in', type_name: 'BOOLEAN' }, { name: 'ctr', type_name: 'DOUBLE' }];
      const rows = Array.from({ length: 250 }, (_, i) => [String(i + 1), '19.99', i % 2 ? 'true' : 'false', '0.125']);
      rows[0][0] = '9007199254740993';                                  // > 2^53
      const pending = b.wait_timeout === '0s';
      statements.set(id, { status: { state: pending ? 'PENDING' : 'SUCCEEDED' }, next: pending ? ['RUNNING', 'SUCCEEDED'] : [], cols, chunks: [rows.slice(0, 100), rows.slice(100, 200), rows.slice(200)] });
    }
    return send(200, view(id));
  }
  const m = url.pathname.match(/^\/api\/2\.0\/sql\/statements\/([^/]+)(?:\/(cancel|result\/chunks\/(\d+)))?$/);
  if (m) {
    const s = statements.get(m[1]);
    if (m[2] === 'cancel') { seen.cancels++; s.status = { state: 'CANCELED' }; return send(200, {}); }
    if (m[3] !== undefined) return send(200, chunk(m[1], Number(m[3])));
    if (s.next?.length) s.status = { state: s.next.shift() };
    return send(200, view(m[1]));
  }
  send(404, { error_code: 'NOT_FOUND', message: 'no route' });
});

let host;
before(async () => { await new Promise((r) => server.listen(0, '127.0.0.1', r)); host = `http://127.0.0.1:${server.address().port}`; });
after(() => server.close());
const client = (o = {}) => new DbsqlClient({ host, token: TOKEN, warehouseId: 'wh-1', pollMs: 5, ...o });

test('parameters are typed strings, never interpolated into SQL', () => {
  assert.deepEqual(toParam('brand', 3), { name: 'brand', value: '3', type: 'BIGINT' });
  assert.deepEqual(toParam('rate', 0.5), { name: 'rate', value: '0.5', type: 'DOUBLE' });
  assert.deepEqual(toParam('vip', true), { name: 'vip', value: 'true', type: 'BOOLEAN' });
  assert.equal(toParam('email', "x' OR 1=1 --").value, "x' OR 1=1 --");
});

test('values are converted by column type; big IDs keep precision; money stays exact', () => {
  assert.equal(convert('42', 'INT'), 42);
  assert.equal(convert('9007199254740993', 'LONG'), 9007199254740993n);
  assert.equal(convert('19.99', 'DECIMAL'), '19.99');
  assert.equal(convert(null, 'STRING'), null);
});

test('query follows every chunk link and returns typed rows', async () => {
  const rows = await client({ catalog: 'esp_lab', schema: 'esp_gold' }).query('SELECT * FROM esp_gold.contact_rfm WHERE brand_id = :brand', { brand: 3 });
  assert.equal(rows.length, 250);
  assert.equal(rows[0].contact_id, 9007199254740993n);
  assert.equal(rows[1].opted_in, true);
  const sent = seen.bodies.at(-1);
  assert.equal(sent.catalog, 'esp_lab');
  assert.deepEqual(sent.parameters, [{ name: 'brand', value: '3', type: 'BIGINT' }]);
  assert.equal(sent.disposition, 'INLINE');
});

test('async statements are polled PENDING → RUNNING → SUCCEEDED', async () => {
  const rows = await client().query('SELECT 1', {}, { waitTimeout: '0s' });
  assert.equal(rows.length, 250);
});

test('429s are retried using Retry-After', async () => {
  seen.rateLimit = 2;
  const rows = await client().query('SELECT 1');
  assert.equal(rows.length, 250);
});

test('SQL errors surface the Databricks error code', async () => {
  await assert.rejects(client().query('SELECT * FROM bad_table'), (e) => e instanceof DatabricksError && e.errorCode === 'TABLE_OR_VIEW_NOT_FOUND');
});

test('a statement past the deadline is cancelled server-side', async () => {
  const before = seen.cancels;
  await assert.rejects(client({ maxWaitMs: 30 }).query('SELECT forever'), (e) => e.errorCode === 'TIMEOUT');
  assert.equal(seen.cancels, before + 1);
});

test('bad token fails fast with 401', async () => {
  await assert.rejects(new DbsqlClient({ host, token: 'nope', warehouseId: 'w' }).query('SELECT 1'), (e) => e.status === 401);
});

// Run: cd labs/javascript && npm test     (Node 18+; no dependencies)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';

import { ecommerceEvent, purchase, toItem, validate, itemsValue } from '../src/datalayer.js';
import { LabApiClient, ApiError } from '../src/apiClient.js';
import { sha256, normalisePhone, enhancedConversionsUserData } from '../src/hashing.js';
import { createWebhookServer, sign, verify } from '../src/webhookServer.js';
import { installSpaTracking } from '../src/spaTracking.js';

const boot = { id: 'SKU-1', name: 'Trail Boot', price: 89, brand: 'Northwind', category: 'Footwear' };
const jacket = { id: 'SKU-2', name: 'Storm Jacket', price: 129.99 };

// ---------------------------------------------------------------- J1 data layer
test('ecommerce event clears previous object and sums value', () => {
  const [clear, evt] = ecommerceEvent('add_to_cart', { items: [toItem(boot, 2), toItem(jacket)] });
  assert.deepEqual(clear, { ecommerce: null });
  assert.equal(evt.ecommerce.value, 307.99);
  assert.deepEqual(validate(evt), []);
});

test('validator catches the classic GA4 bugs', () => {
  const bad = { event: 'purchase', ecommerce: { currency: 'gbp', value: 10, items: [{ item_id: 'X', price: '5', colour: 'red' }] } };
  const errs = validate(bad);
  assert.ok(errs.some((e) => e.includes('currency')));
  assert.ok(errs.some((e) => e.includes('price must be a number')));
  assert.ok(errs.some((e) => e.includes('colour')));
  assert.ok(errs.some((e) => e.includes('transaction_id')));
});

test('purchase includes transaction_id and floating-point-safe value', () => {
  const [, p] = purchase({ transactionId: 'T-1', items: [toItem({ id: 'a', name: 'a', price: 0.1 }), toItem({ id: 'b', name: 'b', price: 0.2 })] });
  assert.equal(p.ecommerce.value, 0.3);
  assert.equal(p.ecommerce.transaction_id, 'T-1');
  assert.equal(itemsValue(p.ecommerce.items), 0.3);
});

// ---------------------------------------------------------------- J2 API client (tiny local mock)
function startMock() {
  let flaky = 0;
  const idem = new Map();
  const server = createServer((req, res) => {
    const url = new URL(req.url, 'http://x');
    if (req.headers['x-api-key'] !== 'lab-key') return res.writeHead(401).end('bad key');
    if (url.pathname === '/v1/flaky') {
      flaky++;
      if (flaky <= 2) return res.writeHead(503, { 'Retry-After': '0' }).end('down');
      return res.writeHead(200, { 'Content-Type': 'application/json' }).end('{"ok":true}');
    }
    if (url.pathname === '/v1/contacts') {
      const after = Number(url.searchParams.get('cursor') ?? 0);
      const limit = Number(url.searchParams.get('limit'));
      const all = Array.from({ length: 23 }, (_, i) => ({ contact_id: i + 1 }));
      const page = all.filter((c) => c.contact_id > after).slice(0, limit);
      const hasMore = page.length && page.at(-1).contact_id < 23;
      return res.writeHead(200).end(JSON.stringify({ data: page, has_more: !!hasMore, next_cursor: hasMore ? String(page.at(-1).contact_id) : null }));
    }
    if (url.pathname === '/v1/events') {
      const key = req.headers['idempotency-key'];
      if (idem.has(key)) return res.writeHead(200, { 'Idempotent-Replayed': 'true' }).end(idem.get(key));
      const body = JSON.stringify({ accepted: true, message_id: crypto.randomUUID() });
      idem.set(key, body);
      return res.writeHead(202).end(body);
    }
    res.writeHead(404).end();
  });
  return new Promise((r) => server.listen(0, () => r(server)));
}

test('API client: retries, pagination, idempotency, auth errors', async () => {
  const server = await startMock();
  const baseUrl = `http://localhost:${server.address().port}`;
  try {
    const c = new LabApiClient({ baseUrl, sleep: async () => {} });
    assert.deepEqual(await (await c.request('GET', '/v1/flaky')).json(), { ok: true });
    assert.equal(c.retriesMade, 2);

    const ids = [];
    for await (const ct of c.contacts({ pageSize: 5 })) ids.push(ct.contact_id);
    assert.equal(ids.length, 23);

    const a = await c.track('Order Completed', 'U1', {}, 'k1');
    const b = await c.track('Order Completed', 'U1', {}, 'k1');
    assert.equal(a.status, 202);
    assert.ok(b.replayed && a.message_id === b.message_id);

    const bad = new LabApiClient({ baseUrl, apiKey: 'nope', sleep: async () => {} });
    await assert.rejects(bad.request('GET', '/v1/flaky'), (e) => e instanceof ApiError && e.status === 401);
  } finally {
    server.close();
  }
});

// ---------------------------------------------------------------- J3 hashing
test('hashing matches the Python lab and normalises UK phones', async () => {
  // Same value as Python's hashlib.sha256(b'jane.doe@example.com'): both labs agree
  assert.equal(await sha256('jane.doe@example.com'),
    '86e0b9e56c17cc4d12387e1949b85053fbe73bc3ce5a1188713a9d300cc6133d');
  assert.equal(normalisePhone('07700 900123'), '447700900123');
  const ud = await enhancedConversionsUserData({ email: ' Jane.Doe@Example.com ', phone: '07700 900123' });
  assert.equal(ud.sha256_email_address, await sha256('jane.doe@example.com'));
  assert.equal(ud.sha256_phone_number.length, 64);
});

// ---------------------------------------------------------------- J4 webhooks
test('webhook server verifies signatures and dedupes', async () => {
  const processed = [];
  const server = createWebhookServer({ onEvent: (e) => processed.push(e.id) });
  await new Promise((r) => server.listen(0, r));
  const url = `http://localhost:${server.address().port}/webhooks/orders`;
  const raw = JSON.stringify({ id: 'evt_9', type: 'order.created' });
  const ts = Math.floor(Date.now() / 1000);
  const header = `t=${ts},v1=${sign(raw, ts)}`;
  try {
    const ok = await (await fetch(url, { method: 'POST', body: raw, headers: { 'X-Lab-Signature': header } })).json();
    const dup = await (await fetch(url, { method: 'POST', body: raw, headers: { 'X-Lab-Signature': header } })).json();
    const tampered = await fetch(url, { method: 'POST', body: raw + ' ', headers: { 'X-Lab-Signature': header } });
    assert.deepEqual(ok, { received: true, duplicate: false });
    assert.equal(dup.duplicate, true);
    assert.equal(tampered.status, 401);
    await new Promise((r) => setImmediate(r));
    assert.deepEqual(processed, ['evt_9']);
    assert.equal(verify(raw, `t=${ts - 3600},v1=${sign(raw, ts - 3600)}`), false); // stale
  } finally {
    server.close();
  }
});

// ---------------------------------------------------------------- J5 SPA tracking
test('SPA tracking pushes one page_view per route change', async () => {
  const listeners = {};
  const win = {
    location: { pathname: '/', search: '', href: 'https://shop.example.com/', origin: 'https://shop.example.com' },
    document: { title: 'Shop' },
    history: {
      pushState(_s, _t, path) { win.location.pathname = path; win.location.href = win.location.origin + path; },
      replaceState(_s, _t, path) { win.location.pathname = path; win.location.href = win.location.origin + path; },
    },
    addEventListener: (t, fn) => { listeners[t] = fn; },
  };
  const dl = installSpaTracking(win, { debounceMs: 0 });
  win.history.pushState({}, '', '/products/boot');
  await new Promise((r) => setTimeout(r, 5));
  win.history.replaceState({}, '', '/products/boot');   // same path → ignored
  await new Promise((r) => setTimeout(r, 5));
  win.history.pushState({}, '', '/basket');
  await new Promise((r) => setTimeout(r, 5));
  assert.deepEqual(dl.map((d) => d.page_path), ['/products/boot', '/basket']);
  assert.equal(dl[1].page_referrer, 'https://shop.example.com/products/boot');
});

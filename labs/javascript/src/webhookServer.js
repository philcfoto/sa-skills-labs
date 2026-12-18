/**
 * Lab J4: dependency-free Node webhook receiver (node:http + node:crypto).
 * Verifies `X-Lab-Signature: t=<unix>,v1=<hex hmac>` over the RAW body,
 * rejects stale timestamps, dedupes event IDs, acknowledges immediately.
 *
 *   node src/webhookServer.js        → listens on :8091, POST /webhooks/orders
 */
import { createServer } from 'node:http';
import { createHmac, timingSafeEqual } from 'node:crypto';

export const SECRET = process.env.WEBHOOK_SECRET ?? 'whsec_lab_secret';
const TOLERANCE_S = 300;

export function sign(rawBody, timestamp, secret = SECRET) {
  return createHmac('sha256', secret).update(`${timestamp}.`).update(rawBody).digest('hex');
}

export function verify(rawBody, header, { secret = SECRET, now = Math.floor(Date.now() / 1000) } = {}) {
  const parts = Object.fromEntries((header ?? '').split(',').map((p) => p.split('=')));
  const ts = Number(parts.t);
  if (!ts || !parts.v1 || Math.abs(now - ts) > TOLERANCE_S) return false;
  const expected = Buffer.from(sign(rawBody, ts, secret), 'hex');
  const given = Buffer.from(parts.v1, 'hex');
  return expected.length === given.length && timingSafeEqual(expected, given);
}

export function createWebhookServer({ onEvent = () => {} } = {}) {
  const seen = new Set();
  return createServer((req, res) => {
    if (req.method !== 'POST' || req.url !== '/webhooks/orders') {
      res.writeHead(404).end();
      return;
    }
    const chunks = [];
    req.on('data', (c) => chunks.push(c));
    req.on('end', () => {
      const raw = Buffer.concat(chunks);
      if (!verify(raw, req.headers['x-lab-signature'])) {
        res.writeHead(401, { 'Content-Type': 'application/json' }).end('{"error":"invalid signature"}');
        return;
      }
      const event = JSON.parse(raw);
      const duplicate = seen.has(event.id);
      if (!duplicate) {
        seen.add(event.id);
        setImmediate(() => onEvent(event)); // ack first, process after
      }
      res.writeHead(200, { 'Content-Type': 'application/json' }).end(JSON.stringify({ received: true, duplicate }));
    });
  });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  createWebhookServer({ onEvent: (e) => console.log('processed', e.type, e.id) })
    .listen(8091, () => console.log('Webhook receiver on http://localhost:8091/webhooks/orders'));
}

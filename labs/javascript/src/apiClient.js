/**
 * Lab J2: fetch-based API client (Node 18+ or browser).
 * Retries with exponential backoff + Retry-After, timeouts via AbortSignal,
 * cursor pagination with an async generator, idempotency keys for POSTs.
 */

const RETRYABLE = new Set([429, 500, 502, 503, 504]);

export class ApiError extends Error {
  constructor(status, body) {
    super(`HTTP ${status}: ${String(body).slice(0, 200)}`);
    this.status = status;
  }
}

export class LabApiClient {
  constructor({
    baseUrl = process.env.LAB_API_URL ?? 'http://localhost:8080',
    apiKey = process.env.LAB_API_KEY ?? 'lab-key',
    maxRetries = 4, backoffMs = 500, timeoutMs = 10_000,
    sleep = (ms) => new Promise((r) => setTimeout(r, ms)),
    fetchImpl = globalThis.fetch,
  } = {}) {
    Object.assign(this, { baseUrl: baseUrl.replace(/\/$/, ''), apiKey, maxRetries, backoffMs, timeoutMs, sleep, fetchImpl });
    this.retriesMade = 0;
  }

  async request(method, path, { params, body, headers = {} } = {}) {
    const url = new URL(this.baseUrl + path);
    Object.entries(params ?? {}).forEach(([k, v]) => v !== undefined && url.searchParams.set(k, v));
    const init = {
      method,
      headers: { 'X-API-Key': this.apiKey, ...(body ? { 'Content-Type': 'application/json' } : {}), ...headers },
      body: body ? JSON.stringify(body) : undefined,
    };
    let res;
    for (let attempt = 0; attempt <= this.maxRetries; attempt++) {
      res = await this.fetchImpl(url, { ...init, signal: AbortSignal.timeout(this.timeoutMs) });
      if (!RETRYABLE.has(res.status) || attempt === this.maxRetries) break;
      this.retriesMade++;
      await this.sleep(this.delayMs(attempt, res.headers.get('Retry-After')));
    }
    if (!res.ok) throw new ApiError(res.status, await res.text());
    return res;
  }

  delayMs(attempt, retryAfter) {
    const secs = Number(retryAfter);
    if (retryAfter && Number.isFinite(secs)) return secs * 1000;
    return this.backoffMs * 2 ** attempt + Math.random() * 100;
  }

  async *contacts({ brandId, pageSize = 100 } = {}) {
    let cursor;
    do {
      const page = await (await this.request('GET', '/v1/contacts', {
        params: { brand_id: brandId, limit: pageSize, cursor },
      })).json();
      yield* page.data;
      cursor = page.has_more ? page.next_cursor : undefined;
    } while (cursor);
  }

  async track(event, userId, properties = {}, idempotencyKey = crypto.randomUUID()) {
    const res = await this.request('POST', '/v1/events', {
      body: { event, user_id: userId, properties },
      headers: { 'Idempotency-Key': idempotencyKey },
    });
    return { status: res.status, replayed: res.headers.get('Idempotent-Replayed') === 'true', ...(await res.json()) };
  }
}

// node src/apiClient.js  (with the mock API running on :8080)
if (import.meta.url === `file://${process.argv[1]}`) {
  const c = new LabApiClient();
  let n = 0;
  for await (const _ of c.contacts({ brandId: 1, pageSize: 50 })) n++;
  console.log('brand 1 contacts:', n);
  console.log(await (await c.request('GET', '/v1/flaky', { params: { key: crypto.randomUUID() } })).json(),
    'retries:', c.retriesMade);
}

// D7: Query a Databricks SQL warehouse from JavaScript with the Statement Execution API 2.0.
// Zero dependencies (global fetch), so it runs in Node 20+, Databricks Apps (Node), Vercel/Cloudflare
// functions, or a backend-for-frontend. NEVER call this from a browser: the token would be exposed.
//
//   const db = new DbsqlClient({ host: process.env.DATABRICKS_HOST, token, warehouseId });
//   const rows = await db.query('SELECT * FROM esp_gold.contact_rfm WHERE brand_id = :brand', { brand: 3 });
//
// The official @databricks/sql package (Thrift) is the alternative for long-lived Node servers.

const TERMINAL = new Set(['SUCCEEDED', 'FAILED', 'CANCELED', 'CLOSED']);

export class DatabricksError extends Error {
  constructor(message, { errorCode, status } = {}) {
    super(message);
    this.name = 'DatabricksError';
    this.errorCode = errorCode;
    this.status = status;
  }
}

/** Named parameter in the API's shape: values are strings plus an explicit SQL type. */
export function toParam(name, value) {
  if (typeof value === 'boolean') return { name, value: String(value), type: 'BOOLEAN' };
  if (typeof value === 'bigint') return { name, value: value.toString(), type: 'BIGINT' };
  if (typeof value === 'number') {
    return Number.isInteger(value) ? { name, value: String(value), type: 'BIGINT' } : { name, value: String(value), type: 'DOUBLE' };
  }
  if (value instanceof Date) return { name, value: value.toISOString(), type: 'TIMESTAMP' };
  if (value === null || value === undefined) return { name, value: null, type: 'STRING' };
  return { name, value: String(value), type: 'STRING' };
}

/** The API returns every value as a string. LONG/DECIMAL stay strings when unsafe for JS numbers. */
export function convert(value, typeName) {
  if (value === null || value === undefined) return null;
  switch (typeName) {
    case 'INT': case 'SHORT': case 'BYTE': case 'DOUBLE': case 'FLOAT':
      return Number(value);
    case 'LONG': case 'BIGINT': {
      const n = Number(value);
      return Number.isSafeInteger(n) ? n : BigInt(value);     // IDs above 2^53 must not lose precision
    }
    case 'DECIMAL':
      return value;                                            // money: keep exact; format or use a decimal lib
    case 'BOOLEAN':
      return value === 'true';
    default:
      return value;
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export class DbsqlClient {
  constructor({ host, token, warehouseId, catalog, schema, pollMs = 500, maxWaitMs = 300_000, maxRetries = 5, fetchImpl = fetch }) {
    if (!host || !token || !warehouseId) throw new Error('host, token and warehouseId are required');
    Object.assign(this, { host: host.replace(/\/$/, ''), token, warehouseId, catalog, schema, pollMs, maxWaitMs, maxRetries, fetchImpl });
  }

  async #call(method, path, body) {
    for (let attempt = 0; ; attempt++) {
      const res = await this.fetchImpl(`${this.host}${path}`, {
        method,
        headers: { Authorization: `Bearer ${this.token}`, 'Content-Type': 'application/json' },
        body: body ? JSON.stringify(body) : undefined,
      });
      if ((res.status === 429 || res.status === 503) && attempt < this.maxRetries) {
        const retryAfter = Number(res.headers.get('retry-after'));
        await sleep(Math.min(Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter * 1000 : 2 ** attempt * 250, 30_000));
        continue;
      }
      const text = await res.text();
      const json = text ? JSON.parse(text) : {};
      if (!res.ok) {
        const d = json.detail ?? json;
        throw new DatabricksError(d.message ?? res.statusText, { errorCode: d.error_code, status: res.status });
      }
      return json;
    }
  }

  async query(statement, params = {}, { waitTimeout = '10s', signal } = {}) {
    let resp = await this.#call('POST', '/api/2.0/sql/statements', {
      warehouse_id: this.warehouseId, statement, wait_timeout: waitTimeout, on_wait_timeout: 'CONTINUE',
      disposition: 'INLINE', format: 'JSON_ARRAY',
      parameters: Object.entries(params).map(([k, v]) => toParam(k, v)),
      ...(this.catalog && { catalog: this.catalog }), ...(this.schema && { schema: this.schema }),
    });
    const id = resp.statement_id;
    const deadline = Date.now() + this.maxWaitMs;
    let delay = this.pollMs;
    while (!TERMINAL.has(resp.status.state)) {
      if (Date.now() > deadline || signal?.aborted) {
        await this.#call('POST', `/api/2.0/sql/statements/${id}/cancel`);
        throw new DatabricksError(`statement ${id} cancelled`, { errorCode: signal?.aborted ? 'ABORTED' : 'TIMEOUT' });
      }
      await sleep(delay);
      delay = Math.min(delay * 2, 5000);
      resp = await this.#call('GET', `/api/2.0/sql/statements/${id}`);
    }
    if (resp.status.state !== 'SUCCEEDED') {
      const e = resp.status.error ?? {};
      throw new DatabricksError(e.message ?? resp.status.state, { errorCode: e.error_code ?? resp.status.state });
    }
    const cols = resp.manifest.schema.columns;
    const rows = [];
    let chunk = resp.result ?? {};
    for (;;) {
      for (const r of chunk.data_array ?? []) {
        rows.push(Object.fromEntries(cols.map((c, i) => [c.name, convert(r[i], c.type_name)])));
      }
      if (!chunk.next_chunk_internal_link) break;
      chunk = await this.#call('GET', chunk.next_chunk_internal_link);
    }
    if (resp.manifest.total_row_count !== undefined && resp.manifest.total_row_count !== rows.length) {
      throw new DatabricksError(`expected ${resp.manifest.total_row_count} rows, got ${rows.length}`, { errorCode: 'INCOMPLETE_RESULT' });
    }
    return rows;
  }
}

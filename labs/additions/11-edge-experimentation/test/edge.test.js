import { test } from "node:test";
import assert from "node:assert/strict";
import { assignVariant, decide, EXPERIMENT, isBot } from "../src/experiment.js";
import worker from "../src/cloudflare-worker.js";
import vercel from "../src/vercel-middleware.js";
import netlify from "../src/netlify-edge.js";

const req = (path = "/", headers = {}) => new Request(`https://shop.example${path}`, { headers });

test("assignment is deterministic and roughly 50/50", async () => {
  assert.equal(await assignVariant(EXPERIMENT, "visitor-1"), await assignVariant(EXPERIMENT, "visitor-1"));
  const counts = { control: 0, urgency: 0 };
  for (let i = 0; i < 2000; i++) counts[await assignVariant(EXPERIMENT, `v${i}`)]++;
  assert.ok(Math.abs(counts.control - 1000) < 100, JSON.stringify(counts));
});

test("bots and synthetic monitors always get control", async () => {
  assert.ok(isBot("Mozilla/5.0 (compatible; Googlebot/2.1)"));
  const d = await decide(req("/", { "user-agent": "HeadlessChrome RapidSpike" }));
  assert.equal(d.variant, "control");
  assert.equal(d.setCookies.length, 0);
});

test("no cookies are written without analytics consent", async () => {
  const d = await decide(req("/", { cookie: "consent_analytics=denied" }));
  assert.ok(d.variant);
  assert.equal(d.setCookies.length, 0);
});

test("with consent, assignment is persisted and sticky", async () => {
  const d = await decide(req("/", { cookie: "consent_analytics=granted; vid=abc" }));
  assert.ok(d.setCookies.some((c) => c.startsWith(`${EXPERIMENT.cookie}=${d.variant}`)));
  const again = await decide(req("/", { cookie: `consent_analytics=granted; vid=zzz; ${EXPERIMENT.cookie}=${d.variant}` }));
  assert.equal(again.variant, d.variant);
  assert.equal(again.setCookies.length, 0);
});

test("QA override via ?variant= for preview deployments", async () => {
  const d = await decide(req("/?variant=urgency"));
  assert.equal(d.rewritePath, "/variants/urgency/");
});

test("geo banner from the platform's country signal", async () => {
  const banner = async (country) => decodeURIComponent((await decide(req("/basket"), { country })).headers["x-geo-banner"]);
  assert.match(await banner("us"), /\$75/);
  assert.match(await banner("FR"), /UK/); // fallback
});

test("Cloudflare Worker proxies the right origin path and decorates the response", async () => {
  let fetched;
  const fakeFetch = async (r) => { fetched = new URL(r.url); return new Response("<h1>hi</h1>", { headers: { "content-type": "text/html" } }); };
  const request = req("/?variant=urgency", { "user-agent": "Mozilla/5.0" });
  request.cf = { country: "IE" };
  const res = await worker.fetch(request, { ORIGIN: "https://origin.example" }, {}, fakeFetch);
  assert.equal(fetched.host, "origin.example");
  assert.equal(fetched.pathname, "/variants/urgency/");
  assert.match(decodeURIComponent(res.headers.get("x-geo-banner")), /Ireland/);
  assert.match(res.headers.get("server-timing"), /^edge;dur=/);
});

test("Vercel middleware emits a rewrite header", async () => {
  const res = await vercel(req("/?variant=urgency", { "x-vercel-ip-country": "GB" }));
  assert.equal(res.headers.get("x-middleware-rewrite"), "https://shop.example/variants/urgency/");
});

test("Netlify edge function uses context.rewrite for variants", async () => {
  let rewritten;
  const context = { geo: { country: { code: "GB" } }, rewrite: async (p) => { rewritten = p; return new Response("v"); }, next: async () => new Response("c") };
  const res = await netlify(req("/?variant=urgency"), context);
  assert.equal(rewritten, "/variants/urgency/");
  assert.equal(res.headers.get("x-experiment"), `${EXPERIMENT.id}=urgency`);
});

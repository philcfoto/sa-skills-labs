// Platform-neutral edge logic. Uses only Web-standard APIs (Request, Response, URL, crypto.subtle)
// so the same code runs on Cloudflare Workers, Vercel's Edge runtime, Netlify Edge (Deno) and Node 22.

export const EXPERIMENT = {
  id: "hero_copy_2026q4",
  variants: [
    { key: "control", weight: 50 },
    { key: "urgency", weight: 50 },
  ],
  cookie: "exp_hero_copy_2026q4",
  maxAgeDays: 30,
};

const BOT_UA = /bot|crawler|spider|headless|lighthouse|pingdom|rapidspike|datadog/i;

export const isBot = (ua = "") => BOT_UA.test(ua);

export function parseCookies(header = "") {
  return Object.fromEntries(
    header.split(";").map((c) => c.trim()).filter(Boolean).map((c) => {
      const i = c.indexOf("=");
      return [c.slice(0, i), decodeURIComponent(c.slice(i + 1))];
    }),
  );
}

/** Deterministic 0–99 bucket from SHA-256(experimentId:visitorId), so assignment is sticky without storage. */
export async function bucket(experimentId, visitorId) {
  const data = new TextEncoder().encode(`${experimentId}:${visitorId}`);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
  return ((hash[0] << 8) | hash[1]) % 100;
}

export async function assignVariant(experiment, visitorId) {
  const b = await bucket(experiment.id, visitorId);
  let cumulative = 0;
  for (const v of experiment.variants) {
    cumulative += v.weight;
    if (b < cumulative) return v.key;
  }
  return experiment.variants[0].key;
}

const GEO_BANNERS = {
  GB: "Free UK delivery over £50",
  IE: "Free delivery to Ireland over €60",
  US: "Free US shipping over $75",
};

/**
 * Decide what to do with a request. Returns a plain description that each platform adapter applies.
 * @param {Request} request
 * @param {{country?: string}} geo
 */
export async function decide(request, geo = {}) {
  const url = new URL(request.url);
  const ua = request.headers.get("user-agent") ?? "";
  const cookies = parseCookies(request.headers.get("cookie") ?? "");
  const country = (geo.country ?? request.headers.get("x-country") ?? "GB").toUpperCase();
  const decision = { rewritePath: null, setCookies: [], headers: {}, variant: null, country };

  // Header values must be ByteStrings (no "€"), so the banner is URI-encoded; the page decodes it.
  decision.headers["x-geo-banner"] = encodeURIComponent(GEO_BANNERS[country] ?? GEO_BANNERS.GB);

  // Only the homepage is in the experiment; bots and synthetic monitors always see control
  // so they don't pollute results (and monitors keep a stable baseline).
  if (url.pathname !== "/") return decision;
  if (isBot(ua)) {
    decision.variant = "control";
    decision.headers["x-experiment"] = `${EXPERIMENT.id}=control;bot`;
    return decision;
  }

  // Consent: the experiment cookie is set only with analytics consent (cookie set by the CMP).
  const consented = cookies.consent_analytics === "granted";
  let visitorId = cookies.vid;
  if (!visitorId) {
    visitorId = crypto.randomUUID();
    if (consented) decision.setCookies.push(`vid=${visitorId}; Path=/; Max-Age=${365 * 86400}; Secure; SameSite=Lax`);
  }
  const forced = url.searchParams.get("variant"); // QA override for preview deployments
  const variant = EXPERIMENT.variants.some((v) => v.key === forced)
    ? forced
    : cookies[EXPERIMENT.cookie] ?? (await assignVariant(EXPERIMENT, visitorId));

  if (consented && cookies[EXPERIMENT.cookie] !== variant) {
    decision.setCookies.push(`${EXPERIMENT.cookie}=${variant}; Path=/; Max-Age=${EXPERIMENT.maxAgeDays * 86400}; Secure; SameSite=Lax`);
  }
  decision.variant = variant;
  decision.rewritePath = variant === "control" ? "/" : `/variants/${variant}/`;
  decision.headers["x-experiment"] = `${EXPERIMENT.id}=${variant}`;
  decision.headers["vary"] = "Cookie";
  return decision;
}

/** Apply a decision to an origin response (used by Workers / Netlify where we proxy the origin). */
export function applyToResponse(originResponse, decision, startedAt) {
  const res = new Response(originResponse.body, originResponse);
  for (const [k, v] of Object.entries(decision.headers)) res.headers.set(k, v);
  for (const c of decision.setCookies) res.headers.append("set-cookie", c);
  if (startedAt !== undefined) res.headers.set("server-timing", `edge;dur=${Date.now() - startedAt}`);
  return res;
}

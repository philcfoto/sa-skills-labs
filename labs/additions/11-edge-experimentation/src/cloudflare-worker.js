// Cloudflare Worker (module syntax). request.cf.country is supplied by Cloudflare's edge.
import { decide, applyToResponse } from "./experiment.js";

export default {
  async fetch(request, env, ctx, fetchImpl = fetch) {
    const started = Date.now();
    const decision = await decide(request, { country: request.cf?.country });
    const originUrl = new URL(request.url);
    originUrl.host = new URL(env.ORIGIN ?? "https://example.com").host;
    if (decision.rewritePath) originUrl.pathname = decision.rewritePath;
    const originResponse = await fetchImpl(new Request(originUrl, request));
    return applyToResponse(originResponse, decision, started);
  },
};

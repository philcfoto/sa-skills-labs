// Netlify Edge Function (Deno). Place in netlify/edge-functions/experiment.js.
// context.geo.country.code comes from Netlify; context.rewrite() fetches the variant from the same site.
import { decide, applyToResponse } from "./experiment.js";

export default async (request, context) => {
  const started = Date.now();
  const decision = await decide(request, { country: context.geo?.country?.code });
  const response = decision.rewritePath && decision.rewritePath !== "/" ? await context.rewrite(decision.rewritePath) : await context.next();
  return applyToResponse(response, decision, started);
};

export const config = { path: "/" };

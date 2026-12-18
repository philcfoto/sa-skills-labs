// Vercel Routing Middleware (copy to middleware.js at the root of a Vercel project).
// Uses Web-standard Response plus Vercel's rewrite/next headers, so no framework is required.
import { decide } from "./experiment.js";

export const config = { matcher: ["/"] };

export default async function middleware(request) {
  const decision = await decide(request, { country: request.headers.get("x-vercel-ip-country") ?? undefined });
  const headers = new Headers(decision.headers);
  for (const c of decision.setCookies) headers.append("set-cookie", c);
  if (decision.rewritePath && decision.rewritePath !== "/") {
    headers.set("x-middleware-rewrite", new URL(decision.rewritePath, request.url).toString());
  } else {
    headers.set("x-middleware-next", "1");
  }
  return new Response(null, { headers });
}

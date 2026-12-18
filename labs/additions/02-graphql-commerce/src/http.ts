/** Minimal HTTP endpoint: POST /graphql {query, variables}. Header X-Client-Id selects the throttle bucket. */
import { createServer } from "node:http";
import { runGraphQL } from "./execute.ts";

const port = Number(process.env.PORT ?? 4000);

createServer(async (req, res) => {
  if (req.method !== "POST" || req.url !== "/graphql") {
    res.writeHead(404).end();
    return;
  }
  let body = "";
  for await (const chunk of req) body += chunk;
  const { query, variables } = JSON.parse(body || "{}");
  const result = await runGraphQL({ query, variables, clientId: String(req.headers["x-client-id"] ?? "anonymous") });
  const throttled = result.errors?.some((e: any) => e.extensions?.code === "THROTTLED");
  res.writeHead(throttled ? 429 : 200, { "content-type": "application/json" }).end(JSON.stringify(result));
}).listen(port, () => console.log(`GraphQL storefront on http://localhost:${port}/graphql`));

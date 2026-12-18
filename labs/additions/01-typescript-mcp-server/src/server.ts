import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import {
  type ApiResponse,
  CUSTOMERS,
  SEGMENTS,
  draftCampaign,
  findSegment,
  segmentSize,
  sendCampaign,
  toPublic,
} from "./domain.ts";

const channel = z.enum(["email", "sms", "push"]).describe("Messaging channel");

/** Convert the typed envelope into an MCP tool result (errors are returned, not thrown). */
function toResult<T>(res: ApiResponse<T>) {
  if (res.ok) return { content: [{ type: "text" as const, text: JSON.stringify(res.data, null, 2) }] };
  return { isError: true, content: [{ type: "text" as const, text: `${res.error.code}: ${res.error.message}` }] };
}

export function buildServer(opts: { allowWrites?: boolean } = {}): McpServer {
  const allowWrites = opts.allowWrites ?? process.env.ALLOW_WRITES === "true";
  const server = new McpServer({ name: "martech-demo-ts", version: "1.0.0" });

  server.registerTool(
    "list_segments",
    { title: "List segments", description: "List audience segments with IDs.", annotations: { readOnlyHint: true } },
    async () => toResult({ ok: true, data: SEGMENTS.map(({ id, name, description }) => ({ id, name, description })) }),
  );

  server.registerTool(
    "segment_size",
    {
      title: "Segment size",
      description: "Total members and consented (reachable) members for a channel.",
      inputSchema: { segment_id: z.string().min(1), channel },
      annotations: { readOnlyHint: true },
    },
    async ({ segment_id, channel }) => toResult(segmentSize(segment_id, channel)),
  );

  server.registerTool(
    "sample_profiles",
    {
      title: "Sample profiles",
      description: "Up to 5 privacy-safe profiles (first name + tier only) from a segment.",
      inputSchema: { segment_id: z.string(), limit: z.number().int().min(1).max(5).default(3) },
      annotations: { readOnlyHint: true },
    },
    async ({ segment_id, limit }) => {
      const seg = findSegment(segment_id);
      if (!seg.ok) return toResult(seg);
      return toResult({ ok: true, data: CUSTOMERS.filter(seg.data.rule).slice(0, limit).map(toPublic) });
    },
  );

  server.registerTool(
    "draft_campaign",
    {
      title: "Draft campaign",
      description: "Create a campaign draft. Returns an approval token for the HUMAN reviewer; does not send.",
      inputSchema: { segment_id: z.string(), channel, message: z.string().min(1).max(1000) },
      annotations: { readOnlyHint: false, destructiveHint: false },
    },
    async ({ segment_id, channel, message }) => toResult(draftCampaign(segment_id, channel, message)),
  );

  server.registerTool(
    "send_campaign",
    {
      title: "Send campaign",
      description: "Send an approved draft. Requires ALLOW_WRITES=true and the human approval token.",
      inputSchema: { draft_id: z.string(), approval_token: z.string() },
      annotations: { readOnlyHint: false, destructiveHint: true, idempotentHint: false },
    },
    async ({ draft_id, approval_token }) => toResult(sendCampaign(draft_id, approval_token, allowWrites)),
  );

  server.registerResource(
    "data-model",
    "martech://data-model",
    { title: "CDP data model", mimeType: "text/markdown" },
    async (uri) => ({
      contents: [{ uri: uri.href, text: "# Data model\n- Customer(id, firstName, tier, lifetimeValueGbp, daysSinceLastOrder, consent{email,sms,push})\n- Segment(id, name, rule)" }],
    }),
  );

  return server;
}

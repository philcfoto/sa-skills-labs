import { test } from "node:test";
import assert from "node:assert/strict";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { buildServer } from "../src/server.ts";
import { segmentSize } from "../src/domain.ts";

async function connect(allowWrites = false) {
  const server = buildServer({ allowWrites });
  const client = new Client({ name: "test-client", version: "1.0.0" });
  const [a, b] = InMemoryTransport.createLinkedPair();
  await Promise.all([server.connect(a), client.connect(b)]);
  return client;
}

type TextResult = { isError?: boolean; content: Array<{ type: string; text: string }> };
const text = (r: unknown) => (r as TextResult).content[0]!.text;

test("lists tools with read-only annotations", async () => {
  const client = await connect();
  const { tools } = await client.listTools();
  const names = tools.map((t) => t.name).sort();
  assert.deepEqual(names, ["draft_campaign", "list_segments", "sample_profiles", "segment_size", "send_campaign"]);
  assert.equal(tools.find((t) => t.name === "send_campaign")?.annotations?.destructiveHint, true);
  assert.ok(tools.find((t) => t.name === "segment_size")?.inputSchema.properties?.["channel"]);
});

test("segment size is consent-aware", async () => {
  const r = segmentSize("lapsing_vip", "sms");
  assert.ok(r.ok);
  assert.deepEqual(r.data, { total: 2, reachable: 1 });
});

test("zod rejects bad input before the handler runs", async () => {
  const client = await connect();
  const r = (await client.callTool({ name: "segment_size", arguments: { segment_id: "vip", channel: "fax" } })) as TextResult;
  assert.equal(r.isError, true);
});

test("unknown segment returns a helpful error", async () => {
  const client = await connect();
  const r = (await client.callTool({ name: "segment_size", arguments: { segment_id: "nope", channel: "email" } })) as TextResult;
  assert.equal(r.isError, true);
  assert.match(text(r), /list_segments/);
});

test("profiles never leak more than first name and tier", async () => {
  const client = await connect();
  const r = await client.callTool({ name: "sample_profiles", arguments: { segment_id: "vip", limit: 5 } });
  for (const p of JSON.parse(text(r))) assert.deepEqual(Object.keys(p).sort(), ["firstName", "id", "tier"]);
});

test("send is blocked when read-only, and needs the human token when writable", async () => {
  const ro = await connect(false);
  const draft = JSON.parse(text(await ro.callTool({ name: "draft_campaign", arguments: { segment_id: "vip", channel: "email", message: "Hi" } })));
  const blocked = (await ro.callTool({ name: "send_campaign", arguments: { draft_id: draft.draftId, approval_token: draft.approvalToken } })) as TextResult;
  assert.match(text(blocked), /read-only/);

  const rw = await connect(true);
  const d2 = JSON.parse(text(await rw.callTool({ name: "draft_campaign", arguments: { segment_id: "vip", channel: "email", message: "Hi" } })));
  const wrong = (await rw.callTool({ name: "send_campaign", arguments: { draft_id: d2.draftId, approval_token: "guess" } })) as TextResult;
  assert.equal(wrong.isError, true);
  const sent = JSON.parse(text(await rw.callTool({ name: "send_campaign", arguments: { draft_id: d2.draftId, approval_token: d2.approvalToken } })));
  assert.equal(sent.status, "sent");
});

test("data-model resource is readable", async () => {
  const client = await connect();
  const r = await client.readResource({ uri: "martech://data-model" });
  const first = r.contents[0];
  assert.ok(first && "text" in first);
  assert.match(first.text, /Customer/);
});

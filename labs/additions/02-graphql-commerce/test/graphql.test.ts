import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { parse } from "graphql";
import { runGraphQL as rawRun, resetBuckets, type GqlRequest } from "../src/execute.ts";
import { calculateCost, LeakyBucket } from "../src/cost.ts";
import { schema } from "../src/schema.ts";

beforeEach(() => resetBuckets());

// graphql-js returns null-prototype objects; JSON round-trip gives plain objects for deepEqual.
const runGraphQL = async (req: GqlRequest): Promise<any> => JSON.parse(JSON.stringify(await rawRun(req)));

test("fetches exactly the fields asked for (no over-fetching)", async () => {
  const r = await runGraphQL({ query: `{ product(handle: "trail-jacket") { title variants(first: 1) { nodes { price { amount } } } } }` });
  assert.equal(r.errors, undefined);
  assert.deepEqual(r.data, { product: { title: "Trail Jacket", variants: { nodes: [{ price: { amount: 129 } }] } } });
});

test("nested data in one round trip (no under-fetching)", async () => {
  const r: any = await runGraphQL({ query: `{ collection(handle: "outerwear") { title products(first: 2) { nodes { handle variants { nodes { title availableForSale } } } pageInfo { hasNextPage endCursor } } } }` });
  assert.equal(r.data.collection.products.nodes.length, 2);
  assert.equal(r.data.collection.products.pageInfo.hasNextPage, true);
});

test("cursor pagination walks the whole list", async () => {
  const seen: string[] = [];
  let after: string | null = null;
  do {
    const r: any = await runGraphQL({ query: `query($after: String) { products(first: 2, after: $after) { nodes { handle } pageInfo { hasNextPage endCursor } } }`, variables: { after } });
    seen.push(...r.data.products.nodes.map((n: any) => n.handle));
    after = r.data.products.pageInfo.hasNextPage ? r.data.products.pageInfo.endCursor : null;
  } while (after);
  assert.equal(seen.length, 5);
});

test("mutations return userErrors instead of throwing", async () => {
  const r: any = await runGraphQL({
    query: `mutation($lines: [CartLineInput!]) { cartCreate(lines: $lines) { cart { totalQuantity cost { amount currencyCode } } userErrors { field message } } }`,
    variables: { lines: [{ merchandiseId: "gid://shop/ProductVariant/10", quantity: 2 }, { merchandiseId: "gid://shop/ProductVariant/32", quantity: 1 }] },
  });
  assert.equal(r.data.cartCreate.cart.totalQuantity, 2);
  assert.deepEqual(r.data.cartCreate.cart.cost, { amount: 258, currencyCode: "GBP" });
  assert.match(r.data.cartCreate.userErrors[0].message, /sold out/);
});

test("calculated cost: connections multiply by `first`", () => {
  const small = calculateCost(schema, parse(`{ products(first: 1) { nodes { title } } }`));
  const big = calculateCost(schema, parse(`{ products(first: 50) { nodes { title variants(first: 10) { nodes { title } } } } }`));
  assert.ok(big > small * 10, `expected ${big} >> ${small}`);
  assert.equal(calculateCost(schema, parse(`mutation { cartCreate { cart { id } userErrors { message } } }`)), 10);
});

test("rejects queries above the single-query maximum", async () => {
  const r: any = await runGraphQL({ query: `{ products(first: 250) { nodes { variants(first: 250) { nodes { id } } } } }` });
  assert.equal(r.errors[0].extensions.code, "MAX_COST_EXCEEDED");
});

test("leaky bucket throttles then restores", () => {
  let t = 0;
  const b = new LeakyBucket(100, 50, () => t);
  assert.equal(b.take(80).allowed, true);
  assert.equal(b.take(30).allowed, false);
  t += 1000; // one second restores 50 points
  assert.equal(b.take(30).allowed, true);
});

test("introspection disabled in production mode", async () => {
  const dev: any = await runGraphQL({ query: `{ __schema { queryType { name } } }` });
  assert.equal(dev.data.__schema.queryType.name, "Query");
  const prod: any = await runGraphQL({ query: `{ __schema { queryType { name } } }`, production: true });
  assert.ok(prod.errors?.length);
});

import { test, expect, type Request } from "@playwright/test";

/**
 * Synthetic checkout journey, the kind RapidSpike / Datadog Synthetics / Checkly run on a schedule:
 * real browser, real clicks, timings, and assertions on the analytics tags as well as the UI.
 */

test("customer can buy a jacket, and the purchase tag fires with the right payload", async ({ page }) => {
  const beacons: Array<Record<string, any>> = [];
  page.on("request", (req: Request) => {
    if (req.url().endsWith("/collect")) beacons.push(JSON.parse(req.postData() ?? "{}"));
  });

  const t0 = Date.now();
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Basket" })).toBeVisible();

  await page.getByTestId("add-jacket").click();
  await page.getByTestId("add-socks").click();
  await expect(page.getByTestId("count")).toHaveText("2");

  const checkoutResponse = page.waitForResponse((r) => r.url().includes("/api/checkout"));
  await page.getByTestId("pay").click();
  const res = await checkoutResponse;
  expect(res.status()).toBe(200);
  const body = await res.json();

  await expect(page.getByTestId("status")).toHaveText(/Order confirmed ORD-/);
  const journeyMs = Date.now() - t0;
  test.info().annotations.push({ type: "journey_ms", description: String(journeyMs) }, { type: "trace_id", description: body.trace_id });
  expect(journeyMs).toBeLessThan(5_000); // SLO-style budget for the whole journey

  // Tag QA: the data layer and the network beacon agree with the order the API created
  const dataLayer = await page.evaluate(() => (window as any).dataLayer);
  const purchase = dataLayer.find((e: any) => e.event === "purchase");
  expect(purchase.ecommerce).toMatchObject({ transaction_id: body.order_id, value: 143, currency: "GBP" });
  await expect.poll(() => beacons.filter((b) => b.event === "add_to_cart").length).toBe(2);
  await expect.poll(() => beacons.find((b) => b.event === "purchase")?.ecommerce?.transaction_id).toBe(body.order_id);
});

test("payment failure is shown to the user and no purchase tag fires", async ({ page }) => {
  await page.goto("/?fail=payment");
  await page.getByTestId("add-jacket").click();
  await page.getByTestId("pay").click();
  await expect(page.getByTestId("status")).toHaveText(/Payment failed/);
  const dataLayer = await page.evaluate(() => (window as any).dataLayer);
  expect(dataLayer.some((e: any) => e.event === "purchase")).toBe(false);
});

test("API can be checked without a browser too (fast pre-flight)", async ({ request }) => {
  const res = await request.post("/api/checkout", { data: { lines: [{ sku: "wool-socks", qty: 1 }] } });
  expect(res.ok()).toBeTruthy();
  expect((await res.json()).amount).toBe(14);
});

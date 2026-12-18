import { randomUUID } from "node:crypto";

interface Variant { id: string; title: string; price: number; availableForSale: boolean }
interface Product { id: string; handle: string; title: string; vendor: string; tags: string[]; variants: Variant[] }
interface Line { id: string; quantity: number; merchandiseId: string }
interface Cart { id: string; lines: Line[] }

const P = (n: number, handle: string, title: string, tags: string[], price: number): Product => ({
  id: `gid://shop/Product/${n}`,
  handle,
  title,
  vendor: "Northwind Outfitters",
  tags,
  variants: ["S", "M", "L"].map((size, i) => ({
    id: `gid://shop/ProductVariant/${n}${i}`,
    title: size,
    price,
    availableForSale: !(n === 3 && size === "L"),
  })),
});

export const PRODUCTS: Product[] = [
  P(1, "trail-jacket", "Trail Jacket", ["outerwear", "waterproof"], 129),
  P(2, "merino-base-layer", "Merino Base Layer", ["base-layer"], 59),
  P(3, "summit-fleece", "Summit Fleece", ["outerwear"], 79),
  P(4, "wool-socks", "Wool Socks", ["accessories"], 14),
  P(5, "rain-shell", "Rain Shell", ["outerwear", "waterproof"], 149),
];

const COLLECTIONS = [{ id: "gid://shop/Collection/1", handle: "outerwear", title: "Outerwear", tag: "outerwear" }];
const carts = new Map<string, Cart>();

const money = (amount: number) => ({ amount: Math.round(amount * 100) / 100, currencyCode: "GBP" });
const variantById = (id: string) => PRODUCTS.flatMap((p) => p.variants).find((v) => v.id === id);
const shapeVariant = (v: Variant) => ({ ...v, price: money(v.price) });
const shapeProduct = (p: Product) => ({
  ...p,
  variants: ({ first = 10 }: { first?: number }) => ({ nodes: p.variants.slice(0, first).map(shapeVariant) }),
});

/** Cursor pagination over an array: cursor = base64(index). */
function paginate<T>(items: T[], first = 10, after?: string) {
  const start = after ? Number(Buffer.from(after, "base64").toString()) + 1 : 0;
  const page = items.slice(start, start + first);
  const end = start + page.length - 1;
  return {
    nodes: page,
    pageInfo: { hasNextPage: end < items.length - 1, endCursor: page.length ? Buffer.from(String(end)).toString("base64") : null },
  };
}

function shapeCart(c: Cart) {
  const lines = c.lines.map((l) => ({ id: l.id, quantity: l.quantity, merchandise: shapeVariant(variantById(l.merchandiseId)!) }));
  return {
    id: c.id,
    lines,
    totalQuantity: c.lines.reduce((n, l) => n + l.quantity, 0),
    cost: money(c.lines.reduce((s, l) => s + l.quantity * variantById(l.merchandiseId)!.price, 0)),
  };
}

type LineInput = { merchandiseId: string; quantity: number };

function addLines(cart: Cart, lines: LineInput[]) {
  const userErrors: { field: string[]; message: string }[] = [];
  lines.forEach((l, i) => {
    const v = variantById(l.merchandiseId);
    if (!v) userErrors.push({ field: ["lines", String(i), "merchandiseId"], message: "Merchandise not found" });
    else if (!v.availableForSale) userErrors.push({ field: ["lines", String(i)], message: `${v.title} is sold out` });
    else if (l.quantity < 1) userErrors.push({ field: ["lines", String(i), "quantity"], message: "Quantity must be at least 1" });
    else cart.lines.push({ id: randomUUID(), quantity: l.quantity, merchandiseId: l.merchandiseId });
  });
  return userErrors;
}

/** Root value for graphql-js (field resolvers keyed by root field name). */
export const rootValue = {
  product: ({ handle }: { handle: string }) => {
    const p = PRODUCTS.find((x) => x.handle === handle);
    return p ? shapeProduct(p) : null;
  },
  products: ({ first, after, query }: { first?: number; after?: string; query?: string }) => {
    const filtered = query ? PRODUCTS.filter((p) => p.tags.includes(query.replace(/^tag:/, ""))) : PRODUCTS;
    const page = paginate(filtered, first, after);
    return { ...page, nodes: page.nodes.map(shapeProduct) };
  },
  collection: ({ handle }: { handle: string }) => {
    const c = COLLECTIONS.find((x) => x.handle === handle);
    if (!c) return null;
    return {
      ...c,
      products: ({ first, after }: { first?: number; after?: string }) => {
        const page = paginate(PRODUCTS.filter((p) => p.tags.includes(c.tag)), first, after);
        return { ...page, nodes: page.nodes.map(shapeProduct) };
      },
    };
  },
  cart: ({ id }: { id: string }) => {
    const c = carts.get(id);
    return c ? shapeCart(c) : null;
  },
  cartCreate: ({ lines = [] }: { lines?: LineInput[] }) => {
    const cart: Cart = { id: `gid://shop/Cart/${randomUUID()}`, lines: [] };
    const userErrors = addLines(cart, lines);
    carts.set(cart.id, cart);
    return { cart: shapeCart(cart), userErrors };
  },
  cartLinesAdd: ({ cartId, lines }: { cartId: string; lines: LineInput[] }) => {
    const cart = carts.get(cartId);
    if (!cart) return { cart: null, userErrors: [{ field: ["cartId"], message: "Cart not found" }] };
    const userErrors = addLines(cart, lines);
    return { cart: shapeCart(cart), userErrors };
  },
};

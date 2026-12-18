/**
 * Lab J1: GA4 e-commerce data layer helpers + a validator.
 * Pure functions: run in the browser (push to window.dataLayer) or in Node tests.
 *
 * Why an SA cares: the data layer is the contract between developers and every tag
 * (GTM, Tealium, Adobe Tags, Segment). Validating it catches the classic GA4 bugs:
 * missing currency, value ≠ sum of items, no transaction_id, stale ecommerce objects.
 */

export const GA4_ECOMMERCE_EVENTS = new Set([
  'view_item_list', 'select_item', 'view_item', 'add_to_cart', 'remove_from_cart',
  'view_cart', 'begin_checkout', 'add_shipping_info', 'add_payment_info', 'purchase', 'refund',
]);

const ITEM_KEYS = ['item_id', 'item_name', 'item_brand', 'item_category', 'price', 'quantity', 'index'];

export function toItem(product, quantity = 1, index) {
  const item = { item_id: product.id, item_name: product.name, price: round2(product.price), quantity };
  if (product.brand) item.item_brand = product.brand;
  if (product.category) item.item_category = product.category;
  if (index !== undefined) item.index = index;
  return item;
}

export function round2(n) {
  return Math.round((n + Number.EPSILON) * 100) / 100;
}

export function itemsValue(items) {
  return round2(items.reduce((sum, i) => sum + i.price * (i.quantity ?? 1), 0));
}

/** Build the pushes for one e-commerce event: [{ecommerce:null}, {event, ecommerce}] */
export function ecommerceEvent(event, { items, currency = 'GBP', ...extra }, eventId = randomId()) {
  if (!GA4_ECOMMERCE_EVENTS.has(event)) throw new Error(`Unknown GA4 e-commerce event: ${event}`);
  const ecommerce = { currency, value: itemsValue(items), items, ...extra };
  return [{ ecommerce: null }, { event, event_id: eventId, ecommerce }];
}

export function purchase({ transactionId, items, currency = 'GBP', tax = 0, shipping = 0, coupon }) {
  const extra = { transaction_id: transactionId, tax, shipping };
  if (coupon) extra.coupon = coupon;
  return ecommerceEvent('purchase', { items, currency, ...extra });
}

/** Returns a list of problems (empty array = valid). */
export function validate(push) {
  const errors = [];
  if (!push || typeof push !== 'object') return ['push must be an object'];
  if (!push.event) errors.push('missing event name');
  if (!GA4_ECOMMERCE_EVENTS.has(push.event)) return errors;
  const e = push.ecommerce;
  if (!e) return [...errors, 'missing ecommerce object'];
  if (!/^[A-Z]{3}$/.test(e.currency ?? '')) errors.push('currency must be an ISO 4217 code, e.g. GBP');
  if (!Array.isArray(e.items) || e.items.length === 0) errors.push('items must be a non-empty array');
  else {
    e.items.forEach((it, i) => {
      if (!it.item_id && !it.item_name) errors.push(`items[${i}] needs item_id or item_name`);
      if (typeof it.price !== 'number') errors.push(`items[${i}].price must be a number`);
      Object.keys(it).filter((k) => !ITEM_KEYS.includes(k) && !k.startsWith('item_'))
        .forEach((k) => errors.push(`items[${i}].${k} is not a GA4 item parameter`));
    });
    if (typeof e.value === 'number' && Math.abs(e.value - itemsValue(e.items)) > 0.01) {
      errors.push(`value ${e.value} does not equal sum of items ${itemsValue(e.items)}`);
    }
  }
  if (push.event === 'purchase' && !e.transaction_id) errors.push('purchase needs transaction_id (dedupe)');
  return errors;
}

export function randomId() {
  return globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

/** Browser helper: push with validation warnings in the console during QA. */
export function push(event, payload, { dataLayer = globalThis.window?.dataLayer, debug = true } = {}) {
  const pushes = event === 'purchase' ? purchase(payload) : ecommerceEvent(event, payload);
  const problems = validate(pushes[1]);
  if (debug && problems.length) console.warn('[dataLayer]', event, problems);
  pushes.forEach((p) => dataLayer?.push(p));
  return { pushes, problems };
}

/**
 * Lab J3: normalise + SHA-256 with the Web Crypto API (identical in browsers and Node 18+).
 * Used for Enhanced Conversions (gtag user_data) and Meta CAPI user_data.
 */

export async function sha256(value) {
  const buf = await globalThis.crypto.subtle.digest('SHA-256', new TextEncoder().encode(value));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

export const normaliseEmail = (email) => email.trim().toLowerCase();

export function normalisePhone(phone, defaultCountryCode = '44') {
  const digits = phone.replace(/\D/g, '');
  if (phone.trim().startsWith('+')) return digits;
  if (digits.startsWith('00')) return digits.slice(2);
  if (digits.startsWith('0')) return defaultCountryCode + digits.slice(1);
  return digits;
}

/** gtag('set', 'user_data', …) shape for Enhanced Conversions with pre-hashed values */
export async function enhancedConversionsUserData({ email, phone }) {
  const ud = {};
  if (email) ud.sha256_email_address = await sha256(normaliseEmail(email));
  if (phone) ud.sha256_phone_number = await sha256('+' + normalisePhone(phone));
  return ud;
}

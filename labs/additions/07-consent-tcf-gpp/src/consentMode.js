// Map CMP output to Google Consent Mode v2 signals.
// Lab mapping, in line with Google's TCF guidance for Google (vendor 755):
//   ad_storage         ← Purpose 1 (store/access information on a device)
//   ad_user_data       ← Purposes 1 + 7 (measure ad performance)
//   ad_personalization ← Purposes 3 + 4 (create / use personalised ads profiles)
//   analytics_storage  ← Purpose 1 + publisher's own analytics choice (not a TCF purpose for Google Analytics)
// Check the current Google + IAB documentation before relying on this in production.
import { GOOGLE_VENDOR_ID } from "./tcString.js";

const g = (b) => (b ? "granted" : "denied");

export function consentModeFromTcf(tc, { analyticsChoice = false } = {}) {
  const p = new Set(tc.purposeConsents);
  const google = tc.vendorConsents.includes(GOOGLE_VENDOR_ID);
  return {
    ad_storage: g(google && p.has(1)),
    ad_user_data: g(google && p.has(1) && p.has(7)),
    ad_personalization: g(google && p.has(3) && p.has(4)),
    analytics_storage: g(p.has(1) && analyticsChoice),
  };
}

/** Defaults that must be set BEFORE any Google tag loads (region-scoped). */
export function defaultConsentCommand(regions = ["GB", "EEA"]) {
  return ["consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "denied", wait_for_update: 500, region: regions }];
}

/** Global Privacy Control: a browser-level opt-out that US state laws treat as a sale/share opt-out. */
export function applyGpc(consent, navigatorLike) {
  if (!navigatorLike?.globalPrivacyControl) return consent;
  return { ...consent, ad_user_data: "denied", ad_personalization: "denied" };
}

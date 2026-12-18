import { test } from "node:test";
import assert from "node:assert/strict";
import { encodeTCString, decodeTCString, hasConsent, GOOGLE_VENDOR_ID } from "../src/tcString.js";
import { decodeGppHeader, encodeGppHeader, parseGppString, usPrivacyOptedOut } from "../src/gpp.js";
import { consentModeFromTcf, defaultConsentCommand, applyGpc } from "../src/consentMode.js";
import { installTcfApi } from "../src/cmpStub.js";

const created = new Date("2026-12-01T10:00:00.000Z");
const acceptAll = {
  created, cmpId: 300, vendorListVersion: 120,
  purposeConsents: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
  purposeLegitimateInterests: [2, 7, 8, 9, 10],
  vendorConsents: [1, 28, GOOGLE_VENDOR_ID],
  specialFeatureOptIns: [],
};
const analyticsOnly = { ...acceptAll, purposeConsents: [1, 8, 9], vendorConsents: [GOOGLE_VENDOR_ID] };

test("TC string round-trips through encode/decode", () => {
  const s = encodeTCString(acceptAll);
  assert.match(s, /^C[A-Za-z0-9_-]+$/); // version 2 strings start with "C"
  const tc = decodeTCString(s);
  assert.equal(tc.cmpId, 300);
  assert.equal(tc.policyVersion, 5);
  assert.equal(tc.consentLanguage, "EN");
  assert.equal(tc.created.toISOString(), created.toISOString());
  assert.deepEqual(tc.purposeConsents, acceptAll.purposeConsents);
  assert.deepEqual(tc.vendorConsents, [1, 28, 755]);
});

test("per-vendor, per-purpose consent checks", () => {
  const tc = decodeTCString(encodeTCString(analyticsOnly));
  assert.equal(hasConsent(tc, { vendorId: GOOGLE_VENDOR_ID, purposeId: 1 }), true);
  assert.equal(hasConsent(tc, { vendorId: GOOGLE_VENDOR_ID, purposeId: 4 }), false);
  assert.equal(hasConsent(tc, { vendorId: 28, purposeId: 1 }), false);
});

test("TCF → Google Consent Mode v2", () => {
  const all = consentModeFromTcf(decodeTCString(encodeTCString(acceptAll)), { analyticsChoice: true });
  assert.deepEqual(all, { ad_storage: "granted", ad_user_data: "granted", ad_personalization: "granted", analytics_storage: "granted" });
  const limited = consentModeFromTcf(decodeTCString(encodeTCString(analyticsOnly)), { analyticsChoice: true });
  assert.deepEqual(limited, { ad_storage: "granted", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "granted" });
  assert.equal(defaultConsentCommand()[2].ad_storage, "denied");
});

test("GPP header decodes the IAB reference examples", () => {
  assert.deepEqual(decodeGppHeader("DBABMA").sections, ["tcfeuv2"]);
  assert.deepEqual(decodeGppHeader("DBACNY").sections, ["tcfeuv2", "uspv1"]);
  assert.equal(encodeGppHeader([2, 6]), "DBACNY");
  assert.deepEqual(decodeGppHeader(encodeGppHeader([2, 7, 8])).sectionIds, [2, 7, 8]);
});

test("GPP string routes sections; US Privacy opt-out and GPC respected", () => {
  const tc = encodeTCString(acceptAll);
  const parsed = parseGppString(`DBACNY~${tc}~1YYN`);
  assert.equal(parsed.tcfeuv2, tc);
  assert.equal(usPrivacyOptedOut(parsed.uspv1), true);
  const cm = applyGpc({ ad_storage: "granted", ad_user_data: "granted", ad_personalization: "granted", analytics_storage: "granted" }, { globalPrivacyControl: true });
  assert.equal(cm.ad_personalization, "denied");
});

test("__tcfapi stub: queued calls, listeners and events", () => {
  const events = [];
  const win = { __tcfapiQueue: [["addEventListener", 2, (d) => events.push(d.eventStatus)]] };
  const cmp = installTcfApi(win);
  let ping;
  win.__tcfapi("ping", 2, (p) => (ping = p));
  assert.equal(ping.cmpLoaded, false);
  cmp.setConsent(encodeTCString(analyticsOnly));
  assert.deepEqual(events, ["cmpuishown", "useractioncomplete"]);
  win.__tcfapi("getTCData", 2, (d) => {
    assert.equal(d.purpose.consents[1], true);
    assert.equal(d.purpose.consents[4], false);
    assert.equal(d.vendor.consents[755], true);
  });
});

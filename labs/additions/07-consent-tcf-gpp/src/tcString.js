// IAB TCF v2.2 TC string — core segment encode/decode.
// Field order and widths follow the IAB "Consent string and vendor list formats v2" spec.
import { BitReader, BitWriter, base64urlToBits, bitsToBase64url } from "./bits.js";

const toDeciseconds = (d) => Math.round(d.getTime() / 100);
const fromDeciseconds = (n) => new Date(n * 100);

function readVendorSection(r) {
  const maxVendorId = r.int(16);
  const isRange = r.bool();
  if (!isRange) return r.bitfield(maxVendorId);
  const ids = [];
  const numEntries = r.int(12);
  for (let i = 0; i < numEntries; i++) {
    const isGroup = r.bool();
    const start = r.int(16);
    const end = isGroup ? r.int(16) : start;
    for (let v = start; v <= end; v++) ids.push(v);
  }
  return ids;
}

function writeVendorSection(w, ids) {
  const max = ids.length ? Math.max(...ids) : 0;
  w.int(max, 16).bool(false).bitfield(ids, max); // bitfield encoding
}

/**
 * @param {object} tc
 * @returns {string} TC string (core segment only)
 */
export function encodeTCString(tc) {
  const w = new BitWriter();
  w.int(2, 6) // version
    .int(toDeciseconds(tc.created), 36)
    .int(toDeciseconds(tc.lastUpdated ?? tc.created), 36)
    .int(tc.cmpId, 12)
    .int(tc.cmpVersion ?? 1, 12)
    .int(tc.consentScreen ?? 1, 6)
    .letters(tc.consentLanguage ?? "EN")
    .int(tc.vendorListVersion, 12)
    .int(tc.policyVersion ?? 5, 6) // TCF 2.2 = policy version 5
    .bool(tc.isServiceSpecific ?? true)
    .bool(false) // useNonStandardTexts
    .bitfield(tc.specialFeatureOptIns ?? [], 12)
    .bitfield(tc.purposeConsents ?? [], 24)
    .bitfield(tc.purposeLegitimateInterests ?? [], 24)
    .bool(false) // purposeOneTreatment
    .letters(tc.publisherCC ?? "GB");
  writeVendorSection(w, tc.vendorConsents ?? []);
  writeVendorSection(w, tc.vendorLegitimateInterests ?? []);
  w.int(0, 12); // no publisher restrictions
  return bitsToBase64url(w.bits);
}

export function decodeTCString(tcString) {
  const core = tcString.split(".")[0];
  const r = new BitReader(base64urlToBits(core));
  const version = r.int(6);
  if (version !== 2) throw new Error(`Unsupported TCF version ${version}`);
  const tc = {
    version,
    created: fromDeciseconds(r.int(36)),
    lastUpdated: fromDeciseconds(r.int(36)),
    cmpId: r.int(12),
    cmpVersion: r.int(12),
    consentScreen: r.int(6),
    consentLanguage: r.letters(2),
    vendorListVersion: r.int(12),
    policyVersion: r.int(6),
    isServiceSpecific: r.bool(),
    useNonStandardTexts: r.bool(),
    specialFeatureOptIns: r.bitfield(12),
    purposeConsents: r.bitfield(24),
    purposeLegitimateInterests: r.bitfield(24),
    purposeOneTreatment: r.bool(),
    publisherCC: r.letters(2),
  };
  tc.vendorConsents = readVendorSection(r);
  tc.vendorLegitimateInterests = readVendorSection(r);
  return tc;
}

/** Can this vendor process data for this purpose on the basis of consent? */
export function hasConsent(tc, { vendorId, purposeId }) {
  return tc.purposeConsents.includes(purposeId) && tc.vendorConsents.includes(vendorId);
}

export const GOOGLE_VENDOR_ID = 755;

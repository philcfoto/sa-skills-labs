// IAB Global Privacy Platform (GPP) — header decode/encode and section routing.
// A GPP string is "<header>~<section>~<section>…". The header lists which sections follow,
// using Fibonacci-coded ID offsets so it stays short.
import { BitReader, BitWriter, base64urlToBits, bitsToBase64url } from "./bits.js";

export const SECTION_IDS = {
  2: "tcfeuv2",
  5: "tcfcav1",
  6: "uspv1", // deprecated US Privacy string, still common
  7: "usnat",
  8: "usca",
  9: "usva",
  10: "usco",
  11: "usut",
  12: "usct",
};

export function decodeGppHeader(header) {
  const r = new BitReader(base64urlToBits(header));
  const type = r.int(6);
  if (type !== 3) throw new Error(`Not a GPP header (type ${type})`);
  const version = r.int(6);
  const count = r.int(12);
  const sectionIds = [];
  let last = 0;
  for (let i = 0; i < count; i++) {
    const isRange = r.bool();
    if (isRange) {
      const start = last + r.fibonacci();
      const end = start + r.fibonacci();
      for (let s = start; s <= end; s++) sectionIds.push(s);
      last = end;
    } else {
      last = last + r.fibonacci();
      sectionIds.push(last);
    }
  }
  return { type, version, sectionIds, sections: sectionIds.map((id) => SECTION_IDS[id] ?? `unknown_${id}`) };
}

export function encodeGppHeader(sectionIds) {
  const ids = [...new Set(sectionIds)].sort((a, b) => a - b);
  const w = new BitWriter().int(3, 6).int(1, 6).int(ids.length, 12);
  let last = 0;
  for (const id of ids) {
    w.bool(false).fibonacci(id - last);
    last = id;
  }
  return bitsToBase64url(w.bits);
}

export function parseGppString(gpp) {
  const [header, ...sections] = gpp.split("~");
  const h = decodeGppHeader(header);
  if (h.sectionIds.length !== sections.length) throw new Error("Header section count does not match the string");
  return Object.fromEntries(h.sections.map((name, i) => [name, sections[i]]));
}

/** US Privacy (uspv1) e.g. "1YNN": version, notice given, opted out of sale, LSPA covered. */
export function usPrivacyOptedOut(usp) {
  if (!/^1[YN-][YN-][YN-]$/.test(usp)) throw new Error(`Invalid US Privacy string '${usp}'`);
  return usp[2] === "Y";
}

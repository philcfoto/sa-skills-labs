// Bit-level helpers shared by the TCF and GPP codecs.
// Both use web-safe base64 (A–Z a–z 0–9 - _) with 6 bits per character and no padding.
const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

export function base64urlToBits(str) {
  let bits = "";
  for (const ch of str) {
    const i = ALPHABET.indexOf(ch);
    if (i < 0) throw new Error(`Invalid base64url character '${ch}'`);
    bits += i.toString(2).padStart(6, "0");
  }
  return bits;
}

export function bitsToBase64url(bits) {
  const padded = bits.padEnd(Math.ceil(bits.length / 6) * 6, "0");
  let out = "";
  for (let i = 0; i < padded.length; i += 6) out += ALPHABET[parseInt(padded.slice(i, i + 6), 2)];
  return out;
}

export class BitReader {
  constructor(bits) { this.bits = bits; this.pos = 0; }
  int(n) {
    if (this.pos + n > this.bits.length) throw new Error("Unexpected end of string");
    const v = parseInt(this.bits.slice(this.pos, this.pos + n), 2);
    this.pos += n;
    return v;
  }
  bool() { return this.int(1) === 1; }
  bitfield(n) {
    const set = [];
    for (let i = 1; i <= n; i++) if (this.bool()) set.push(i);
    return set;
  }
  letters(count) {
    let s = "";
    for (let i = 0; i < count; i++) s += String.fromCharCode(65 + this.int(6));
    return s;
  }
  /** Fibonacci (Zeckendorf) integer terminated by "11" — used by GPP. */
  fibonacci() {
    const fib = [1, 2];
    let value = 0;
    let prev = 0;
    for (let i = 0; ; i++) {
      while (fib.length <= i) fib.push(fib[fib.length - 1] + fib[fib.length - 2]);
      const b = this.int(1);
      if (b === 1 && prev === 1) return value;
      if (b === 1) value += fib[i];
      prev = b;
    }
  }
}

export class BitWriter {
  constructor() { this.bits = ""; }
  int(v, n) {
    if (v < 0 || v >= 2 ** n) throw new RangeError(`${v} does not fit in ${n} bits`);
    this.bits += v.toString(2).padStart(n, "0");
    return this;
  }
  bool(b) { return this.int(b ? 1 : 0, 1); }
  bitfield(ids, n) {
    const s = new Set(ids);
    for (let i = 1; i <= n; i++) this.bool(s.has(i));
    return this;
  }
  letters(str) {
    for (const ch of str.toUpperCase()) this.int(ch.charCodeAt(0) - 65, 6);
    return this;
  }
  fibonacci(v) {
    if (v < 1) throw new RangeError("Fibonacci coding needs v >= 1");
    const fib = [1, 2];
    while (fib[fib.length - 1] <= v) fib.push(fib[fib.length - 1] + fib[fib.length - 2]);
    const out = new Array(fib.length).fill(0);
    let rest = v;
    for (let i = fib.length - 1; i >= 0; i--) if (fib[i] <= rest) { out[i] = 1; rest -= fib[i]; }
    while (out.length && out[out.length - 1] === 0) out.pop();
    this.bits += out.join("") + "1";
    return this;
  }
}

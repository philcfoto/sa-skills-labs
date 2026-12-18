"""
Lab A2: Unified ID 2.0 (The Trade Desk / IAB Tech Lab) and EUID, from the publisher's server.

What a Solutions Architect has to get right:
  1. Normalise *before* hashing (UID2's own rules, which differ from Meta's), then SHA-256, then Base64.
  2. Call POST /v2/token/generate server-side only: the API key and client secret never reach a browser.
  3. Every v2 request (except /token/refresh) is an AES-256-GCM envelope with a timestamp + nonce,
     and every response is encrypted too. Replay protection comes from that timestamp/nonce.
  4. Tokens are refreshed on a schedule (refresh_from / refresh_expires) and opt-outs are honoured.

No network calls here. `FakeOperator` plays the role of the UID2 Operator so the envelope code is
tested end to end with the real byte layout from the UID2 docs.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import struct
import time
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ENVELOPE_VERSION = 1
MAX_REQUEST_AGE_MS = 60_000  # the Operator rejects requests older than 60 seconds


# ------------------------------------------------------------------ normalise + hash
def normalize_email(email: str) -> str:
    """UID2 email normalisation: trim, lower-case, and for gmail.com only drop dots and any +suffix.

    >>> normalize_email(" JaneSaoirse+Work@gmail.com ")
    'janesaoirse@gmail.com'
    >>> normalize_email("My.Email@example.com")       # dots are kept for other domains
    'my.email@example.com'
    """
    e = email.strip().lower()
    if "@" not in e or e.count("@") != 1:
        raise ValueError(f"not an email address: {email!r}")
    local, domain = e.split("@")
    if not local or not domain:
        raise ValueError(f"not an email address: {email!r}")
    if domain == "gmail.com":
        local = local.split("+", 1)[0].replace(".", "")
    return f"{local}@{domain}"


E164 = re.compile(r"^\+[1-9]\d{9,14}$")


def normalize_phone(phone: str) -> str:
    """UID2 accepts phone numbers already in E.164 (+ then 10-15 digits). It does not guess countries:
    turning '07700 900123' into '+447700900123' is the data owner's job, so we reject it here."""
    p = phone.strip()
    if not E164.match(p):
        raise ValueError(f"phone must already be E.164, e.g. +447700900123 (got {phone!r})")
    return p


def hash_b64(normalized: str) -> str:
    """SHA-256 of the normalised value, Base64-encoded (UID2 wants Base64, not the hex Meta/TikTok use)."""
    return base64.b64encode(hashlib.sha256(normalized.encode("utf-8")).digest()).decode("ascii")


def email_hash(email: str) -> str:
    return hash_b64(normalize_email(email))


def phone_hash(phone: str) -> str:
    return hash_b64(normalize_phone(phone))


# ------------------------------------------------------------------ v2 envelope
def encrypt_request(payload: dict, secret_b64: str, *, now_ms: int | None = None,
                    nonce: bytes | None = None, iv: bytes | None = None) -> tuple[str, bytes]:
    """Build the Base64 request body for POST /v2/token/generate (and other encrypted endpoints).

    Layout (UID2 docs, 'Encryption and Decryption'):
      envelope  = 0x01 | 12-byte IV | AES-GCM( plaintext ) | 16-byte tag
      plaintext = 8-byte big-endian ms timestamp | 8-byte nonce | UTF-8 JSON
    Returns (body, nonce); keep the nonce to check it comes back in the response.
    """
    key = base64.b64decode(secret_b64)
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    nonce = os.urandom(8) if nonce is None else nonce
    iv = os.urandom(12) if iv is None else iv
    plaintext = struct.pack(">q", now_ms) + nonce + json.dumps(payload, separators=(",", ":")).encode()
    ct_and_tag = AESGCM(key).encrypt(iv, plaintext, None)  # cryptography appends the 16-byte tag
    envelope = bytes([ENVELOPE_VERSION]) + iv + ct_and_tag
    return base64.b64encode(envelope).decode("ascii"), nonce


def decrypt_response(body_b64: str, secret_b64: str, expected_nonce: bytes | None = None,
                     *, refresh: bool = False) -> dict:
    """Decrypt an Operator response: 12-byte IV | ciphertext | 16-byte tag.
    Plaintext is ms timestamp | nonce | JSON, except /token/refresh responses, which are JSON from byte 0."""
    raw = base64.b64decode(body_b64)
    iv, ct_and_tag = raw[:12], raw[12:]
    plaintext = AESGCM(base64.b64decode(secret_b64)).decrypt(iv, ct_and_tag, None)
    if refresh:
        return json.loads(plaintext)
    nonce = plaintext[8:16]
    if expected_nonce is not None and nonce != expected_nonce:
        raise ValueError("response nonce does not match request nonce (possible replay or mix-up)")
    return json.loads(plaintext[16:])


# ------------------------------------------------------------------ token lifecycle
@dataclass
class Identity:
    advertising_token: str
    refresh_token: str
    identity_expires: int     # ms
    refresh_from: int         # ms: start refreshing after this
    refresh_expires: int      # ms: after this the user has to be re-identified
    refresh_response_key: str

    @classmethod
    def from_body(cls, body: dict) -> "Identity":
        return cls(**{k: body[k] for k in cls.__dataclass_fields__})


def next_action(identity: Identity | None, now_ms: int) -> str:
    """What a publisher's server should do with a stored identity right now."""
    if identity is None:
        return "generate"            # no identity: call /token/generate after the user logs in / consents
    if now_ms >= identity.refresh_expires:
        return "regenerate"          # refresh token dead: need DII (email/phone) again
    if now_ms >= identity.refresh_from:
        return "refresh"             # call /token/refresh (no API key needed, response still encrypted)
    if now_ms >= identity.identity_expires:
        return "refresh"
    return "use"                     # put advertising_token in the bid request (Prebid userId module, ortb2 eids)


# ------------------------------------------------------------------ fake operator (for the lab only)
class FakeOperator:
    """Stands in for https://operator-integ.uidapi.com so the envelope round trip is testable offline.
    Implements the documented test addresses: optout@example.com always returns an opt-out."""

    def __init__(self, secret_b64: str, clock=lambda: int(time.time() * 1000)):
        self.secret_b64 = secret_b64
        self.clock = clock
        self.seen_nonces: set[bytes] = set()

    def token_generate(self, body_b64: str) -> str:
        key = base64.b64decode(self.secret_b64)
        raw = base64.b64decode(body_b64)
        if raw[0] != ENVELOPE_VERSION:
            raise ValueError("unsupported envelope version")
        plaintext = AESGCM(key).decrypt(raw[1:13], raw[13:], None)
        ts = struct.unpack(">q", plaintext[:8])[0]
        nonce = plaintext[8:16]
        if self.clock() - ts > MAX_REQUEST_AGE_MS:
            raise PermissionError("request older than 60s")
        if nonce in self.seen_nonces:
            raise PermissionError("replayed nonce")
        self.seen_nonces.add(nonce)
        req = json.loads(plaintext[16:])
        if req.get("optout_check") != 1:
            raise ValueError("optout_check: 1 is required")
        if req.get("email") == "optout@example.com" or req.get("email_hash") == email_hash("optout@example.com"):
            resp = {"status": "optout"}
        else:
            dii = req.get("email_hash") or req.get("phone_hash") or req.get("email") or req.get("phone")
            now = self.clock()
            resp = {"status": "success", "body": {
                "advertising_token": "AT_" + hashlib.sha256((dii or "").encode()).hexdigest()[:24],
                "refresh_token": "RT_" + os.urandom(8).hex(),
                "identity_expires": now + 3 * 86_400_000,
                "refresh_from": now + 3_600_000,
                "refresh_expires": now + 30 * 86_400_000,
                "refresh_response_key": base64.b64encode(os.urandom(32)).decode(),
            }}
        out = struct.pack(">q", self.clock()) + nonce + json.dumps(resp).encode()
        iv = os.urandom(12)
        return base64.b64encode(iv + AESGCM(key).encrypt(iv, out, None)).decode()


if __name__ == "__main__":
    for raw in ["JANESaoirse@gmail.com", "JaneSaoirse+Work@gmail.com", "My.Email@example.com"]:
        print(f"{raw:30} -> {normalize_email(raw):24} -> {email_hash(raw)}")
    secret = base64.b64encode(os.urandom(32)).decode()
    op = FakeOperator(secret)
    for email in ["jane.saoirse@gmail.com", "optout@example.com"]:
        body, nonce = encrypt_request({"email_hash": email_hash(email), "optout_check": 1}, secret)
        print(email, "->", decrypt_response(op.token_generate(body), secret, nonce)["status"])
    try:
        op.token_generate(body)
    except PermissionError as e:
        print("replaying the same request body:", e)

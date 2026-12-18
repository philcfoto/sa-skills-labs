"""
Lab P2: normalise and hash customer data for Meta CAPI / Google Enhanced Conversions.

Both platforms want SHA-256 of a *normalised* value. Hashing an un-normalised value
("  Jane@Example.COM ") gives a different hash, so the match silently fails.
"""

from __future__ import annotations

import hashlib
import re


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalise_email(email: str, google_gmail_rules: bool = False) -> str:
    e = email.strip().lower()
    if google_gmail_rules and e.endswith(("@gmail.com", "@googlemail.com")):
        local, domain = e.split("@", 1)
        e = local.split("+", 1)[0].replace(".", "") + "@" + domain  # Google's Gmail guidance
    return e


def normalise_phone(phone: str, default_country_code: str = "44") -> str:
    """Digits only, with country code, no leading zeros or '+'. Meta: 447700900123.
    (Google wants E.164 *with* '+': use to_e164 for that.)"""
    digits = re.sub(r"\D", "", phone)
    if phone.strip().startswith("+"):
        return digits
    if digits.startswith("00"):
        return digits[2:]
    if digits.startswith("0"):
        return default_country_code + digits[1:]
    return digits


def to_e164(phone: str, default_country_code: str = "44") -> str:
    return "+" + normalise_phone(phone, default_country_code)


def normalise_name(name: str) -> str:
    return re.sub(r"[^\w]", "", name.strip().lower())


def meta_user_data(email: str | None = None, phone: str | None = None, first_name: str | None = None,
                   last_name: str | None = None, external_id: str | None = None,
                   fbp: str | None = None, fbc: str | None = None,
                   client_ip: str | None = None, user_agent: str | None = None) -> dict:
    ud: dict = {}
    if email:
        ud["em"] = [sha256(normalise_email(email))]
    if phone:
        ud["ph"] = [sha256(normalise_phone(phone))]
    if first_name:
        ud["fn"] = [sha256(normalise_name(first_name))]
    if last_name:
        ud["ln"] = [sha256(normalise_name(last_name))]
    if external_id:
        ud["external_id"] = [sha256(external_id.strip().lower())]
    # Not hashed:
    for k, v in (("fbp", fbp), ("fbc", fbc), ("client_ip_address", client_ip), ("client_user_agent", user_agent)):
        if v:
            ud[k] = v
    return ud


def google_user_identifiers(email: str | None = None, phone: str | None = None) -> list[dict]:
    ids = []
    if email:
        ids.append({"hashedEmail": sha256(normalise_email(email, google_gmail_rules=True))})
    if phone:
        ids.append({"hashedPhoneNumber": sha256(to_e164(phone))})
    return ids

"""PKCE (RFC 7636): the client proves it is the same party that started the login."""
import base64
import hashlib
import secrets


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def new_verifier() -> str:
    return b64url(secrets.token_bytes(32))  # 43 chars, within the 43–128 allowed


def challenge(verifier: str) -> str:
    return b64url(hashlib.sha256(verifier.encode()).digest())

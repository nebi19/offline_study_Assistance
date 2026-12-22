"""Passwords, session tokens, ids and time: standard library only, works offline."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
import uuid
from datetime import date

# scrypt cost: about 50 ms and 16 MB per check on a lab PC. Stored with each
# hash, so the cost can be raised later without breaking existing passwords.
_N, _R, _P = 2**14, 8, 1


class ScryptPasswordHasher:
    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=64 * 1024 * 1024)
        return f"scrypt${_N}${_R}${_P}${_b64(salt)}${_b64(digest)}"

    def verify(self, password: str, hashed: str) -> bool:
        try:
            scheme, n, r, p, salt, digest = hashed.split("$")
            if scheme != "scrypt":
                return False
            expected = base64.b64decode(digest)
            actual = hashlib.scrypt(
                password.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p), maxmem=64 * 1024 * 1024
            )
        except (ValueError, TypeError):
            # Malformed or empty hash (e.g. unknown user): do the same work, then refuse.
            hashlib.scrypt(password.encode(), salt=b"\0" * 16, n=_N, r=_R, p=_P, maxmem=64 * 1024 * 1024)
            return False
        return hmac.compare_digest(actual, expected)


class SecureTokens:
    def new_token(self) -> str:
        return secrets.token_urlsafe(32)

    def digest(self, token: str) -> str:
        # Only the hash is stored, so a copied database file cannot be used to sign in.
        return hashlib.sha256(token.encode()).hexdigest()

    def new_password(self, length: int) -> str:
        # Lower-case letters and digits without look-alikes (0/o, 1/l/i), with at least one digit.
        alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
        while True:
            word = "".join(secrets.choice(alphabet) for _ in range(length))
            if any(c.isdigit() for c in word) and any(c.isalpha() for c in word):
                return word

    def new_pin(self, digits: int) -> str:
        # Avoid PINs that are easy to guess on a shared lab screen.
        weak = {"0000", "1111", "1234", "4321", "1212", "2222", "9999", "0123"}
        while True:
            pin = "".join(str(secrets.randbelow(10)) for _ in range(digits))
            if pin not in weak:
                return pin


class UuidGenerator:
    def new_id(self) -> str:
        return str(uuid.uuid4())


class SystemClock:
    def now(self) -> float:
        return time.time()

    def today(self) -> date:
        return date.today()


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()

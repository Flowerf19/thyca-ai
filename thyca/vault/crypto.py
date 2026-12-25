"""Envelope encryption primitives for the encrypted SQLite vault.

Two-layer design:
- Random 32-byte DEK encrypts individual secrets via AES-256-GCM with AAD
  binding ``(v1, scope, owner_bot_id, key_id)`` so rows cannot be swapped across
  bots or scopes.
- Master passphrase derives a 32-byte KEK via stdlib ``hashlib.scrypt`` to wrap
  the DEK; rotating the passphrase atomically re-wraps only the 32-byte DEK.
"""
from __future__ import annotations

import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .errors import VaultAuthError, VaultCorruptError

DEFAULT_PASSPHRASE = "thyca"
KDF_ALGORITHM = "scrypt"
SCRYPT_N = 32768
SCRYPT_R = 8
SCRYPT_P = 1
DKLEN = 32
SALT_BYTES = 16
NONCE_BYTES = 12
DEK_BYTES = 32
DEK_AAD = b"thyca:vault:dek:v1"


def default_kdf_params() -> dict[str, int]:
    """Return canonical scrypt parameters for new vaults and passphrase wraps."""
    return {"n": SCRYPT_N, "r": SCRYPT_R, "p": SCRYPT_P, "dklen": DKLEN}


def validate_kdf_params(raw: object) -> dict[str, int]:
    """Validate stored KDF parameters before invoking scrypt."""
    if not isinstance(raw, dict):
        raise VaultCorruptError("invalid kdf_params")
    n = raw.get("n")
    r = raw.get("r")
    p = raw.get("p")
    dklen = raw.get("dklen")
    if (
        isinstance(n, bool)
        or not isinstance(n, int)
        or n < 1024
        or (n & (n - 1)) != 0
        or n > 1 << 20
    ):
        raise VaultCorruptError("invalid scrypt n parameter")
    if isinstance(r, bool) or not isinstance(r, int) or not 1 <= r <= 64:
        raise VaultCorruptError("invalid scrypt r parameter")
    if isinstance(p, bool) or not isinstance(p, int) or not 1 <= p <= 16:
        raise VaultCorruptError("invalid scrypt p parameter")
    if isinstance(dklen, bool) or not isinstance(dklen, int) or dklen != DKLEN:
        raise VaultCorruptError("invalid scrypt dklen parameter")
    return {"n": n, "r": r, "p": p, "dklen": dklen}


def derive_kek(passphrase: str, salt: bytes, params: dict[str, int] | None = None) -> bytes:
    """Derive a 32-byte KEK from a passphrase and salt using scrypt."""
    if not isinstance(passphrase, str) or not passphrase:
        raise VaultAuthError("passphrase must be a non-empty string")
    if not isinstance(salt, (bytes, bytearray)) or len(salt) != SALT_BYTES:
        raise VaultCorruptError("invalid vault salt")
    cfg = validate_kdf_params(params or default_kdf_params())
    required_mem = 128 * cfg["n"] * cfg["r"] * 2
    maxmem = max(64 * 1024 * 1024, required_mem)
    return hashlib.scrypt(
        passphrase.encode("utf-8"),
        salt=bytes(salt),
        n=cfg["n"],
        r=cfg["r"],
        p=cfg["p"],
        maxmem=maxmem,
        dklen=cfg["dklen"],
    )


def generate_dek() -> bytes:
    return os.urandom(DEK_BYTES)


def generate_salt() -> bytes:
    return os.urandom(SALT_BYTES)


def wrap_dek(dek: bytes, kek: bytes) -> tuple[bytes, bytes]:
    """Encrypt the 32-byte DEK under KEK; returns ``(nonce, wrapped_dek)``."""
    if len(dek) != DEK_BYTES or len(kek) != DKLEN:
        raise VaultCorruptError("invalid key length for DEK wrap")
    nonce = os.urandom(NONCE_BYTES)
    wrapped = AESGCM(kek).encrypt(nonce, dek, DEK_AAD)
    return nonce, wrapped


def unwrap_dek(nonce: bytes, wrapped_dek: bytes, kek: bytes) -> bytes:
    """Decrypt the DEK using KEK; raises VaultAuthError on bad passphrase."""
    if len(nonce) != NONCE_BYTES or not wrapped_dek or len(kek) != DKLEN:
        raise VaultCorruptError("malformed wrapped DEK")
    try:
        dek = AESGCM(kek).decrypt(nonce, wrapped_dek, DEK_AAD)
    except InvalidTag as exc:
        raise VaultAuthError("invalid vault passphrase") from exc
    if len(dek) != DEK_BYTES:
        raise VaultCorruptError("unwrapped DEK has invalid length")
    return dek


def secret_aad(
    scope: str, owner_bot_id: str, key_id: str, bound_to: str = ""
) -> bytes:
    """Canonical AAD tying ciphertext to its exact scope, owner, and key id."""
    base = f"v1|{scope}|{owner_bot_id}|{key_id}"
    if bound_to:
        base += "|" + bound_to
    return base.encode()


def encrypt_secret(
    dek: bytes,
    plaintext: str,
    *,
    scope: str,
    owner_bot_id: str,
    key_id: str,
    bound_to: str = "",
) -> tuple[bytes, bytes]:
    """Encrypt one UTF-8 secret with AES-256-GCM bound to its identity AAD."""
    if len(dek) != DEK_BYTES:
        raise VaultCorruptError("invalid DEK length")
    nonce = os.urandom(NONCE_BYTES)
    aad = secret_aad(scope, owner_bot_id, key_id, bound_to)
    ciphertext = AESGCM(dek).encrypt(nonce, plaintext.encode("utf-8"), aad)
    return nonce, ciphertext


def decrypt_secret(
    dek: bytes,
    nonce: bytes,
    ciphertext: bytes,
    *,
    scope: str,
    owner_bot_id: str,
    key_id: str,
    bound_to: str = "",
) -> str:
    """Decrypt one secret; raises VaultCorruptError on tamper or AAD mismatch."""
    if len(dek) != DEK_BYTES or len(nonce) != NONCE_BYTES or not ciphertext:
        raise VaultCorruptError("malformed secret ciphertext")
    aad = secret_aad(scope, owner_bot_id, key_id, bound_to)
    try:
        raw = AESGCM(dek).decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise VaultCorruptError("secret integrity check failed") from exc
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise VaultCorruptError("decrypted secret is not valid UTF-8") from exc


def wipe_bytes(buf: bytearray | None) -> None:
    """Overwrite a mutable byte buffer with zeros in place."""
    if buf is None:
        return
    for idx in range(len(buf)):
        buf[idx] = 0

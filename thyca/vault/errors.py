"""Vault exception hierarchy (safe messages, never carrying secret material)."""
from __future__ import annotations


class VaultError(RuntimeError):
    """Base error for vault storage, crypto, and authorization failures."""

    code: str = "vault_error"


class VaultLockedError(VaultError):
    """Operation requires an unlocked vault."""

    code: str = "vault_locked"


class VaultAuthError(VaultError):
    """Passphrase verification failed."""

    code: str = "vault_auth_failed"


class VaultCorruptError(VaultError):
    """Vault file or ciphertext integrity check failed."""

    code: str = "vault_corrupt"


class KeyNotFoundError(VaultError):
    """Requested key handle does not exist."""

    code: str = "key_missing"


class KeyExpiredError(VaultError):
    """Requested key or share grant has expired and was evicted."""

    code: str = "key_expired"


class KeyAccessDeniedError(VaultError):
    """Caller is neither owner nor an authorized grantee for this key."""

    code: str = "key_denied"


class KeyTargetDeniedError(KeyAccessDeniedError):
    """Key is not authorized for the requested tool or MCP server target."""

    code: str = "key_target_denied"

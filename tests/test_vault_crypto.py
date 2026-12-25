from __future__ import annotations

import pytest

from thyca.vault.crypto import (
    DEFAULT_PASSPHRASE,
    decrypt_secret,
    derive_kek,
    encrypt_secret,
    generate_dek,
    generate_salt,
    secret_aad,
    unwrap_dek,
    wipe_bytes,
    wrap_dek,
)
from thyca.vault.errors import VaultAuthError, VaultCorruptError

_FAST_KDF = {"n": 1024, "r": 8, "p": 1, "dklen": 32}


def test_wrap_unwrap_dek_roundtrip_and_wrong_passphrase() -> None:
    dek = generate_dek()
    salt = generate_salt()
    kek = derive_kek(DEFAULT_PASSPHRASE, salt, _FAST_KDF)
    nonce, wrapped = wrap_dek(dek, kek)
    assert unwrap_dek(nonce, wrapped, kek) == dek

    wrong_kek = derive_kek("wrong-pass", salt, _FAST_KDF)
    with pytest.raises(VaultAuthError):
        unwrap_dek(nonce, wrapped, wrong_kek)


def test_secret_encrypt_decrypt_binds_aad_to_owner_scope_and_key() -> None:
    dek = generate_dek()
    nonce, ct = encrypt_secret(
        dek,
        "super-secret-token-12345",
        scope="bot",
        owner_bot_id="march7th",
        key_id="discord_token",
    )
    assert b"super-secret-token-12345" not in ct
    assert (
        decrypt_secret(
            dek,
            nonce,
            ct,
            scope="bot",
            owner_bot_id="march7th",
            key_id="discord_token",
        )
        == "super-secret-token-12345"
    )

    with pytest.raises(VaultCorruptError):
        decrypt_secret(
            dek,
            nonce,
            ct,
            scope="bot",
            owner_bot_id="thyca",
            key_id="discord_token",
        )

    with pytest.raises(VaultCorruptError):
        decrypt_secret(
            dek,
            nonce,
            ct,
            scope="provider",
            owner_bot_id="march7th",
            key_id="discord_token",
        )

    with pytest.raises(VaultCorruptError):
        decrypt_secret(
            dek,
            nonce,
            ct,
            scope="bot",
            owner_bot_id="march7th",
            key_id="other_key",
        )


def test_wipe_bytes_zeroes_buffer_in_place() -> None:
    buf = bytearray(b"sensitive-dek-bytes-32-chars-ok!")
    wipe_bytes(buf)
    assert all(b == 0 for b in buf)
    wipe_bytes(None)


def test_secret_bound_to_extends_aad_only_when_non_empty() -> None:
    base = secret_aad("provider", "system", "alpha")
    assert base == b"v1|provider|system|alpha"
    assert secret_aad("provider", "system", "alpha", bound_to="") == base
    bound = '["https://a.example/v1"]'
    assert secret_aad("provider", "system", "alpha", bound_to=bound) == base + b"|" + bound.encode()

    dek = generate_dek()
    nonce, ct = encrypt_secret(
        dek,
        "sk-bound",
        scope="provider",
        owner_bot_id="system",
        key_id="alpha",
        bound_to=bound,
    )
    assert decrypt_secret(
        dek,
        nonce,
        ct,
        scope="provider",
        owner_bot_id="system",
        key_id="alpha",
        bound_to=bound,
    ) == "sk-bound"
    with pytest.raises(VaultCorruptError):
        decrypt_secret(
            dek, nonce, ct, scope="provider", owner_bot_id="system", key_id="alpha"
        )
    with pytest.raises(VaultCorruptError):
        decrypt_secret(
            dek,
            nonce,
            ct,
            scope="provider",
            owner_bot_id="system",
            key_id="alpha",
            bound_to='["https://evil.example/v1"]',
        )

    old_nonce, old_ct = encrypt_secret(
        dek, "sk-old", scope="provider", owner_bot_id="system", key_id="alpha"
    )
    assert decrypt_secret(
        dek,
        old_nonce,
        old_ct,
        scope="provider",
        owner_bot_id="system",
        key_id="alpha",
        bound_to="",
    ) == "sk-old"

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from thyca.vault.crypto import generate_dek, generate_salt, wrap_dek
from thyca.vault.errors import VaultCorruptError
from thyca.vault.store import VAULT_FILENAME, VaultStore


def test_store_initializes_with_0600_mode_and_wal(tmp_path: Path) -> None:
    store = VaultStore(tmp_path)
    dek = generate_dek()
    kek = generate_dek()
    nonce, wrapped = wrap_dek(dek, kek)
    meta = store.ensure_initialized(
        kdf="scrypt",
        kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32},
        salt=generate_salt(),
        dek_nonce=nonce,
        wrapped_dek=wrapped,
        is_default_passphrase=True,
    )
    assert meta.schema_version == 1
    assert meta.is_default_passphrase is True
    assert meta.revision == 1
    db_path = tmp_path / VAULT_FILENAME
    assert db_path.is_file()
    assert stat.S_IMODE(os.stat(db_path).st_mode) == 0o600


def test_store_rejects_symlinked_database(tmp_path: Path) -> None:
    target = tmp_path / "elsewhere.db"
    target.write_bytes(b"")
    vault_dir = tmp_path / "root"
    vault_dir.mkdir()
    os.symlink(target, vault_dir / VAULT_FILENAME)
    store = VaultStore(vault_dir)
    with pytest.raises(VaultCorruptError, match="symlink"):
        store.read_meta()

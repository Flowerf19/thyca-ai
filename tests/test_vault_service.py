from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from thyca.vault import (
    DEFAULT_PASSPHRASE,
    KeyAccessDeniedError,
    KeyExpiredError,
    KeyNotFoundError,
    KeyTargetDeniedError,
    VaultAuthError,
    VaultCorruptError,
    VaultError,
    VaultLockedError,
    VaultService,
)
from thyca.vault.crypto import encrypt_secret

_FAST_KDF = {"n": 1024, "r": 8, "p": 1, "dklen": 32}


class _Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: int) -> None:
        self.now += timedelta(seconds=seconds)


def test_vault_starts_locked_unlocks_with_default_and_rotates_passphrase(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    st = vault.status()
    assert st.locked is True
    assert st.is_default_passphrase is True
    assert st.legacy_auth_warning is False

    with pytest.raises(VaultLockedError):
        vault.put_provider_key("muse", "sk-muse-123456789", addresses=("https://muse.example/v1",))

    st2 = vault.unlock(DEFAULT_PASSPHRASE)
    assert st2.locked is False
    vault.put_provider_key("muse", "sk-muse-123456789", addresses=("https://muse.example/v1",))
    assert vault.get_provider_key("muse") == "sk-muse-123456789"

    raw_bytes = (tmp_path / "secrets.db").read_bytes()
    assert b"sk-muse-123456789" not in raw_bytes

    st3 = vault.change_passphrase(DEFAULT_PASSPHRASE, "my-strong-vault-pass")
    assert st3.is_default_passphrase is False
    assert st3.locked is False

    vault.lock()
    assert vault.is_locked() is True
    with pytest.raises(VaultAuthError):
        vault.unlock(DEFAULT_PASSPHRASE)

    vault.unlock("my-strong-vault-pass")
    assert vault.get_provider_key("muse") == "sk-muse-123456789"


def test_owner_vs_share_grants_narrowing_cascade_and_aad_tamper(tmp_path: Path) -> None:
    clock = _Clock()
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF, now_fn=clock)
    vault.unlock(DEFAULT_PASSPHRASE)

    revoked_keys: list[tuple[str, str, list[str]]] = []
    revoked_grants: list[tuple[str, str, str]] = []
    vault.subscribe_key_revoked(lambda o, k, g: revoked_keys.append((o, k, g)))
    vault.subscribe_grant_revoked(lambda o, k, g: revoked_grants.append((o, k, g)))

    vault.put_bot_key(
        "march7th",
        "discord_token",
        "disc-tok-secret-abc",
        label="Discord Bot Token",
        targets=["mcp:discord"],
    )

    assert (
        vault.resolve_bot_key(
            "march7th", owner_bot_id=None, key_id="discord_token", target="tool:discord__guild_info"
        )
        == "disc-tok-secret-abc"
    )
    with pytest.raises(KeyTargetDeniedError):
        vault.resolve_bot_key(
            "march7th", owner_bot_id=None, key_id="discord_token", target="bash"
        )

    with pytest.raises(KeyAccessDeniedError):
        vault.resolve_bot_key(
            "thyca",
            owner_bot_id="march7th",
            key_id="discord_token",
            target="tool:discord__guild_info",
        )

    req = vault.create_share_request(
        owner_bot_id="march7th",
        key_id="discord_token",
        grantee_bot_id="thyca",
        proposed_targets=["tool:discord__guild_info"],
        proposed_ttl_s=300,
        reason="Allow Thyca to check guild info",
        origin_window="group-1",
        dm_window="dm-march7th",
    )
    approved = vault.approve_share_request(owner_bot_id="march7th", request_id=req.request_id)
    assert approved["handle"] == "{{key:march7th/discord_token}}"

    assert (
        vault.resolve_bot_key(
            "thyca",
            owner_bot_id="march7th",
            key_id="discord_token",
            target="tool:discord__guild_info",
        )
        == "disc-tok-secret-abc"
    )
    with pytest.raises(KeyTargetDeniedError):
        vault.resolve_bot_key(
            "thyca",
            owner_bot_id="march7th",
            key_id="discord_token",
            target="tool:discord__send_message",
        )

    with pytest.raises(KeyNotFoundError):
        vault.create_share_request(
            owner_bot_id="thyca",
            key_id="discord_token",
            grantee_bot_id="searcher",
            proposed_targets=["tool:discord__guild_info"],
            proposed_ttl_s=None,
            reason="Unauthorized re-share attempt",
            origin_window="dm-thyca",
            dm_window="dm-thyca",
        )

    thyca_keys = vault.list_bot_keys("thyca")
    assert thyca_keys["owned"] == []
    assert len(thyca_keys["shared"]) == 1
    assert thyca_keys["shared"][0]["handle"] == "{{key:march7th/discord_token}}"

    vault.revoke_share("march7th", "discord_token", "thyca")
    assert revoked_grants == [("march7th", "discord_token", "thyca")]
    with pytest.raises(KeyAccessDeniedError):
        vault.resolve_bot_key(
            "thyca",
            owner_bot_id="march7th",
            key_id="discord_token",
            target="tool:discord__guild_info",
        )

    conn = sqlite3.connect(str(tmp_path / "secrets.db"))
    try:
        conn.execute(
            "UPDATE secrets SET owner_bot_id = 'evil' WHERE owner_bot_id = 'march7th' AND key_id = 'discord_token'"
        )
        conn.commit()
    finally:
        conn.close()

    with pytest.raises(VaultCorruptError):
        vault.resolve_bot_key(
            "evil", owner_bot_id=None, key_id="discord_token", target="mcp:discord"
        )


def test_ram_ephemeral_sliding_ttl_and_auto_lock(tmp_path: Path) -> None:
    clock = _Clock()
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF, now_fn=clock)
    lock_reasons: list[str] = []
    vault.subscribe_lock(lock_reasons.append)
    vault.unlock(DEFAULT_PASSPHRASE)

    vault.put_bot_key(
        "march7th",
        "temp_pat",
        "ghp-ephemeral-1234",
        targets=["mcp:github"],
        storage="ram",
        ttl_mode="sliding",
        ttl_seconds=60,
    )
    assert b"ghp-ephemeral-1234" not in (tmp_path / "secrets.db").read_bytes()

    clock.advance(45)
    assert (
        vault.resolve_bot_key("march7th", owner_bot_id=None, key_id="temp_pat", target="mcp:github")
        == "ghp-ephemeral-1234"
    )
    clock.advance(45)
    assert (
        vault.resolve_bot_key("march7th", owner_bot_id=None, key_id="temp_pat", target="mcp:github")
        == "ghp-ephemeral-1234"
    )
    clock.advance(61)
    with pytest.raises(KeyExpiredError):
        vault.resolve_bot_key("march7th", owner_bot_id=None, key_id="temp_pat", target="mcp:github")

    vault.update_settings(auto_lock_s=120)
    vault.put_bot_key("march7th", "session_tok", "tok-session-5555", targets=["mcp:github"], storage="ram")
    clock.advance(121)
    assert vault.is_locked() is True
    assert "auto_lock" in lock_reasons
    vault.unlock(DEFAULT_PASSPHRASE)
    with pytest.raises(KeyNotFoundError):
        vault.resolve_bot_key("march7th", owner_bot_id=None, key_id="session_tok", target="mcp:github")


def test_key_request_fulfill_deny_purge_and_legacy_warning(tmp_path: Path) -> None:
    (tmp_path / "auth.json").write_text('{"providers":{}}', encoding="utf-8")
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    assert vault.status().legacy_auth_warning is True
    vault.unlock(DEFAULT_PASSPHRASE)

    req = vault.create_key_request(
        bot_id="march7th",
        key_id="nace_key",
        label="Nace Key",
        reason="Decision API",
        suggested_targets=["mcp:discord"],
        origin_window="dm-march7th",
        dm_window="dm-march7th",
    )
    fulfilled = vault.fulfill_key_request(
        bot_id="march7th",
        request_id=req.request_id,
        value="nace-secret-777",
    )
    assert fulfilled["handle"] == "{{key:nace_key}}"
    assert vault.resolve_bot_key("march7th", owner_bot_id=None, key_id="nace_key", target="mcp:discord") == "nace-secret-777"

    vault.grant_share("march7th", "nace_key", "thyca", targets=["mcp:discord"])
    vault.purge_bot("march7th")
    with pytest.raises(KeyNotFoundError):
        vault.resolve_bot_key("march7th", owner_bot_id=None, key_id="nace_key", target="mcp:discord")
    with pytest.raises(KeyNotFoundError):
        vault.resolve_bot_key("thyca", owner_bot_id="march7th", key_id="nace_key", target="mcp:discord")
    assert (tmp_path / "auth.json").exists()


def test_ram_key_eviction_and_crash_orphan_grants_never_resurrect(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF, fail_delay_s=0.0)
    vault.unlock(DEFAULT_PASSPHRASE)

    vault.put_bot_key(
        "march7th",
        "temp_shared",
        "ram-secret-1",
        targets=["mcp:discord"],
        storage="ram",
    )
    vault.grant_share("march7th", "temp_shared", "thyca", targets=["mcp:discord"])
    assert (
        vault.resolve_bot_key(
            "thyca", owner_bot_id="march7th", key_id="temp_shared", target="mcp:discord"
        )
        == "ram-secret-1"
    )

    vault.lock()
    vault.unlock(DEFAULT_PASSPHRASE)
    vault.put_bot_key(
        "march7th",
        "temp_shared",
        "fresh-secret-2",
        targets=["mcp:discord"],
        storage="vault",
    )
    with pytest.raises(KeyAccessDeniedError):
        vault.resolve_bot_key(
            "thyca", owner_bot_id="march7th", key_id="temp_shared", target="mcp:discord"
        )

    vault.put_bot_key(
        "march7th",
        "crash_key",
        "ram-crash-1",
        targets=["mcp:discord"],
        storage="ram",
    )
    vault.grant_share("march7th", "crash_key", "thyca", targets=["mcp:discord"])

    restarted = VaultService(tmp_path, kdf_params=_FAST_KDF, fail_delay_s=0.0)
    restarted.unlock(DEFAULT_PASSPHRASE)
    restarted.put_bot_key(
        "march7th",
        "crash_key",
        "ram-crash-recreated",
        targets=["mcp:discord"],
        storage="vault",
    )
    with pytest.raises(KeyAccessDeniedError):
        restarted.resolve_bot_key(
            "thyca", owner_bot_id="march7th", key_id="crash_key", target="mcp:discord"
        )


def test_vault_to_ram_conversion_preserves_grant_until_lock(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF, fail_delay_s=0.0)
    vault.unlock(DEFAULT_PASSPHRASE)

    vault.put_bot_key("march7th", "migrated_tok", "vault-val-1", targets=["mcp:discord"])
    vault.grant_share("march7th", "migrated_tok", "thyca", targets=["mcp:discord"])

    vault.put_bot_key(
        "march7th",
        "migrated_tok",
        "ram-val-2",
        targets=["mcp:discord"],
        storage="ram",
    )
    assert (
        vault.resolve_bot_key(
            "thyca", owner_bot_id="march7th", key_id="migrated_tok", target="mcp:discord"
        )
        == "ram-val-2"
    )
    assert b"ram-val-2" not in (tmp_path / "secrets.db").read_bytes()

    vault.lock()
    vault.unlock(DEFAULT_PASSPHRASE)
    vault.put_bot_key("march7th", "migrated_tok", "vault-val-3", targets=["mcp:discord"])
    with pytest.raises(KeyAccessDeniedError):
        vault.resolve_bot_key(
            "thyca", owner_bot_id="march7th", key_id="migrated_tok", target="mcp:discord"
        )


def test_request_and_share_resolution_is_atomic_single_winner(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF, fail_delay_s=0.0)
    vault.unlock(DEFAULT_PASSPHRASE)

    req1 = vault.create_key_request(
        bot_id="march7th",
        key_id="k1",
        label="K1",
        reason="Need K1",
        suggested_targets=["mcp:discord"],
        origin_window="dm-march7th",
        dm_window="dm-march7th",
    )
    vault.deny_key_request(bot_id="march7th", request_id=req1.request_id)
    with pytest.raises(VaultError, match="already resolved"):
        vault.fulfill_key_request(
            bot_id="march7th", request_id=req1.request_id, value="should-not-save"
        )
    with pytest.raises(KeyNotFoundError):
        vault.resolve_bot_key("march7th", owner_bot_id=None, key_id="k1", target="mcp:discord")

    req2 = vault.create_key_request(
        bot_id="march7th",
        key_id="race_key",
        label="Race",
        reason="Race test",
        suggested_targets=["mcp:discord"],
        origin_window="dm-march7th",
        dm_window="dm-march7th",
    )
    barrier = threading.Barrier(2)
    outcomes: list[tuple[str, str]] = []

    def _do_fulfill() -> None:
        barrier.wait()
        try:
            vault.fulfill_key_request(
                bot_id="march7th", request_id=req2.request_id, value="race-secret"
            )
            outcomes.append(("fulfill", "ok"))
        except VaultError:
            outcomes.append(("fulfill", "err"))

    def _do_deny() -> None:
        barrier.wait()
        try:
            vault.deny_key_request(bot_id="march7th", request_id=req2.request_id)
            outcomes.append(("deny", "ok"))
        except VaultError:
            outcomes.append(("deny", "err"))

    t1 = threading.Thread(target=_do_fulfill)
    t2 = threading.Thread(target=_do_deny)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    winners = [op for op, status in outcomes if status == "ok"]
    assert len(winners) == 1
    final_rec = vault.get_key_request(req2.request_id)
    assert final_rec is not None
    if winners[0] == "fulfill":
        assert final_rec.status == "fulfilled"
        assert (
            vault.resolve_bot_key(
                "march7th", owner_bot_id=None, key_id="race_key", target="mcp:discord"
            )
            == "race-secret"
        )
    else:
        assert final_rec.status == "denied"
        with pytest.raises(KeyNotFoundError):
            vault.resolve_bot_key(
                "march7th", owner_bot_id=None, key_id="race_key", target="mcp:discord"
            )

    vault.put_bot_key("march7th", "share_src", "share-val", targets=["mcp:discord"])
    sreq = vault.create_share_request(
        owner_bot_id="march7th",
        key_id="share_src",
        grantee_bot_id="thyca",
        proposed_targets=["mcp:discord"],
        proposed_ttl_s=None,
        reason="Share test",
        origin_window="dm-march7th",
        dm_window="dm-march7th",
    )
    vault.deny_share_request(owner_bot_id="march7th", request_id=sreq.request_id)
    with pytest.raises(VaultError, match="already resolved"):
        vault.approve_share_request(owner_bot_id="march7th", request_id=sreq.request_id)
    with pytest.raises(KeyAccessDeniedError):
        vault.resolve_bot_key(
            "thyca", owner_bot_id="march7th", key_id="share_src", target="mcp:discord"
        )


def test_wrong_passphrase_applies_fail_delay_on_unlock_and_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    default_vault = VaultService(tmp_path / "default_check", kdf_params=_FAST_KDF)
    assert default_vault._fail_delay_s >= 0.4

    sleeps: list[float] = []
    monkeypatch.setattr("thyca.vault.service.time.sleep", sleeps.append)
    vault = VaultService(tmp_path / "timed", kdf_params=_FAST_KDF, fail_delay_s=0.25)
    with pytest.raises(VaultAuthError):
        vault.unlock("wrong-pass")
    with pytest.raises(VaultAuthError):
        vault.change_passphrase("wrong-pass", "new-pass")
    assert sleeps == [0.25, 0.25]


def _legacy_wildcard_row(vault: VaultService, pid: str, key: str) -> None:
    dek = vault._require_dek()
    nonce, ct = encrypt_secret(
        dek, key, scope="provider", owner_bot_id="system", key_id=pid
    )
    vault._store.upsert_secret(
        scope="provider",
        owner_bot_id="system",
        key_id=pid,
        label=f"Provider {pid}",
        allowed_targets=("*",),
        nonce=nonce,
        ciphertext=ct,
        ttl_mode="persistent",
        ttl_seconds=None,
        expires_at=None,
    )


def test_bound_provider_key_roundtrip_and_legacy_wildcard(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    assert vault.bound_provider_key("missing") is None

    vault.put_provider_key("p", "sk-p", addresses=())
    assert vault.bound_provider_key("p") == ("sk-p", ())
    assert vault.get_provider_key("p") == "sk-p"

    vault.put_provider_key(
        "p", "sk-p2", addresses=["https://a.example/v1", "https://b.example/v1"]
    )
    assert vault.bound_provider_key("p") == (
        "sk-p2", ("https://a.example/v1", "https://b.example/v1")
    )

    _legacy_wildcard_row(vault, "old", "sk-old")
    assert vault.bound_provider_key("old") == ("sk-old", None)
    assert vault.get_provider_key("old") == "sk-old"


def test_edited_allowed_targets_row_fails_integrity_check(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    vault.put_provider_key("p", "sk-p", addresses=("https://a.example/v1",))
    tampered = json.dumps(["https://a.example/v1", "https://evil.example/v1"])
    with sqlite3.connect(vault.db_path) as conn:
        conn.execute(
            "UPDATE secrets SET allowed_targets = ? "
            "WHERE scope = 'provider' AND key_id = 'p'",
            (tampered,),
        )
        conn.commit()
    with pytest.raises(VaultCorruptError):
        vault.bound_provider_key("p")
    with pytest.raises(VaultCorruptError):
        vault.get_provider_key("p")

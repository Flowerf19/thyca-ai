"""VaultService: lifecycle, RAM DEK session, ephemeral cache, Owner/Share auth, and audit."""
from __future__ import annotations

import json
import sys
import threading
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .crypto import (
    DEFAULT_PASSPHRASE,
    KDF_ALGORITHM,
    decrypt_secret,
    default_kdf_params,
    derive_kek,
    encrypt_secret,
    generate_dek,
    generate_salt,
    unwrap_dek,
    wipe_bytes,
    wrap_dek,
)
from .errors import (
    KeyAccessDeniedError,
    KeyExpiredError,
    KeyNotFoundError,
    KeyTargetDeniedError,
    VaultAuthError,
    VaultError,
    VaultLockedError,
)
from .handles import (
    BOT_ID_RE,
    KEY_ID_RE,
    format_handle,
    intersect_targets,
    normalize_targets,
    target_matches,
)
from .store import (
    TTL_MODES,
    KeyRequestRecord,
    KeyShareRequestRecord,
    SecretGrant,
    SecretRecord,
    VaultMeta,
    VaultStore,
    parse_iso_utc,
)

MAX_TTL_SECONDS = 365 * 86400
MAX_AUTO_LOCK_SECONDS = 30 * 86400
_LEGACY_AUTH_FILENAME = "auth.json"
_MAX_PASSPHRASE_CHARS = 512


@dataclass(frozen=True)
class VaultStatus:
    """Non-secret status snapshot returned by APIs and router gates."""

    initialized: bool
    locked: bool
    is_default_passphrase: bool
    auto_lock_s: int | None
    locked_reason: str | None
    legacy_auth_warning: bool
    revision: int

    def to_dict(self) -> dict[str, object]:
        return {
            "initialized": self.initialized,
            "locked": self.locked,
            "isDefaultPassphrase": self.is_default_passphrase,
            "autoLockS": self.auto_lock_s,
            "lockedReason": self.locked_reason,
            "legacyAuthWarning": self.legacy_auth_warning,
            "revision": self.revision,
        }


@dataclass
class _EphemeralSecret:
    owner_bot_id: str
    key_id: str
    label: str
    allowed_targets: tuple[str, ...]
    value: str
    ttl_mode: str
    ttl_seconds: int | None
    expires_at: str | None
    created_at: str
    updated_at: str
    last_used_at: str | None = None


def _check_bot_id(bot_id: object, field: str = "bot_id") -> str:
    if not isinstance(bot_id, str) or not BOT_ID_RE.fullmatch(bot_id) or len(bot_id) > 64:
        raise VaultError(f"invalid {field}")
    return bot_id


def _check_key_id(key_id: object) -> str:
    if not isinstance(key_id, str) or not KEY_ID_RE.fullmatch(key_id):
        raise VaultError("invalid key_id (expected lowercase letters, digits, _, ., -)")
    return key_id


def _check_provider_id(provider_id: object) -> str:
    if not isinstance(provider_id, str) or not provider_id.strip() or len(provider_id) > 64:
        raise VaultError("invalid provider_id")
    return provider_id.strip()


def _check_passphrase(value: object, field: str = "passphrase") -> str:
    if not isinstance(value, str) or not value or len(value) > _MAX_PASSPHRASE_CHARS:
        raise VaultAuthError(f"{field} must be a non-empty string (max {_MAX_PASSPHRASE_CHARS} chars)")
    return value


def _check_ttl(ttl_mode: str, ttl_seconds: int | None, now: datetime) -> tuple[str, int | None, str | None]:
    if ttl_mode not in TTL_MODES:
        raise VaultError("ttl_mode must be persistent, fixed, or sliding")
    if ttl_mode == "persistent":
        if ttl_seconds is not None:
            if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 1 <= ttl_seconds <= MAX_TTL_SECONDS:
                raise VaultError("ttl_seconds must be a positive integer")
            exp = (now + timedelta(seconds=ttl_seconds)).isoformat().replace("+00:00", "Z")
            return ttl_mode, ttl_seconds, exp
        return ttl_mode, None, None
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 1 <= ttl_seconds <= MAX_TTL_SECONDS:
        raise VaultError(f"ttl_mode={ttl_mode!r} requires positive ttl_seconds")
    exp = (now + timedelta(seconds=ttl_seconds)).isoformat().replace("+00:00", "Z")
    return ttl_mode, ttl_seconds, exp


def _is_expired(expires_at: str | None, now: datetime) -> bool:
    if expires_at is None:
        return False
    dt = parse_iso_utc(expires_at)
    return dt is not None and dt <= now


def _earliest_expiry(first: str | None, second: str | None) -> str | None:
    if first is None:
        return second
    if second is None:
        return first
    dt1 = parse_iso_utc(first)
    dt2 = parse_iso_utc(second)
    if dt1 is None:
        return second
    if dt2 is None:
        return first
    return first if dt1 <= dt2 else second


class VaultService:
    """Thread-safe coordinator for `<root>/secrets.db` and RAM-only DEK/leases."""

    def __init__(
        self,
        root: Path,
        *,
        kdf_params: dict[str, int] | None = None,
        now_fn: Callable[[], datetime] | None = None,
        fail_delay_s: float = 0.4,
    ) -> None:
        self._root = Path(root)
        self._store = VaultStore(self._root)
        self._kdf_params = dict(kdf_params) if kdf_params is not None else default_kdf_params()
        self._now_fn = now_fn or (lambda: datetime.now(UTC))
        self._fail_delay_s = max(0.0, float(fail_delay_s))
        self._lock = threading.RLock()
        self._dek: bytearray | None = None
        self._unlocked_at: datetime | None = None
        self._locked_reason: str | None = "startup"
        self._ephemeral: dict[tuple[str, str], _EphemeralSecret] = {}
        self._on_lock: list[Callable[[str], None]] = []
        self._on_unlock: list[Callable[[], None]] = []
        self._on_key_revoked: list[Callable[[str, str, list[str]], None]] = []
        self._on_grant_revoked: list[Callable[[str, str, str], None]] = []
        self._on_bot_key_updated: list[Callable[[list[str]], None]] = []

    @property
    def root(self) -> Path:
        return self._root

    @property
    def db_path(self) -> Path:
        return self._store.path

    def _now(self) -> datetime:
        current = self._now_fn()
        return current.astimezone(UTC) if current.tzinfo is not None else current.replace(tzinfo=UTC)

    def _now_iso(self) -> str:
        return self._now().isoformat().replace("+00:00", "Z")

    def _legacy_auth_present(self) -> bool:
        try:
            return (self._root / _LEGACY_AUTH_FILENAME).exists()
        except OSError:
            return False

    def ensure_initialized(self) -> VaultMeta:
        """Initialize ``secrets.db`` with default passphrase ``thyca`` if missing.

        Never retains the DEK in RAM: a freshly initialized vault starts locked.
        """
        existing = self._store.read_meta()
        if existing is not None:
            return existing
        dek = bytearray(generate_dek())
        salt = generate_salt()
        kek = bytearray(derive_kek(DEFAULT_PASSPHRASE, salt, self._kdf_params))
        try:
            nonce, wrapped = wrap_dek(bytes(dek), bytes(kek))
        finally:
            wipe_bytes(dek)
            wipe_bytes(kek)
        return self._store.ensure_initialized(
            kdf=KDF_ALGORITHM,
            kdf_params=self._kdf_params,
            salt=salt,
            dek_nonce=nonce,
            wrapped_dek=wrapped,
            is_default_passphrase=True,
        )

    def subscribe_lock(self, fn: Callable[[str], None]) -> None:
        with self._lock:
            self._on_lock.append(fn)

    def subscribe_unlock(self, fn: Callable[[], None]) -> None:
        with self._lock:
            self._on_unlock.append(fn)

    def subscribe_key_revoked(self, fn: Callable[[str, str, list[str]], None]) -> None:
        with self._lock:
            self._on_key_revoked.append(fn)

    def subscribe_grant_revoked(self, fn: Callable[[str, str, str], None]) -> None:
        with self._lock:
            self._on_grant_revoked.append(fn)

    def subscribe_bot_key_updated(self, fn: Callable[[list[str]], None]) -> None:
        with self._lock:
            self._on_bot_key_updated.append(fn)

    def _fire_lock(self, reason: str) -> None:
        with self._lock:
            callbacks = list(self._on_lock)
        for fn in callbacks:
            try:
                fn(reason)
            except Exception as exc:
                print(
                    f"vault lock listener failed: {type(exc).__name__}",
                    file=sys.stderr,
                )

    def _fire_unlock(self) -> None:
        with self._lock:
            callbacks = list(self._on_unlock)
        for fn in callbacks:
            try:
                fn()
            except Exception as exc:
                print(
                    f"vault unlock listener failed: {type(exc).__name__}",
                    file=sys.stderr,
                )

    def _fire_key_revoked(self, owner_bot_id: str, key_id: str, grantees: list[str]) -> None:
        with self._lock:
            callbacks = list(self._on_key_revoked)
        for fn in callbacks:
            try:
                fn(owner_bot_id, key_id, list(grantees))
            except Exception as exc:
                print(
                    f"vault key_revoked listener failed: {type(exc).__name__}",
                    file=sys.stderr,
                )

    def _fire_grant_revoked(self, owner_bot_id: str, key_id: str, grantee_bot_id: str) -> None:
        with self._lock:
            callbacks = list(self._on_grant_revoked)
        for fn in callbacks:
            try:
                fn(owner_bot_id, key_id, grantee_bot_id)
            except Exception as exc:
                print(
                    f"vault grant_revoked listener failed: {type(exc).__name__}",
                    file=sys.stderr,
                )

    def _fire_bot_key_updated(self, bot_ids: list[str]) -> None:
        with self._lock:
            callbacks = list(self._on_bot_key_updated)
        targets = sorted(set(bot_ids))
        for fn in callbacks:
            try:
                fn(targets)
            except Exception as exc:
                print(
                    f"vault bot_key_updated listener failed: {type(exc).__name__}",
                    file=sys.stderr,
                )

    def is_locked(self) -> bool:
        self.check_auto_lock()
        with self._lock:
            return self._dek is None

    def check_auto_lock(self) -> bool:
        """Lock the vault if ``auto_lock_s`` has elapsed since unlock. Returns True if locked now."""
        with self._lock:
            if self._dek is None or self._unlocked_at is None:
                return False
            meta = self._store.read_meta()
            if meta is None or meta.auto_lock_s is None:
                return False
            elapsed = (self._now() - self._unlocked_at).total_seconds()
            if elapsed < meta.auto_lock_s:
                return False
        self.lock(reason="auto_lock")
        return True

    def status(self) -> VaultStatus:
        self.check_auto_lock()
        meta = self.ensure_initialized()
        with self._lock:
            locked = self._dek is None
            reason = self._locked_reason if locked else None
        return VaultStatus(
            initialized=True,
            locked=locked,
            is_default_passphrase=meta.is_default_passphrase,
            auto_lock_s=meta.auto_lock_s,
            locked_reason=reason,
            legacy_auth_warning=self._legacy_auth_present(),
            revision=meta.revision,
        )

    def revision(self) -> int:
        return self.ensure_initialized().revision

    def _require_dek(self) -> bytes:
        self.check_auto_lock()
        with self._lock:
            if self._dek is None:
                raise VaultLockedError("vault is locked; unlock with your master passphrase first")
            return bytes(self._dek)

    def _open_dek(self, passphrase: str, action: str) -> bytes:
        """Unwrap the DEK; a wrong passphrase is written to the audit log and answered late."""
        meta = self.ensure_initialized()
        kek = bytearray(derive_kek(passphrase, meta.salt, meta.kdf_params))
        try:
            return unwrap_dek(meta.dek_nonce, meta.wrapped_dek, bytes(kek))
        except VaultAuthError:
            self._store.append_audit(
                actor_bot_id="user",
                scope="vault",
                owner_bot_id="system",
                key_id="master",
                action=action,
                target=None,
                ok=False,
                reason="invalid_passphrase",
            )
            if self._fail_delay_s > 0:
                time.sleep(self._fail_delay_s)
            raise
        finally:
            wipe_bytes(kek)

    def confirm_passphrase(self, passphrase: object, action: str) -> None:
        """Raise VaultAuthError unless this is the master passphrase; changes nothing."""
        dek = bytearray(self._open_dek(_check_passphrase(passphrase), action))
        wipe_bytes(dek)

    def unlock(self, passphrase: str, *, wait_listeners: bool = True) -> VaultStatus:
        """Derive KEK from passphrase, unwrap DEK into RAM, and notify unlock listeners."""
        checked = _check_passphrase(passphrase)
        dek = self._open_dek(checked, "unlock")
        with self._lock:
            wipe_bytes(self._dek)
            self._dek = bytearray(dek)
            self._unlocked_at = self._now()
            self._locked_reason = None
            live_ram = set(self._ephemeral.keys())
        self._store.prune_orphan_grants(live_ram)
        self._store.append_audit(
            actor_bot_id="user",
            scope="vault",
            owner_bot_id="system",
            key_id="master",
            action="unlock",
            target=None,
            ok=True,
            reason=None,
        )
        if wait_listeners:
            self._fire_unlock()
        else:
            threading.Thread(
                target=self._fire_unlock,
                name="thyca-vault-unlock",
                daemon=True,
            ).start()
        return self.status()

    def lock(self, *, reason: str = "manual") -> None:
        """Zero DEK in RAM, discard all RAM ephemeral secrets and their grants, and notify listeners."""
        with self._lock:
            was_unlocked = self._dek is not None
            wipe_bytes(self._dek)
            self._dek = None
            self._unlocked_at = None
            self._locked_reason = reason
            evicted_ephemeral = list(self._ephemeral.keys())
            self._ephemeral.clear()
        if self._store.exists():
            for owner, kid in evicted_ephemeral:
                try:
                    self._store.delete_grants_for_key(owner, kid)
                except VaultError as exc:
                    print(
                        f"vault failed to purge grants for evicted RAM key: {type(exc).__name__}",
                        file=sys.stderr,
                    )
            if was_unlocked:
                try:
                    self._store.append_audit(
                        actor_bot_id="user" if reason == "manual" else "system",
                        scope="vault",
                        owner_bot_id="system",
                        key_id="master",
                        action="lock",
                        target=None,
                        ok=True,
                        reason=reason,
                    )
                except VaultError as exc:
                    print(
                        f"vault lock audit failed: {type(exc).__name__}",
                        file=sys.stderr,
                    )
        self._fire_lock(reason)

    def change_passphrase(self, current_passphrase: str, new_passphrase: str) -> VaultStatus:
        """Verify current passphrase and atomically re-wrap the existing DEK."""
        cur = _check_passphrase(current_passphrase, "currentPassphrase")
        nxt = _check_passphrase(new_passphrase, "newPassphrase")
        dek = bytearray(self._open_dek(cur, "change_passphrase"))
        new_salt = generate_salt()
        new_kek = bytearray(derive_kek(nxt, new_salt, self._kdf_params))
        try:
            new_nonce, new_wrapped = wrap_dek(bytes(dek), bytes(new_kek))
        finally:
            wipe_bytes(new_kek)
            wipe_bytes(dek)
        self._store.update_wrapped_dek(
            kdf=KDF_ALGORITHM,
            kdf_params=self._kdf_params,
            salt=new_salt,
            dek_nonce=new_nonce,
            wrapped_dek=new_wrapped,
            is_default_passphrase=(nxt == DEFAULT_PASSPHRASE),
        )
        self._store.append_audit(
            actor_bot_id="user",
            scope="vault",
            owner_bot_id="system",
            key_id="master",
            action="change_passphrase",
            target=None,
            ok=True,
            reason=None,
        )
        return self.status()

    def update_settings(self, *, auto_lock_s: int | None) -> VaultStatus:
        """Configure optional vault auto-lock timeout (requires unlocked vault)."""
        self._require_dek()
        if auto_lock_s is not None and (
            isinstance(auto_lock_s, bool)
            or not isinstance(auto_lock_s, int)
            or not 60 <= auto_lock_s <= MAX_AUTO_LOCK_SECONDS
        ):
            raise VaultError(
                f"autoLockS must be null or an integer between 60 and {MAX_AUTO_LOCK_SECONDS}"
            )
        self._store.update_auto_lock(auto_lock_s)
        with self._lock:
            if self._dek is not None:
                self._unlocked_at = self._now()
        self._store.append_audit(
            actor_bot_id="user",
            scope="vault",
            owner_bot_id="system",
            key_id="master",
            action="settings",
            target=None,
            ok=True,
            reason=f"auto_lock_s={auto_lock_s}",
        )
        return self.status()

    def reset(self) -> VaultStatus:
        """Destructively wipe ``secrets.db`` and re-initialize an empty locked vault."""
        self.lock(reason="reset")
        self._store.destroy_files()
        self.ensure_initialized()
        return self.status()

    def put_provider_key(
        self, provider_id: str, value: str, *, addresses: Iterable[str]
    ) -> None:
        """Store a provider key bound to ``addresses`` (empty means no address)."""
        pid = _check_provider_id(provider_id)
        if not isinstance(value, str) or not value.strip():
            raise VaultError("provider apiKey must be a non-empty string")
        address_list = list(addresses)
        bound_to = json.dumps(address_list, ensure_ascii=False)
        dek = self._require_dek()
        nonce, ciphertext = encrypt_secret(
            dek,
            value.strip(),
            scope="provider",
            owner_bot_id="system",
            key_id=pid,
            bound_to=bound_to,
        )
        self._store.upsert_secret(
            scope="provider",
            owner_bot_id="system",
            key_id=pid,
            label=f"Provider {pid}",
            allowed_targets=tuple(address_list),
            nonce=nonce,
            ciphertext=ciphertext,
            ttl_mode="persistent",
            ttl_seconds=None,
            expires_at=None,
        )
        self._store.append_audit(
            actor_bot_id="user",
            scope="provider",
            owner_bot_id="system",
            key_id=pid,
            action="put",
            target=f"provider:{pid}",
            ok=True,
        )

    def bound_provider_key(
        self, provider_id: str
    ) -> tuple[str, tuple[str, ...] | None] | None:
        """Return ``(key, addresses)``; ``None`` addresses marks an unbound legacy row."""
        pid = _check_provider_id(provider_id)
        dek = self._require_dek()
        record = self._store.get_secret("provider", "system", pid)
        if record is None:
            return None
        addresses = None if record.allowed_targets == ("*",) else record.allowed_targets
        bound_to = (
            "" if addresses is None
            else json.dumps(list(addresses), ensure_ascii=False)
        )
        value = decrypt_secret(
            dek,
            record.nonce,
            record.ciphertext,
            scope="provider",
            owner_bot_id="system",
            key_id=pid,
            bound_to=bound_to,
        )
        return value, addresses

    def get_provider_key(self, provider_id: str) -> str | None:
        found = self.bound_provider_key(provider_id)
        return found[0] if found is not None else None

    def delete_provider_key(self, provider_id: str) -> bool:
        pid = _check_provider_id(provider_id)
        self._require_dek()
        deleted, _ = self._store.delete_secret("provider", "system", pid)
        if deleted:
            self._store.append_audit(
                actor_bot_id="user",
                scope="provider",
                owner_bot_id="system",
                key_id=pid,
                action="delete",
                target=f"provider:{pid}",
                ok=True,
            )
        return deleted

    def provider_key_presence(self) -> dict[str, bool]:
        """Non-secret map of stored provider ids (does not require decryption)."""
        self.ensure_initialized()
        return {
            rec.key_id: True
            for rec in self._store.list_secrets(scope="provider", owner_bot_id="system")
        }

    def put_bot_key(
        self,
        owner_bot_id: str,
        key_id: str,
        value: str,
        *,
        label: str = "",
        targets: Iterable[str],
        storage: str = "vault",
        ttl_mode: str = "persistent",
        ttl_seconds: int | None = None,
    ) -> dict[str, object]:
        """Store or replace one bot-owned key in encrypted SQLite or RAM cache."""
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        kid = _check_key_id(key_id)
        if not isinstance(value, str) or not value:
            raise VaultError("secret value must be a non-empty string")
        if storage not in ("vault", "ram"):
            raise VaultError("storage must be 'vault' or 'ram'")
        norm_targets = normalize_targets(targets)
        if not norm_targets:
            raise VaultError("targets must contain at least one allowed target")
        dek = self._require_dek()
        now = self._now()
        clean_mode, clean_ttl_s, expires_at = _check_ttl(ttl_mode, ttl_seconds, now)
        clean_label = (label or kid).strip()[:120] or kid
        now_iso = self._now_iso()
        if storage == "ram":
            with self._lock:
                existed = (
                    (owner, kid) in self._ephemeral
                    or self._store.get_secret("bot", owner, kid) is not None
                )
                if not existed:
                    self._store.delete_grants_for_key(owner, kid)
                else:
                    self._store.delete_secret_row_only("bot", owner, kid)
                self._ephemeral[(owner, kid)] = _EphemeralSecret(
                    owner_bot_id=owner,
                    key_id=kid,
                    label=clean_label,
                    allowed_targets=norm_targets,
                    value=value,
                    ttl_mode=clean_mode,
                    ttl_seconds=clean_ttl_s,
                    expires_at=expires_at,
                    created_at=now_iso,
                    updated_at=now_iso,
                )
        else:
            nonce, ciphertext = encrypt_secret(
                dek, value, scope="bot", owner_bot_id=owner, key_id=kid
            )
            with self._lock:
                existed = (
                    (owner, kid) in self._ephemeral
                    or self._store.get_secret("bot", owner, kid) is not None
                )
                if not existed:
                    self._store.delete_grants_for_key(owner, kid)
                self._ephemeral.pop((owner, kid), None)
                self._store.upsert_secret(
                    scope="bot",
                    owner_bot_id=owner,
                    key_id=kid,
                    label=clean_label,
                    allowed_targets=norm_targets,
                    nonce=nonce,
                    ciphertext=ciphertext,
                    ttl_mode=clean_mode,
                    ttl_seconds=clean_ttl_s,
                    expires_at=expires_at,
                )
        self._store.append_audit(
            actor_bot_id="user",
            scope="bot",
            owner_bot_id=owner,
            key_id=kid,
            action="put",
            target=",".join(norm_targets),
            ok=True,
            reason=f"storage={storage}",
        )
        grantees = [
            g.grantee_bot_id
            for g in self._store.list_grants_for_owner(owner)
            if g.key_id == kid
        ]
        self._fire_bot_key_updated([owner, *grantees])
        return {
            "owner_bot_id": owner,
            "key_id": kid,
            "handle": format_handle(kid),
            "label": clean_label,
            "targets": list(norm_targets),
            "storage": storage,
            "ttl_mode": clean_mode,
            "ttl_seconds": clean_ttl_s,
            "expires_at": expires_at,
        }

    def _lookup_owned_secret(
        self, owner_bot_id: str, key_id: str
    ) -> tuple[_EphemeralSecret | SecretRecord | None, str]:
        with self._lock:
            ephemeral = self._ephemeral.get((owner_bot_id, key_id))
            if ephemeral is not None:
                return ephemeral, "ram"
        rec = self._store.get_secret("bot", owner_bot_id, key_id)
        if rec is not None:
            return rec, "vault"
        return None, ""

    def delete_bot_key(self, owner_bot_id: str, key_id: str) -> bool:
        """Delete an owned bot key, cascade-revoke all its share grants, and notify listeners."""
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        kid = _check_key_id(key_id)
        self._require_dek()
        with self._lock:
            had_ram = self._ephemeral.pop((owner, kid), None) is not None
            had_db, grantees = self._store.delete_secret("bot", owner, kid)
        deleted = had_ram or had_db
        if deleted or grantees:
            self._store.append_audit(
                actor_bot_id="user",
                scope="bot",
                owner_bot_id=owner,
                key_id=kid,
                action="delete",
                target=None,
                ok=True,
            )
            self._fire_key_revoked(owner, kid, grantees)
        return deleted

    def resolve_bot_key(
        self,
        actor_bot_id: str,
        *,
        owner_bot_id: str | None,
        key_id: str,
        target: str,
    ) -> str:
        """Authorize and decrypt a bot key for ``actor_bot_id`` on ``target``."""
        actor = _check_bot_id(actor_bot_id, "actor_bot_id")
        owner = _check_bot_id(owner_bot_id, "owner_bot_id") if owner_bot_id else actor
        kid = _check_key_id(key_id)
        dek = self._require_dek()
        now = self._now()
        entry, storage = self._lookup_owned_secret(owner, kid)
        if entry is None:
            self._store.append_audit(
                actor_bot_id=actor,
                scope="bot",
                owner_bot_id=owner,
                key_id=kid,
                action="resolve",
                target=target,
                ok=False,
                reason="key_missing",
            )
            raise KeyNotFoundError(f"unknown key: {format_handle(kid, owner if owner != actor else None)}")

        if _is_expired(entry.expires_at, now):
            with self._lock:
                self._ephemeral.pop((owner, kid), None)
                _, grantees = self._store.delete_secret("bot", owner, kid)
            self._store.append_audit(
                actor_bot_id=actor,
                scope="bot",
                owner_bot_id=owner,
                key_id=kid,
                action="expired",
                target=target,
                ok=False,
                reason="key_expired",
            )
            self._fire_key_revoked(owner, kid, grantees)
            raise KeyExpiredError(f"key expired: {format_handle(kid, owner if owner != actor else None)}")

        if actor == owner:
            effective_targets = entry.allowed_targets
        else:
            grant = self._store.get_grant(owner, kid, actor)
            if grant is None:
                self._store.append_audit(
                    actor_bot_id=actor,
                    scope="bot",
                    owner_bot_id=owner,
                    key_id=kid,
                    action="resolve",
                    target=target,
                    ok=False,
                    reason="key_denied",
                )
                raise KeyAccessDeniedError(f"bot {actor!r} is not authorized to use {owner}/{kid}")
            if _is_expired(grant.expires_at, now):
                self._store.delete_grant(owner, kid, actor)
                self._store.append_audit(
                    actor_bot_id=actor,
                    scope="bot",
                    owner_bot_id=owner,
                    key_id=kid,
                    action="grant_expired",
                    target=target,
                    ok=False,
                    reason="key_expired",
                )
                self._fire_grant_revoked(owner, kid, actor)
                raise KeyExpiredError(f"shared grant expired: {format_handle(kid, owner)}")
            effective_targets = intersect_targets(entry.allowed_targets, grant.allowed_targets)

        if not target_matches(effective_targets, target):
            self._store.append_audit(
                actor_bot_id=actor,
                scope="bot",
                owner_bot_id=owner,
                key_id=kid,
                action="resolve",
                target=target,
                ok=False,
                reason="key_target_denied",
            )
            raise KeyTargetDeniedError(f"key {owner}/{kid} is not allowed for target {target!r}")

        now_iso = self._now_iso()
        new_exp: str | None = None
        update_exp = False
        if entry.ttl_mode == "sliding" and entry.ttl_seconds is not None:
            new_exp = (now + timedelta(seconds=entry.ttl_seconds)).isoformat().replace("+00:00", "Z")
            update_exp = True

        if storage == "ram":
            assert isinstance(entry, _EphemeralSecret)
            with self._lock:
                entry.last_used_at = now_iso
                if update_exp:
                    entry.expires_at = new_exp
                plaintext = entry.value
        else:
            assert isinstance(entry, SecretRecord)
            plaintext = decrypt_secret(
                dek,
                entry.nonce,
                entry.ciphertext,
                scope="bot",
                owner_bot_id=owner,
                key_id=kid,
            )
            self._store.touch_secret_usage(
                "bot",
                owner,
                kid,
                last_used_at=now_iso,
                new_expires_at=new_exp,
                update_expiry=update_exp,
            )

        self._store.append_audit(
            actor_bot_id=actor,
            scope="bot",
            owner_bot_id=owner,
            key_id=kid,
            action="resolve",
            target=target,
            ok=True,
        )
        return plaintext

    def get_share(
        self, owner_bot_id: str, key_id: str, grantee_bot_id: str
    ) -> SecretGrant | None:
        """Return the raw non-expired share grant for ``(owner, key_id, grantee)``."""
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        kid = _check_key_id(key_id)
        grantee = _check_bot_id(grantee_bot_id, "grantee_bot_id")
        grant = self._store.get_grant(owner, kid, grantee)
        if grant is None or _is_expired(grant.expires_at, self._now()):
            return None
        return grant

    def restore_share(self, prior: SecretGrant, *, notify: bool = True) -> None:
        """Restore a prior share grant snapshot (for transactional rollback)."""
        self._require_dek()
        self._store.upsert_grant(
            owner_bot_id=prior.owner_bot_id,
            key_id=prior.key_id,
            grantee_bot_id=prior.grantee_bot_id,
            allowed_targets=prior.allowed_targets,
            expires_at=prior.expires_at,
            granted_by=prior.granted_by,
        )
        if notify:
            self._fire_bot_key_updated([prior.grantee_bot_id])

    def grant_share(
        self,
        owner_bot_id: str,
        key_id: str,
        grantee_bot_id: str,
        *,
        targets: Iterable[str],
        ttl_seconds: int | None = None,
        cap_expires_at: str | None = None,
        granted_by: str = "user",
        notify: bool = True,
    ) -> dict[str, object]:
        """Grant use-only access to ``grantee_bot_id`` on an owned key."""
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        kid = _check_key_id(key_id)
        grantee = _check_bot_id(grantee_bot_id, "grantee_bot_id")
        if owner == grantee:
            raise VaultError("cannot share a key with its own owner")
        self._require_dek()
        now = self._now()
        entry, _ = self._lookup_owned_secret(owner, kid)
        if entry is None:
            raise KeyNotFoundError(f"unknown key: {owner}/{kid}")
        if _is_expired(entry.expires_at, now):
            raise KeyExpiredError(f"key expired: {owner}/{kid}")
        effective = intersect_targets(entry.allowed_targets, targets)
        if not effective:
            raise KeyTargetDeniedError("share targets do not overlap with key's allowed targets")
        expires_at: str | None = None
        if ttl_seconds is not None:
            if (
                isinstance(ttl_seconds, bool)
                or not isinstance(ttl_seconds, int)
                or not 1 <= ttl_seconds <= MAX_TTL_SECONDS
            ):
                raise VaultError("ttl_seconds must be a positive integer")
            expires_at = (now + timedelta(seconds=ttl_seconds)).isoformat().replace("+00:00", "Z")
        if cap_expires_at is not None:
            expires_at = _earliest_expiry(expires_at, cap_expires_at)
        grant = self._store.upsert_grant(
            owner_bot_id=owner,
            key_id=kid,
            grantee_bot_id=grantee,
            allowed_targets=effective,
            expires_at=expires_at,
            granted_by=granted_by,
        )
        self._store.append_audit(
            actor_bot_id=granted_by,
            scope="bot",
            owner_bot_id=owner,
            key_id=kid,
            action="grant",
            target=f"{grantee}:{','.join(effective)}",
            ok=True,
        )
        if notify:
            self._fire_bot_key_updated([grantee])
        return {
            "owner_bot_id": grant.owner_bot_id,
            "key_id": grant.key_id,
            "grantee_bot_id": grant.grantee_bot_id,
            "handle": format_handle(grant.key_id, grant.owner_bot_id),
            "targets": list(grant.allowed_targets),
            "expires_at": grant.expires_at,
            "granted_by": grant.granted_by,
            "created_at": grant.created_at,
        }

    def revoke_share(
        self, owner_bot_id: str, key_id: str, grantee_bot_id: str, *, notify: bool = True
    ) -> bool:
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        kid = _check_key_id(key_id)
        grantee = _check_bot_id(grantee_bot_id, "grantee_bot_id")
        self._require_dek()
        removed = self._store.delete_grant(owner, kid, grantee)
        if removed:
            self._store.append_audit(
                actor_bot_id="user",
                scope="bot",
                owner_bot_id=owner,
                key_id=kid,
                action="revoke_grant",
                target=grantee,
                ok=True,
            )
            if notify:
                self._fire_grant_revoked(owner, kid, grantee)
        return removed

    def list_bot_keys(self, bot_id: str) -> dict[str, object]:
        """Return non-secret metadata split into ``owned`` and ``shared`` keys."""
        bid = _check_bot_id(bot_id)
        self.ensure_initialized()
        now = self._now()
        grants_by_key: dict[str, list[dict[str, object]]] = {}
        for g in self._store.list_grants_for_owner(bid):
            if _is_expired(g.expires_at, now):
                continue
            grants_by_key.setdefault(g.key_id, []).append(
                {
                    "grantee_bot_id": g.grantee_bot_id,
                    "targets": list(g.allowed_targets),
                    "expires_at": g.expires_at,
                    "granted_by": g.granted_by,
                    "created_at": g.created_at,
                }
            )

        owned_map: dict[str, dict[str, object]] = {}
        for rec in self._store.list_secrets(scope="bot", owner_bot_id=bid):
            owned_map[rec.key_id] = {
                "owner_bot_id": bid,
                "key_id": rec.key_id,
                "handle": format_handle(rec.key_id),
                "label": rec.label,
                "targets": list(rec.allowed_targets),
                "storage": "vault",
                "ttl_mode": rec.ttl_mode,
                "ttl_seconds": rec.ttl_seconds,
                "expires_at": rec.expires_at,
                "expired": _is_expired(rec.expires_at, now),
                "last_used_at": rec.last_used_at,
                "grants": grants_by_key.get(rec.key_id, []),
            }
        with self._lock:
            for (owner, kid), eph in self._ephemeral.items():
                if owner != bid:
                    continue
                owned_map[kid] = {
                    "owner_bot_id": bid,
                    "key_id": kid,
                    "handle": format_handle(kid),
                    "label": eph.label,
                    "targets": list(eph.allowed_targets),
                    "storage": "ram",
                    "ttl_mode": eph.ttl_mode,
                    "ttl_seconds": eph.ttl_seconds,
                    "expires_at": eph.expires_at,
                    "expired": _is_expired(eph.expires_at, now),
                    "last_used_at": eph.last_used_at,
                    "grants": grants_by_key.get(kid, []),
                }

        shared_list: list[dict[str, object]] = []
        for grant in self._store.list_grants_for_grantee(bid):
            if _is_expired(grant.expires_at, now):
                continue
            entry, storage = self._lookup_owned_secret(grant.owner_bot_id, grant.key_id)
            if entry is None or _is_expired(entry.expires_at, now):
                continue
            effective_targets = intersect_targets(entry.allowed_targets, grant.allowed_targets)
            if not effective_targets:
                continue
            shared_list.append(
                {
                    "owner_bot_id": grant.owner_bot_id,
                    "key_id": grant.key_id,
                    "handle": format_handle(grant.key_id, grant.owner_bot_id),
                    "label": entry.label,
                    "targets": list(effective_targets),
                    "storage": storage,
                    "expires_at": _earliest_expiry(entry.expires_at, grant.expires_at),
                    "granted_by": grant.granted_by,
                }
            )

        all_key_reqs = self._store.list_key_requests(bid, status=None)
        pending_requests = [
            {
                "request_id": r.request_id,
                "bot_id": r.bot_id,
                "key_id": r.key_id,
                "label": r.label,
                "reason": r.reason,
                "suggested_targets": list(r.suggested_targets),
                "origin_window": r.origin_window,
                "dm_window": r.dm_window,
                "status": r.status,
                "created_at": r.created_at,
            }
            for r in all_key_reqs
            if r.status == "waiting"
        ]
        all_share_reqs = self._store.list_share_requests(bid, status=None)
        pending_shares = [
            {
                "request_id": r.request_id,
                "owner_bot_id": r.owner_bot_id,
                "key_id": r.key_id,
                "grantee_bot_id": r.grantee_bot_id,
                "proposed_targets": list(r.proposed_targets),
                "proposed_ttl_s": r.proposed_ttl_s,
                "reason": r.reason,
                "origin_window": r.origin_window,
                "dm_window": r.dm_window,
                "status": r.status,
                "created_at": r.created_at,
            }
            for r in all_share_reqs
            if r.status == "waiting"
        ]
        return {
            "bot_id": bid,
            "owned": [owned_map[k] for k in sorted(owned_map)],
            "shared": shared_list,
            "pending_requests": pending_requests,
            "pending_share_requests": pending_shares,
            "request_states": {r.request_id: r.status for r in all_key_reqs[:200]},
            "share_request_states": {r.request_id: r.status for r in all_share_reqs[:200]},
        }

    def create_key_request(
        self,
        *,
        bot_id: str,
        key_id: str,
        label: str,
        reason: str,
        suggested_targets: Iterable[str],
        origin_window: str,
        dm_window: str,
    ) -> KeyRequestRecord:
        bid = _check_bot_id(bot_id)
        kid = _check_key_id(key_id)
        norm_targets = normalize_targets(suggested_targets)
        if not norm_targets:
            raise VaultError("suggested_targets must contain at least one target")
        if not isinstance(reason, str) or not reason.strip():
            raise VaultError("reason must be a non-empty string")
        self.ensure_initialized()
        request_id = f"req-{uuid.uuid4().hex[:12]}"
        return self._store.create_key_request(
            request_id=request_id,
            bot_id=bid,
            key_id=kid,
            label=(label or kid).strip()[:120] or kid,
            reason=reason.strip()[:500],
            suggested_targets=norm_targets,
            origin_window=origin_window,
            dm_window=dm_window,
        )

    def get_key_request(self, request_id: str) -> KeyRequestRecord | None:
        return self._store.get_key_request(request_id)

    def fulfill_key_request(
        self,
        *,
        bot_id: str,
        request_id: str,
        value: str,
        targets: Iterable[str] | None = None,
        storage: str = "vault",
        ttl_mode: str = "persistent",
        ttl_seconds: int | None = None,
    ) -> dict[str, object]:
        bid = _check_bot_id(bot_id)
        if not isinstance(value, str) or not value:
            raise VaultError("secret value must be a non-empty string")
        if storage not in ("vault", "ram"):
            raise VaultError("storage must be 'vault' or 'ram'")
        self._require_dek()
        _check_ttl(ttl_mode, ttl_seconds, self._now())
        with self._lock:
            req = self._store.get_key_request(request_id)
            if req is None or req.bot_id != bid:
                raise KeyNotFoundError("unknown key request")
            effective_targets = (
                normalize_targets(targets) if targets is not None else req.suggested_targets
            )
            if not effective_targets:
                raise VaultError("targets must contain at least one allowed target")
            resolved = self._store.resolve_key_request(request_id, "fulfilled")
            if resolved is None:
                raise VaultError(f"key request already resolved: {req.status}")
        stored = self.put_bot_key(
            bid,
            req.key_id,
            value,
            label=req.label,
            targets=effective_targets,
            storage=storage,
            ttl_mode=ttl_mode,
            ttl_seconds=ttl_seconds,
        )
        return {**stored, "request_id": request_id, "status": "fulfilled"}

    def deny_key_request(self, *, bot_id: str, request_id: str) -> KeyRequestRecord:
        bid = _check_bot_id(bot_id)
        with self._lock:
            req = self._store.get_key_request(request_id)
            if req is None or req.bot_id != bid:
                raise KeyNotFoundError("unknown key request")
            resolved = self._store.resolve_key_request(request_id, "denied")
            if resolved is None:
                raise VaultError(f"key request already resolved: {req.status}")
        self._store.append_audit(
            actor_bot_id="user",
            scope="bot",
            owner_bot_id=bid,
            key_id=req.key_id,
            action="deny_request",
            target=request_id,
            ok=True,
        )
        return resolved

    def cancel_key_request(self, request_id: str) -> KeyRequestRecord | None:
        with self._lock:
            return self._store.resolve_key_request(request_id, "cancelled")

    def create_share_request(
        self,
        *,
        owner_bot_id: str,
        key_id: str,
        grantee_bot_id: str,
        proposed_targets: Iterable[str],
        proposed_ttl_s: int | None,
        reason: str,
        origin_window: str,
        dm_window: str,
    ) -> KeyShareRequestRecord:
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        kid = _check_key_id(key_id)
        grantee = _check_bot_id(grantee_bot_id, "grantee_bot_id")
        if owner == grantee:
            raise VaultError("cannot share a key with its own owner")
        if not isinstance(reason, str) or not reason.strip():
            raise VaultError("reason must be a non-empty string")
        self.ensure_initialized()
        entry, _ = self._lookup_owned_secret(owner, kid)
        if entry is None:
            raise KeyNotFoundError(f"you do not own key {kid!r}")
        if _is_expired(entry.expires_at, self._now()):
            raise KeyExpiredError(f"key expired: {kid}")
        effective = intersect_targets(entry.allowed_targets, proposed_targets)
        if not effective:
            raise KeyTargetDeniedError("proposed targets do not overlap with key's allowed targets")
        if proposed_ttl_s is not None and (
            isinstance(proposed_ttl_s, bool)
            or not isinstance(proposed_ttl_s, int)
            or not 1 <= proposed_ttl_s <= MAX_TTL_SECONDS
        ):
            raise VaultError("proposed_ttl_s must be a positive integer")
        request_id = f"shr-{uuid.uuid4().hex[:12]}"
        return self._store.create_share_request(
            request_id=request_id,
            owner_bot_id=owner,
            key_id=kid,
            grantee_bot_id=grantee,
            proposed_targets=effective,
            proposed_ttl_s=proposed_ttl_s,
            reason=reason.strip()[:500],
            origin_window=origin_window,
            dm_window=dm_window,
        )

    def get_share_request(self, request_id: str) -> KeyShareRequestRecord | None:
        return self._store.get_share_request(request_id)

    def approve_share_request(
        self,
        *,
        owner_bot_id: str,
        request_id: str,
        targets: Iterable[str] | None = None,
        ttl_seconds: int | None = None,
    ) -> dict[str, object]:
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        self._require_dek()
        with self._lock:
            req = self._store.get_share_request(request_id)
            if req is None or req.owner_bot_id != owner:
                raise KeyNotFoundError("unknown share request")
            if req.status != "waiting":
                raise VaultError(f"share request already resolved: {req.status}")
            chosen_targets = targets if targets is not None else req.proposed_targets
            chosen_ttl = ttl_seconds if ttl_seconds is not None else req.proposed_ttl_s
            entry, _ = self._lookup_owned_secret(owner, req.key_id)
            if entry is None:
                raise KeyNotFoundError(f"unknown key: {owner}/{req.key_id}")
            if _is_expired(entry.expires_at, self._now()):
                raise KeyExpiredError(f"key expired: {owner}/{req.key_id}")
            effective = intersect_targets(entry.allowed_targets, chosen_targets)
            if not effective:
                raise KeyTargetDeniedError(
                    "share targets do not overlap with key's allowed targets"
                )
            if chosen_ttl is not None and (
                isinstance(chosen_ttl, bool)
                or not isinstance(chosen_ttl, int)
                or not 1 <= chosen_ttl <= MAX_TTL_SECONDS
            ):
                raise VaultError("ttl_seconds must be a positive integer")
            resolved = self._store.resolve_share_request(request_id, "approved")
            if resolved is None:
                raise VaultError(f"share request already resolved: {req.status}")
        grant = self.grant_share(
            owner,
            req.key_id,
            req.grantee_bot_id,
            targets=effective,
            ttl_seconds=chosen_ttl,
            granted_by="user",
        )
        return {**grant, "request_id": request_id, "status": "approved"}

    def deny_share_request(self, *, owner_bot_id: str, request_id: str) -> KeyShareRequestRecord:
        owner = _check_bot_id(owner_bot_id, "owner_bot_id")
        with self._lock:
            req = self._store.get_share_request(request_id)
            if req is None or req.owner_bot_id != owner:
                raise KeyNotFoundError("unknown share request")
            resolved = self._store.resolve_share_request(request_id, "denied")
            if resolved is None:
                raise VaultError(f"share request already resolved: {req.status}")
        self._store.append_audit(
            actor_bot_id="user",
            scope="bot",
            owner_bot_id=owner,
            key_id=req.key_id,
            action="deny_share",
            target=req.grantee_bot_id,
            ok=True,
        )
        return resolved

    def cancel_share_request(self, request_id: str) -> KeyShareRequestRecord | None:
        with self._lock:
            return self._store.resolve_share_request(request_id, "cancelled")

    def purge_bot(self, bot_id: str) -> None:
        """Delete every key and grant belonging to or shared with ``bot_id``."""
        bid = _check_bot_id(bot_id)
        self.ensure_initialized()
        ram_keys: list[str] = []
        with self._lock:
            for key in [k for k in self._ephemeral if k[0] == bid]:
                self._ephemeral.pop(key, None)
                ram_keys.append(key[1])
        db_keys, affected_grantees = self._store.purge_bot(bid)
        grantees_by_key: dict[str, list[str]] = {}
        for grantee, owner_key in affected_grantees:
            _, _, kid = owner_key.partition("/")
            grantees_by_key.setdefault(kid, []).append(grantee)
        for kid in sorted(set(ram_keys) | set(db_keys)):
            self._fire_key_revoked(bid, kid, grantees_by_key.get(kid, []))
        self._store.append_audit(
            actor_bot_id="system",
            scope="bot",
            owner_bot_id=bid,
            key_id="*",
            action="purge_bot",
            target=None,
            ok=True,
        )

    def sweep_expired(self) -> dict[str, int]:
        """Evict expired secrets and grants and enforce auto-lock; returns counts."""
        locked_now = self.check_auto_lock()
        if locked_now:
            return {"auto_locked": 1, "expired_keys": 0, "expired_grants": 0}
        now = self._now()
        expired_keys: list[tuple[str, str, list[str]]] = []
        expired_grants: list[tuple[str, str, str]] = []
        with self._lock:
            for (owner, kid), eph in list(self._ephemeral.items()):
                if _is_expired(eph.expires_at, now):
                    self._ephemeral.pop((owner, kid), None)
                    _, grantees = self._store.delete_secret("bot", owner, kid)
                    expired_keys.append((owner, kid, grantees))
        if self._store.exists():
            for rec in self._store.list_secrets(scope="bot"):
                if _is_expired(rec.expires_at, now):
                    _, grantees = self._store.delete_secret("bot", rec.owner_bot_id, rec.key_id)
                    expired_keys.append((rec.owner_bot_id, rec.key_id, grantees))
            expired_grants.extend(
                (grant.owner_bot_id, grant.key_id, grant.grantee_bot_id)
                for grant in self._store.list_all_grants()
                if _is_expired(grant.expires_at, now)
                and self._store.delete_grant(
                    grant.owner_bot_id, grant.key_id, grant.grantee_bot_id
                )
            )
        for owner, kid, grantees in expired_keys:
            self._fire_key_revoked(owner, kid, grantees)
        for owner, kid, grantee in expired_grants:
            self._fire_grant_revoked(owner, kid, grantee)
        return {
            "auto_locked": 0,
            "expired_keys": len(expired_keys),
            "expired_grants": len(expired_grants),
        }

    def list_audit(self, limit: int = 100) -> list[dict[str, object]]:
        self.ensure_initialized()
        return self._store.list_audit(limit=limit)

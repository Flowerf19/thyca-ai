"""SQLite WAL storage backend for ``<root>/secrets.db`` (mode 0600).

All cryptographic KDF work runs outside SQLite transactions; transactions only
wrap short local reads and writes under ``BEGIN IMMEDIATE``. Symlinked database
files or WAL sidecars are rejected fail-closed.
"""
from __future__ import annotations

import json
import os
import sqlite3
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .errors import VaultCorruptError, VaultError

VAULT_FILENAME = "secrets.db"
SCHEMA_VERSION = 1

SCOPES = frozenset({"provider", "bot"})
TTL_MODES = frozenset({"persistent", "fixed", "sliding"})
REQUEST_STATUSES = frozenset({"waiting", "fulfilled", "denied", "cancelled", "expired"})
SHARE_STATUSES = frozenset({"waiting", "approved", "denied", "cancelled", "expired"})

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS vault_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    schema_version INTEGER NOT NULL,
    kdf TEXT NOT NULL,
    kdf_params TEXT NOT NULL,
    salt BLOB NOT NULL,
    dek_nonce BLOB NOT NULL,
    wrapped_dek BLOB NOT NULL,
    is_default_passphrase INTEGER NOT NULL CHECK (is_default_passphrase IN (0, 1)),
    auto_lock_s INTEGER,
    revision INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS secrets (
    scope TEXT NOT NULL CHECK (scope IN ('provider', 'bot')),
    owner_bot_id TEXT NOT NULL,
    key_id TEXT NOT NULL,
    label TEXT NOT NULL,
    allowed_targets TEXT NOT NULL,
    nonce BLOB NOT NULL,
    ciphertext BLOB NOT NULL,
    ttl_mode TEXT NOT NULL CHECK (ttl_mode IN ('persistent', 'fixed', 'sliding')),
    ttl_seconds INTEGER,
    expires_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_used_at TEXT,
    PRIMARY KEY (scope, owner_bot_id, key_id)
);

CREATE TABLE IF NOT EXISTS secret_grants (
    owner_bot_id TEXT NOT NULL,
    key_id TEXT NOT NULL,
    grantee_bot_id TEXT NOT NULL CHECK (grantee_bot_id != owner_bot_id),
    allowed_targets TEXT NOT NULL,
    expires_at TEXT,
    granted_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (owner_bot_id, key_id, grantee_bot_id)
);

CREATE INDEX IF NOT EXISTS idx_secret_grants_grantee
    ON secret_grants (grantee_bot_id);

CREATE TABLE IF NOT EXISTS key_requests (
    request_id TEXT PRIMARY KEY,
    bot_id TEXT NOT NULL,
    key_id TEXT NOT NULL,
    label TEXT NOT NULL,
    reason TEXT NOT NULL,
    suggested_targets TEXT NOT NULL,
    origin_window TEXT NOT NULL,
    dm_window TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('waiting', 'fulfilled', 'denied', 'cancelled', 'expired')),
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_key_requests_bot_status
    ON key_requests (bot_id, status);

CREATE TABLE IF NOT EXISTS key_share_requests (
    request_id TEXT PRIMARY KEY,
    owner_bot_id TEXT NOT NULL,
    key_id TEXT NOT NULL,
    grantee_bot_id TEXT NOT NULL,
    proposed_targets TEXT NOT NULL,
    proposed_ttl_s INTEGER,
    reason TEXT NOT NULL,
    origin_window TEXT NOT NULL,
    dm_window TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('waiting', 'approved', 'denied', 'cancelled', 'expired')),
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_key_share_requests_owner_status
    ON key_share_requests (owner_bot_id, status);

CREATE TABLE IF NOT EXISTS secret_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor_bot_id TEXT NOT NULL,
    scope TEXT NOT NULL,
    owner_bot_id TEXT NOT NULL,
    key_id TEXT NOT NULL,
    action TEXT NOT NULL,
    target TEXT,
    ok INTEGER NOT NULL CHECK (ok IN (0, 1)),
    reason TEXT
);
"""


_SCHEMA_STATEMENTS: tuple[str, ...] = tuple(
    stmt.strip() for stmt in _SCHEMA_SQL.split(";") if stmt.strip()
)


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def parse_iso_utc(raw: str | None) -> datetime | None:
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


@dataclass(frozen=True)
class VaultMeta:
    schema_version: int
    kdf: str
    kdf_params: dict[str, int]
    salt: bytes
    dek_nonce: bytes
    wrapped_dek: bytes
    is_default_passphrase: bool
    auto_lock_s: int | None
    revision: int
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SecretRecord:
    scope: str
    owner_bot_id: str
    key_id: str
    label: str
    allowed_targets: tuple[str, ...]
    nonce: bytes
    ciphertext: bytes
    ttl_mode: str
    ttl_seconds: int | None
    expires_at: str | None
    created_at: str
    updated_at: str
    last_used_at: str | None


@dataclass(frozen=True)
class SecretGrant:
    owner_bot_id: str
    key_id: str
    grantee_bot_id: str
    allowed_targets: tuple[str, ...]
    expires_at: str | None
    granted_by: str
    created_at: str


@dataclass(frozen=True)
class KeyRequestRecord:
    request_id: str
    bot_id: str
    key_id: str
    label: str
    reason: str
    suggested_targets: tuple[str, ...]
    origin_window: str
    dm_window: str
    status: str
    created_at: str
    resolved_at: str | None


@dataclass(frozen=True)
class KeyShareRequestRecord:
    request_id: str
    owner_bot_id: str
    key_id: str
    grantee_bot_id: str
    proposed_targets: tuple[str, ...]
    proposed_ttl_s: int | None
    reason: str
    origin_window: str
    dm_window: str
    status: str
    created_at: str
    resolved_at: str | None


def _reject_symlink(path: Path) -> None:
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise VaultCorruptError(f"cannot stat vault file: {exc}") from exc
    if stat.S_ISLNK(st.st_mode):
        raise VaultCorruptError("symlinked vault file is forbidden")
    if not stat.S_ISREG(st.st_mode):
        raise VaultCorruptError("vault path must be a regular file")
    if st.st_nlink != 1:
        raise VaultCorruptError("hardlinked vault file is forbidden")


def _tighten_permissions(db_path: Path) -> None:
    for candidate in (
        db_path,
        db_path.with_name(db_path.name + "-wal"),
        db_path.with_name(db_path.name + "-shm"),
    ):
        try:
            if candidate.exists() and not candidate.is_symlink():
                candidate.chmod(0o600)
        except OSError:
            pass


def _decode_str_tuple(raw: str, field: str) -> tuple[str, ...]:
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise VaultCorruptError(f"corrupt {field} JSON") from exc
    if not isinstance(parsed, list) or any(not isinstance(item, str) for item in parsed):
        raise VaultCorruptError(f"corrupt {field} list")
    return tuple(parsed)


class VaultStore:
    """Low-level SQLite WAL store for ``<root>/secrets.db``."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)
        self._db_path = self._root / VAULT_FILENAME

    @property
    def root(self) -> Path:
        return self._root

    @property
    def path(self) -> Path:
        return self._db_path

    def exists(self) -> bool:
        return self._db_path.exists()

    def _check_paths(self) -> None:
        if self._root.exists() and self._root.is_symlink():
            raise VaultCorruptError("symlinked vault root is forbidden")
        for candidate in (
            self._db_path,
            self._db_path.with_name(self._db_path.name + "-wal"),
            self._db_path.with_name(self._db_path.name + "-shm"),
        ):
            _reject_symlink(candidate)

    def _connect(self, *, create: bool = True) -> sqlite3.Connection:
        self._check_paths()
        if create:
            self._root.mkdir(parents=True, exist_ok=True)
            if not self._db_path.exists():
                fd = os.open(self._db_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                os.close(fd)
        elif not self._db_path.exists():
            raise VaultCorruptError("vault database missing")
        try:
            conn = sqlite3.connect(
                str(self._db_path),
                timeout=10.0,
                isolation_level=None,
                check_same_thread=False,
            )
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = FULL")
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA busy_timeout = 5000")
            _tighten_permissions(self._db_path)
            return conn
        except sqlite3.DatabaseError as exc:
            raise VaultCorruptError(f"vault database corrupt or unreadable: {exc}") from exc

    @contextmanager
    def _read_conn(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect(create=False)
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def _write_txn(self, *, create: bool = True) -> Iterator[sqlite3.Connection]:
        conn = self._connect(create=create)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
                if conn.in_transaction:
                    conn.execute("COMMIT")
            except BaseException:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
            _tighten_permissions(self._db_path)
        except sqlite3.DatabaseError as exc:
            raise VaultError(f"vault write failed: {exc}") from exc
        finally:
            conn.close()

    def ensure_initialized(
        self,
        *,
        kdf: str,
        kdf_params: dict[str, int],
        salt: bytes,
        dek_nonce: bytes,
        wrapped_dek: bytes,
        is_default_passphrase: bool,
    ) -> VaultMeta:
        """Create schema and initial ``vault_meta`` row if absent; returns live meta."""
        now = utc_now_iso()
        with self._write_txn(create=True) as conn:
            for stmt in _SCHEMA_STATEMENTS:
                conn.execute(stmt)
            row = conn.execute("SELECT * FROM vault_meta WHERE id = 1").fetchone()
            if row is None:
                conn.execute(
                    """
                    INSERT INTO vault_meta (
                        id, schema_version, kdf, kdf_params, salt,
                        dek_nonce, wrapped_dek, is_default_passphrase,
                        auto_lock_s, revision, created_at, updated_at
                    ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, NULL, 1, ?, ?)
                    """,
                    (
                        SCHEMA_VERSION,
                        kdf,
                        json.dumps(kdf_params, sort_keys=True),
                        salt,
                        dek_nonce,
                        wrapped_dek,
                        1 if is_default_passphrase else 0,
                        now,
                        now,
                    ),
                )
                row = conn.execute("SELECT * FROM vault_meta WHERE id = 1").fetchone()
            assert row is not None
            return self._row_to_meta(row)

    def read_meta(self) -> VaultMeta | None:
        if not self._db_path.exists():
            return None
        with self._read_conn() as conn:
            try:
                row = conn.execute("SELECT * FROM vault_meta WHERE id = 1").fetchone()
            except sqlite3.OperationalError as exc:
                raise VaultCorruptError(f"vault schema invalid: {exc}") from exc
            if row is None:
                return None
            return self._row_to_meta(row)

    def _row_to_meta(self, row: sqlite3.Row) -> VaultMeta:
        version = row["schema_version"]
        if version != SCHEMA_VERSION:
            raise VaultCorruptError(f"unsupported vault schema version: {version}")
        try:
            kdf_params = json.loads(row["kdf_params"])
        except (TypeError, ValueError) as exc:
            raise VaultCorruptError("corrupt vault kdf_params") from exc
        return VaultMeta(
            schema_version=int(version),
            kdf=str(row["kdf"]),
            kdf_params=kdf_params,
            salt=bytes(row["salt"]),
            dek_nonce=bytes(row["dek_nonce"]),
            wrapped_dek=bytes(row["wrapped_dek"]),
            is_default_passphrase=bool(row["is_default_passphrase"]),
            auto_lock_s=row["auto_lock_s"],
            revision=int(row["revision"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _bump_revision(self, conn: sqlite3.Connection, now: str) -> int:
        conn.execute(
            "UPDATE vault_meta SET revision = revision + 1, updated_at = ? WHERE id = 1",
            (now,),
        )
        row = conn.execute("SELECT revision FROM vault_meta WHERE id = 1").fetchone()
        if row is None:
            raise VaultCorruptError("vault_meta missing")
        return int(row["revision"])

    def update_wrapped_dek(
        self,
        *,
        kdf: str,
        kdf_params: dict[str, int],
        salt: bytes,
        dek_nonce: bytes,
        wrapped_dek: bytes,
        is_default_passphrase: bool,
    ) -> VaultMeta:
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            conn.execute(
                """
                UPDATE vault_meta
                SET kdf = ?, kdf_params = ?, salt = ?, dek_nonce = ?,
                    wrapped_dek = ?, is_default_passphrase = ?,
                    revision = revision + 1, updated_at = ?
                WHERE id = 1
                """,
                (
                    kdf,
                    json.dumps(kdf_params, sort_keys=True),
                    salt,
                    dek_nonce,
                    wrapped_dek,
                    1 if is_default_passphrase else 0,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM vault_meta WHERE id = 1").fetchone()
            if row is None:
                raise VaultCorruptError("vault_meta missing")
            return self._row_to_meta(row)

    def update_auto_lock(self, auto_lock_s: int | None) -> VaultMeta:
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            conn.execute(
                """
                UPDATE vault_meta
                SET auto_lock_s = ?, revision = revision + 1, updated_at = ?
                WHERE id = 1
                """,
                (auto_lock_s, now),
            )
            row = conn.execute("SELECT * FROM vault_meta WHERE id = 1").fetchone()
            if row is None:
                raise VaultCorruptError("vault_meta missing")
            return self._row_to_meta(row)

    def destroy_files(self) -> None:
        self._check_paths()
        for candidate in (
            self._db_path,
            self._db_path.with_name(self._db_path.name + "-wal"),
            self._db_path.with_name(self._db_path.name + "-shm"),
        ):
            try:
                candidate.unlink(missing_ok=True)
            except OSError as exc:
                raise VaultError(f"cannot reset vault file: {exc}") from exc

    def _row_to_secret(self, row: sqlite3.Row) -> SecretRecord:
        return SecretRecord(
            scope=str(row["scope"]),
            owner_bot_id=str(row["owner_bot_id"]),
            key_id=str(row["key_id"]),
            label=str(row["label"]),
            allowed_targets=_decode_str_tuple(row["allowed_targets"], "allowed_targets"),
            nonce=bytes(row["nonce"]),
            ciphertext=bytes(row["ciphertext"]),
            ttl_mode=str(row["ttl_mode"]),
            ttl_seconds=row["ttl_seconds"],
            expires_at=row["expires_at"],
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
            last_used_at=row["last_used_at"],
        )

    def upsert_secret(
        self,
        *,
        scope: str,
        owner_bot_id: str,
        key_id: str,
        label: str,
        allowed_targets: tuple[str, ...],
        nonce: bytes,
        ciphertext: bytes,
        ttl_mode: str,
        ttl_seconds: int | None,
        expires_at: str | None,
    ) -> SecretRecord:
        now = utc_now_iso()
        targets_json = json.dumps(list(allowed_targets), ensure_ascii=False)
        with self._write_txn(create=False) as conn:
            conn.execute(
                """
                INSERT INTO secrets (
                    scope, owner_bot_id, key_id, label, allowed_targets,
                    nonce, ciphertext, ttl_mode, ttl_seconds, expires_at,
                    created_at, updated_at, last_used_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                ON CONFLICT(scope, owner_bot_id, key_id) DO UPDATE SET
                    label = excluded.label,
                    allowed_targets = excluded.allowed_targets,
                    nonce = excluded.nonce,
                    ciphertext = excluded.ciphertext,
                    ttl_mode = excluded.ttl_mode,
                    ttl_seconds = excluded.ttl_seconds,
                    expires_at = excluded.expires_at,
                    updated_at = excluded.updated_at
                """,
                (
                    scope,
                    owner_bot_id,
                    key_id,
                    label,
                    targets_json,
                    nonce,
                    ciphertext,
                    ttl_mode,
                    ttl_seconds,
                    expires_at,
                    now,
                    now,
                ),
            )
            self._bump_revision(conn, now)
            row = conn.execute(
                "SELECT * FROM secrets WHERE scope = ? AND owner_bot_id = ? AND key_id = ?",
                (scope, owner_bot_id, key_id),
            ).fetchone()
            assert row is not None
            return self._row_to_secret(row)

    def get_secret(self, scope: str, owner_bot_id: str, key_id: str) -> SecretRecord | None:
        if not self._db_path.exists():
            return None
        with self._read_conn() as conn:
            row = conn.execute(
                "SELECT * FROM secrets WHERE scope = ? AND owner_bot_id = ? AND key_id = ?",
                (scope, owner_bot_id, key_id),
            ).fetchone()
            return None if row is None else self._row_to_secret(row)

    def touch_secret_usage(
        self,
        scope: str,
        owner_bot_id: str,
        key_id: str,
        *,
        last_used_at: str,
        new_expires_at: str | None = None,
        update_expiry: bool = False,
    ) -> None:
        with self._write_txn(create=False) as conn:
            if update_expiry:
                conn.execute(
                    """
                    UPDATE secrets
                    SET last_used_at = ?, expires_at = ?
                    WHERE scope = ? AND owner_bot_id = ? AND key_id = ?
                    """,
                    (last_used_at, new_expires_at, scope, owner_bot_id, key_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE secrets
                    SET last_used_at = ?
                    WHERE scope = ? AND owner_bot_id = ? AND key_id = ?
                    """,
                    (last_used_at, scope, owner_bot_id, key_id),
                )

    def delete_secret(self, scope: str, owner_bot_id: str, key_id: str) -> tuple[bool, list[str]]:
        """Delete one secret and cascade-delete its share grants; returns ``(existed, grantees)``."""
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            grantees: list[str] = []
            if scope == "bot":
                rows = conn.execute(
                    """
                    SELECT grantee_bot_id FROM secret_grants
                    WHERE owner_bot_id = ? AND key_id = ?
                    """,
                    (owner_bot_id, key_id),
                ).fetchall()
                grantees = [str(r["grantee_bot_id"]) for r in rows]
                conn.execute(
                    "DELETE FROM secret_grants WHERE owner_bot_id = ? AND key_id = ?",
                    (owner_bot_id, key_id),
                )
                conn.execute(
                    """
                    UPDATE key_share_requests
                    SET status = 'cancelled', resolved_at = ?
                    WHERE owner_bot_id = ? AND key_id = ? AND status = 'waiting'
                    """,
                    (now, owner_bot_id, key_id),
                )
            cur = conn.execute(
                "DELETE FROM secrets WHERE scope = ? AND owner_bot_id = ? AND key_id = ?",
                (scope, owner_bot_id, key_id),
            )
            deleted = cur.rowcount > 0
            if deleted or grantees:
                self._bump_revision(conn, now)
            return deleted, grantees

    def delete_secret_row_only(self, scope: str, owner_bot_id: str, key_id: str) -> bool:
        """Delete only the encrypted row from ``secrets`` while keeping active ``secret_grants``."""
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            cur = conn.execute(
                "DELETE FROM secrets WHERE scope = ? AND owner_bot_id = ? AND key_id = ?",
                (scope, owner_bot_id, key_id),
            )
            deleted = cur.rowcount > 0
            if deleted:
                self._bump_revision(conn, now)
            return deleted

    def delete_grants_for_key(self, owner_bot_id: str, key_id: str) -> list[str]:
        """Delete every share grant and cancel waiting share requests for one key."""
        if not self._db_path.exists():
            return []
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            rows = conn.execute(
                """
                SELECT grantee_bot_id FROM secret_grants
                WHERE owner_bot_id = ? AND key_id = ?
                """,
                (owner_bot_id, key_id),
            ).fetchall()
            grantees = [str(r["grantee_bot_id"]) for r in rows]
            conn.execute(
                "DELETE FROM secret_grants WHERE owner_bot_id = ? AND key_id = ?",
                (owner_bot_id, key_id),
            )
            cur = conn.execute(
                """
                UPDATE key_share_requests
                SET status = 'cancelled', resolved_at = ?
                WHERE owner_bot_id = ? AND key_id = ? AND status = 'waiting'
                """,
                (now, owner_bot_id, key_id),
            )
            if grantees or cur.rowcount > 0:
                self._bump_revision(conn, now)
            return grantees

    def prune_orphan_grants(
        self, live_ram_keys: set[tuple[str, str]]
    ) -> list[tuple[str, str, str]]:
        """Remove grants whose backing key exists in neither ``secrets`` nor ``live_ram_keys``."""
        if not self._db_path.exists():
            return []
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            stored_keys = {
                (str(r["owner_bot_id"]), str(r["key_id"]))
                for r in conn.execute(
                    "SELECT owner_bot_id, key_id FROM secrets WHERE scope = 'bot'"
                ).fetchall()
            }
            live = stored_keys | set(live_ram_keys)
            orphan_grants: list[tuple[str, str, str]] = []
            for row in conn.execute(
                "SELECT owner_bot_id, key_id, grantee_bot_id FROM secret_grants"
            ).fetchall():
                pair = (str(row["owner_bot_id"]), str(row["key_id"]))
                if pair not in live:
                    orphan_grants.append((pair[0], pair[1], str(row["grantee_bot_id"])))
            for owner, kid, grantee in orphan_grants:
                conn.execute(
                    """
                    DELETE FROM secret_grants
                    WHERE owner_bot_id = ? AND key_id = ? AND grantee_bot_id = ?
                    """,
                    (owner, kid, grantee),
                )
            cancelled = 0
            for row in conn.execute(
                "SELECT request_id, owner_bot_id, key_id FROM key_share_requests WHERE status = 'waiting'"
            ).fetchall():
                pair = (str(row["owner_bot_id"]), str(row["key_id"]))
                if pair not in live:
                    conn.execute(
                        "UPDATE key_share_requests SET status = 'cancelled', resolved_at = ? WHERE request_id = ?",
                        (now, str(row["request_id"])),
                    )
                    cancelled += 1
            if orphan_grants or cancelled:
                self._bump_revision(conn, now)
            return orphan_grants

    def list_secrets(
        self, *, scope: str | None = None, owner_bot_id: str | None = None
    ) -> list[SecretRecord]:
        if not self._db_path.exists():
            return []
        clauses: list[str] = []
        params: list[object] = []
        if scope is not None:
            clauses.append("scope = ?")
            params.append(scope)
        if owner_bot_id is not None:
            clauses.append("owner_bot_id = ?")
            params.append(owner_bot_id)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._read_conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM secrets{where} ORDER BY owner_bot_id, key_id",
                params,
            ).fetchall()
            return [self._row_to_secret(row) for row in rows]

    def _row_to_grant(self, row: sqlite3.Row) -> SecretGrant:
        return SecretGrant(
            owner_bot_id=str(row["owner_bot_id"]),
            key_id=str(row["key_id"]),
            grantee_bot_id=str(row["grantee_bot_id"]),
            allowed_targets=_decode_str_tuple(row["allowed_targets"], "allowed_targets"),
            expires_at=row["expires_at"],
            granted_by=str(row["granted_by"]),
            created_at=str(row["created_at"]),
        )

    def upsert_grant(
        self,
        *,
        owner_bot_id: str,
        key_id: str,
        grantee_bot_id: str,
        allowed_targets: tuple[str, ...],
        expires_at: str | None,
        granted_by: str,
    ) -> SecretGrant:
        now = utc_now_iso()
        targets_json = json.dumps(list(allowed_targets), ensure_ascii=False)
        with self._write_txn(create=False) as conn:
            conn.execute(
                """
                INSERT INTO secret_grants (
                    owner_bot_id, key_id, grantee_bot_id, allowed_targets,
                    expires_at, granted_by, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(owner_bot_id, key_id, grantee_bot_id) DO UPDATE SET
                    allowed_targets = excluded.allowed_targets,
                    expires_at = excluded.expires_at,
                    granted_by = excluded.granted_by,
                    created_at = excluded.created_at
                """,
                (
                    owner_bot_id,
                    key_id,
                    grantee_bot_id,
                    targets_json,
                    expires_at,
                    granted_by,
                    now,
                ),
            )
            self._bump_revision(conn, now)
            row = conn.execute(
                """
                SELECT * FROM secret_grants
                WHERE owner_bot_id = ? AND key_id = ? AND grantee_bot_id = ?
                """,
                (owner_bot_id, key_id, grantee_bot_id),
            ).fetchone()
            assert row is not None
            return self._row_to_grant(row)

    def get_grant(
        self, owner_bot_id: str, key_id: str, grantee_bot_id: str
    ) -> SecretGrant | None:
        if not self._db_path.exists():
            return None
        with self._read_conn() as conn:
            row = conn.execute(
                """
                SELECT * FROM secret_grants
                WHERE owner_bot_id = ? AND key_id = ? AND grantee_bot_id = ?
                """,
                (owner_bot_id, key_id, grantee_bot_id),
            ).fetchone()
            return None if row is None else self._row_to_grant(row)

    def delete_grant(self, owner_bot_id: str, key_id: str, grantee_bot_id: str) -> bool:
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            cur = conn.execute(
                """
                DELETE FROM secret_grants
                WHERE owner_bot_id = ? AND key_id = ? AND grantee_bot_id = ?
                """,
                (owner_bot_id, key_id, grantee_bot_id),
            )
            if cur.rowcount > 0:
                self._bump_revision(conn, now)
                return True
            return False

    def list_grants_for_owner(
        self, owner_bot_id: str, key_id: str | None = None
    ) -> list[SecretGrant]:
        if not self._db_path.exists():
            return []
        with self._read_conn() as conn:
            if key_id is not None:
                rows = conn.execute(
                    """
                    SELECT * FROM secret_grants
                    WHERE owner_bot_id = ? AND key_id = ?
                    ORDER BY grantee_bot_id
                    """,
                    (owner_bot_id, key_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM secret_grants
                    WHERE owner_bot_id = ?
                    ORDER BY key_id, grantee_bot_id
                    """,
                    (owner_bot_id,),
                ).fetchall()
            return [self._row_to_grant(row) for row in rows]

    def list_grants_for_grantee(self, grantee_bot_id: str) -> list[SecretGrant]:
        if not self._db_path.exists():
            return []
        with self._read_conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM secret_grants
                WHERE grantee_bot_id = ?
                ORDER BY owner_bot_id, key_id
                """,
                (grantee_bot_id,),
            ).fetchall()
            return [self._row_to_grant(row) for row in rows]

    def list_all_grants(self) -> list[SecretGrant]:
        if not self._db_path.exists():
            return []
        with self._read_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM secret_grants ORDER BY owner_bot_id, key_id, grantee_bot_id"
            ).fetchall()
            return [self._row_to_grant(row) for row in rows]

    def purge_bot(self, bot_id: str) -> tuple[list[str], list[tuple[str, str]]]:
        """Delete all secrets owned by ``bot_id`` and all grants involving it.

        Returns ``(deleted_key_ids, affected_grantees_owner_keys)`` so callers
        can terminate dependent MCP processes.
        """
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            owned = [
                str(r["key_id"])
                for r in conn.execute(
                    "SELECT key_id FROM secrets WHERE scope = 'bot' AND owner_bot_id = ?",
                    (bot_id,),
                ).fetchall()
            ]
            affected_grantees = [
                (str(r["grantee_bot_id"]), f"{bot_id}/{r['key_id']}")
                for r in conn.execute(
                    "SELECT grantee_bot_id, key_id FROM secret_grants WHERE owner_bot_id = ?",
                    (bot_id,),
                ).fetchall()
            ]
            conn.execute(
                "DELETE FROM secrets WHERE scope = 'bot' AND owner_bot_id = ?",
                (bot_id,),
            )
            conn.execute(
                "DELETE FROM secret_grants WHERE owner_bot_id = ? OR grantee_bot_id = ?",
                (bot_id, bot_id),
            )
            conn.execute(
                """
                UPDATE key_requests
                SET status = 'cancelled', resolved_at = ?
                WHERE bot_id = ? AND status = 'waiting'
                """,
                (now, bot_id),
            )
            conn.execute(
                """
                UPDATE key_share_requests
                SET status = 'cancelled', resolved_at = ?
                WHERE (owner_bot_id = ? OR grantee_bot_id = ?) AND status = 'waiting'
                """,
                (now, bot_id, bot_id),
            )
            self._bump_revision(conn, now)
            return owned, affected_grantees

    def _row_to_key_request(self, row: sqlite3.Row) -> KeyRequestRecord:
        return KeyRequestRecord(
            request_id=str(row["request_id"]),
            bot_id=str(row["bot_id"]),
            key_id=str(row["key_id"]),
            label=str(row["label"]),
            reason=str(row["reason"]),
            suggested_targets=_decode_str_tuple(row["suggested_targets"], "suggested_targets"),
            origin_window=str(row["origin_window"]),
            dm_window=str(row["dm_window"]),
            status=str(row["status"]),
            created_at=str(row["created_at"]),
            resolved_at=row["resolved_at"],
        )

    def create_key_request(
        self,
        *,
        request_id: str,
        bot_id: str,
        key_id: str,
        label: str,
        reason: str,
        suggested_targets: tuple[str, ...],
        origin_window: str,
        dm_window: str,
    ) -> KeyRequestRecord:
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            conn.execute(
                """
                INSERT INTO key_requests (
                    request_id, bot_id, key_id, label, reason,
                    suggested_targets, origin_window, dm_window,
                    status, created_at, resolved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'waiting', ?, NULL)
                """,
                (
                    request_id,
                    bot_id,
                    key_id,
                    label,
                    reason,
                    json.dumps(list(suggested_targets), ensure_ascii=False),
                    origin_window,
                    dm_window,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM key_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            assert row is not None
            return self._row_to_key_request(row)

    def get_key_request(self, request_id: str) -> KeyRequestRecord | None:
        if not self._db_path.exists():
            return None
        with self._read_conn() as conn:
            row = conn.execute(
                "SELECT * FROM key_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            return None if row is None else self._row_to_key_request(row)

    def list_key_requests(
        self, bot_id: str, *, status: str | None = "waiting"
    ) -> list[KeyRequestRecord]:
        if not self._db_path.exists():
            return []
        with self._read_conn() as conn:
            if status is not None:
                rows = conn.execute(
                    """
                    SELECT * FROM key_requests
                    WHERE bot_id = ? AND status = ?
                    ORDER BY created_at DESC
                    """,
                    (bot_id, status),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM key_requests WHERE bot_id = ? ORDER BY created_at DESC",
                    (bot_id,),
                ).fetchall()
            return [self._row_to_key_request(row) for row in rows]

    def resolve_key_request(self, request_id: str, status: str) -> KeyRequestRecord | None:
        if status not in REQUEST_STATUSES or status == "waiting":
            raise VaultError(f"invalid terminal request status: {status!r}")
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            cur = conn.execute(
                """
                UPDATE key_requests
                SET status = ?, resolved_at = ?
                WHERE request_id = ? AND status = 'waiting'
                """,
                (status, now, request_id),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM key_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            return None if row is None else self._row_to_key_request(row)

    def _row_to_share_request(self, row: sqlite3.Row) -> KeyShareRequestRecord:
        return KeyShareRequestRecord(
            request_id=str(row["request_id"]),
            owner_bot_id=str(row["owner_bot_id"]),
            key_id=str(row["key_id"]),
            grantee_bot_id=str(row["grantee_bot_id"]),
            proposed_targets=_decode_str_tuple(row["proposed_targets"], "proposed_targets"),
            proposed_ttl_s=row["proposed_ttl_s"],
            reason=str(row["reason"]),
            origin_window=str(row["origin_window"]),
            dm_window=str(row["dm_window"]),
            status=str(row["status"]),
            created_at=str(row["created_at"]),
            resolved_at=row["resolved_at"],
        )

    def create_share_request(
        self,
        *,
        request_id: str,
        owner_bot_id: str,
        key_id: str,
        grantee_bot_id: str,
        proposed_targets: tuple[str, ...],
        proposed_ttl_s: int | None,
        reason: str,
        origin_window: str,
        dm_window: str,
    ) -> KeyShareRequestRecord:
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            conn.execute(
                """
                INSERT INTO key_share_requests (
                    request_id, owner_bot_id, key_id, grantee_bot_id,
                    proposed_targets, proposed_ttl_s, reason,
                    origin_window, dm_window, status, created_at, resolved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'waiting', ?, NULL)
                """,
                (
                    request_id,
                    owner_bot_id,
                    key_id,
                    grantee_bot_id,
                    json.dumps(list(proposed_targets), ensure_ascii=False),
                    proposed_ttl_s,
                    reason,
                    origin_window,
                    dm_window,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM key_share_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            assert row is not None
            return self._row_to_share_request(row)

    def get_share_request(self, request_id: str) -> KeyShareRequestRecord | None:
        if not self._db_path.exists():
            return None
        with self._read_conn() as conn:
            row = conn.execute(
                "SELECT * FROM key_share_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            return None if row is None else self._row_to_share_request(row)

    def list_share_requests(
        self, owner_bot_id: str, *, status: str | None = "waiting"
    ) -> list[KeyShareRequestRecord]:
        if not self._db_path.exists():
            return []
        with self._read_conn() as conn:
            if status is not None:
                rows = conn.execute(
                    """
                    SELECT * FROM key_share_requests
                    WHERE owner_bot_id = ? AND status = ?
                    ORDER BY created_at DESC
                    """,
                    (owner_bot_id, status),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM key_share_requests
                    WHERE owner_bot_id = ?
                    ORDER BY created_at DESC
                    """,
                    (owner_bot_id,),
                ).fetchall()
            return [self._row_to_share_request(row) for row in rows]

    def resolve_share_request(
        self, request_id: str, status: str
    ) -> KeyShareRequestRecord | None:
        if status not in SHARE_STATUSES or status == "waiting":
            raise VaultError(f"invalid terminal share request status: {status!r}")
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            cur = conn.execute(
                """
                UPDATE key_share_requests
                SET status = ?, resolved_at = ?
                WHERE request_id = ? AND status = 'waiting'
                """,
                (status, now, request_id),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM key_share_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            return None if row is None else self._row_to_share_request(row)

    def append_audit(
        self,
        *,
        actor_bot_id: str,
        scope: str,
        owner_bot_id: str,
        key_id: str,
        action: str,
        target: str | None,
        ok: bool,
        reason: str | None = None,
    ) -> None:
        now = utc_now_iso()
        with self._write_txn(create=False) as conn:
            conn.execute(
                """
                INSERT INTO secret_audit (
                    ts, actor_bot_id, scope, owner_bot_id, key_id,
                    action, target, ok, reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    actor_bot_id,
                    scope,
                    owner_bot_id,
                    key_id,
                    action,
                    target,
                    1 if ok else 0,
                    reason,
                ),
            )

    def list_audit(self, limit: int = 100) -> list[dict[str, object]]:
        if not self._db_path.exists():
            return []
        bounded = max(1, min(int(limit), 500))
        with self._read_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM secret_audit ORDER BY id DESC LIMIT ?",
                (bounded,),
            ).fetchall()
            return [
                {
                    "id": int(r["id"]),
                    "ts": str(r["ts"]),
                    "actor_bot_id": str(r["actor_bot_id"]),
                    "scope": str(r["scope"]),
                    "owner_bot_id": str(r["owner_bot_id"]),
                    "key_id": str(r["key_id"]),
                    "action": str(r["action"]),
                    "target": r["target"],
                    "ok": bool(r["ok"]),
                    "reason": r["reason"],
                }
                for r in rows
            ]

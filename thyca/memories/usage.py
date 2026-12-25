"""I/O for leaf get/search counters. No FK to chunks."""
from __future__ import annotations

import sqlite3
import threading
from collections.abc import Callable
from functools import wraps
from pathlib import Path

_TABLES = {
    "leaf_gets": ("get_count", "last_get_at"),
    "leaf_searches": ("search_count", "last_search_at"),
}
OUTSIDE_SQL = "(path < ? OR path >= ?)"


def outside(folder: Path) -> tuple[str, str]:
    """Values for ``OUTSIDE_SQL``: files of ``folder`` sort from ``folder/`` up to ``folder0``."""
    return f"{folder}/", f"{folder}0"


def is_lock_error(exc: sqlite3.OperationalError) -> bool:
    """True for lock/busy contention (cross-process), not for SQL bugs."""
    msg = str(exc).lower()
    return "locked" in msg or "busy" in msg


def guarded(fn):
    """Serialize one shared-connection op; surface lock errors as the store error.

    ArchiveStore and LeafUsage share a single ``check_same_thread=False``
    connection, so every statement runs under the same lock — without it two
    threads BEGIN at once and SQLite reports "cannot start a transaction
    within a transaction". Lock/busy failures become the injected store error
    (ArchiveError); anything else propagates untouched.
    """

    @wraps(fn)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            try:
                return fn(self, *args, **kwargs)
            except sqlite3.OperationalError as exc:
                if self._error_cls is not None and is_lock_error(exc):
                    raise self._error_cls(f"archive database is locked: {exc}") from exc
                raise

    return wrapper


class LeafUsage:
    def __init__(
        self,
        db: sqlite3.Connection,
        folder: Path,
        lock: threading.RLock | None = None,
        error_cls: Callable[[str], Exception] | None = None,
    ) -> None:
        self._db = db
        self._outside = outside(folder)
        self._lock = lock if lock is not None else threading.RLock()
        self._error_cls = error_cls

    @guarded
    def get_map(self) -> dict[str, tuple[int, str]]:
        return self._map("leaf_gets")

    @guarded
    def search_map(self) -> dict[str, tuple[int, str]]:
        return self._map("leaf_searches")

    @guarded
    def record_gets(self, chunk_ids: list[str], memory_id: str, now: str) -> None:
        self._record("leaf_gets", chunk_ids, memory_id, now)

    @guarded
    def record_searches(self, chunk_ids: list[str], memory_id: str, now: str) -> None:
        self._record("leaf_searches", chunk_ids, memory_id, now)

    @guarded
    def record_searches_batch(self, by_session: dict[str, list[str]], now: str) -> None:
        pairs = [
            (chunk_id, memory_id)
            for memory_id, chunk_ids in by_session.items()
            for chunk_id in chunk_ids
        ]
        self._record_pairs("leaf_searches", pairs, now)

    @guarded
    def keep_gets(self, chunk_ids: set[str]) -> None:
        self._keep("leaf_gets", chunk_ids)

    @guarded
    def keep_searches(self, chunk_ids: set[str]) -> None:
        self._keep("leaf_searches", chunk_ids)

    def _delete_ids(self, chunk_ids: list[str]) -> None:
        """Raw usage deletes for the caller's transaction (no BEGIN/COMMIT)."""
        rows = [(chunk_id,) for chunk_id in chunk_ids]
        for table in _TABLES:
            self._db.executemany(f"DELETE FROM {table} WHERE chunk_id = ?", rows)

    def _move_ids(self, moves: list[tuple[str, str, str]]) -> None:
        """Raw ``(chunk_id, memory_id, old chunk_id)`` moves for the caller's transaction.

        Counts that meet under one id are counts of one leaf, so they add up."""
        for table, (count_col, time_col) in _TABLES.items():
            self._db.executemany(
                f"INSERT INTO {table}(chunk_id, memory_id, {count_col}, {time_col}) "
                f"SELECT ?, ?, {count_col}, {time_col} FROM {table} WHERE chunk_id = ? "
                f"ON CONFLICT(chunk_id) DO UPDATE SET "
                f"{count_col} = {count_col} + excluded.{count_col}, "
                f"{time_col} = max({time_col}, excluded.{time_col})",
                moves,
            )
        self._delete_ids([old for _chunk_id, _memory_id, old in moves])

    def _map(self, table: str) -> dict[str, tuple[int, str]]:
        count_col, time_col = _TABLES[table]
        return {
            str(row["chunk_id"]): (int(row[count_col]), str(row[time_col]))
            for row in self._db.execute(
                f"SELECT chunk_id, {count_col}, {time_col} FROM {table}"
            )
        }

    def _record(self, table: str, chunk_ids: list[str], memory_id: str, now: str) -> None:
        if not chunk_ids:
            return
        self._record_pairs(table, [(chunk_id, memory_id) for chunk_id in chunk_ids], now)

    def _record_pairs(self, table: str, pairs: list[tuple[str, str]], now: str) -> None:
        if not pairs:
            return
        count_col, time_col = _TABLES[table]
        sql = (
            f"INSERT INTO {table}(chunk_id, memory_id, {count_col}, {time_col}) "
            f"VALUES (?, ?, 1, ?) "
            f"ON CONFLICT(chunk_id) DO UPDATE SET "
            f"{count_col} = {count_col} + 1, "
            f"{time_col} = excluded.{time_col}, "
            f"memory_id = excluded.memory_id"
        )
        self._db.execute("BEGIN IMMEDIATE")
        try:
            self._db.executemany(sql, [(cid, mid, now) for cid, mid in pairs])
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise

    def _keep(self, table: str, chunk_ids: set[str]) -> None:
        """Drop counters of leaves not in ``chunk_ids``.

        Not while another process has the index under another path of the folder:
        the caller then knows headings without an id by other ids."""
        if table not in _TABLES:
            raise ValueError(f"unknown usage table {table!r}")
        self._db.execute("BEGIN IMMEDIATE")
        try:
            elsewhere = self._db.execute(
                f"SELECT 1 FROM source_files WHERE {OUTSIDE_SQL}", self._outside
            ).fetchone()
            if elsewhere is None and not chunk_ids:
                self._db.execute(f"DELETE FROM {table}")
            elif elsewhere is None:
                self._db.execute("DROP TABLE IF EXISTS temp.keep_ids")
                self._db.execute("CREATE TEMP TABLE keep_ids(chunk_id TEXT PRIMARY KEY)")
                self._db.executemany(
                    "INSERT INTO keep_ids(chunk_id) VALUES (?)",
                    [(chunk_id,) for chunk_id in chunk_ids],
                )
                self._db.execute(
                    f"DELETE FROM {table} WHERE chunk_id NOT IN (SELECT chunk_id FROM keep_ids)"
                )
                self._db.execute("DROP TABLE keep_ids")
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise

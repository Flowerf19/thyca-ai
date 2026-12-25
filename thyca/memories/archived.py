"""Archived lexical memory orchestration: chunking, reindex, lexical search.

SQLite I/O lives in ``archive_store.py``; this module keeps the orchestration
and re-exports the store vocabulary so existing imports stay stable.
"""
from __future__ import annotations

from dataclasses import replace as _replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from thyca.configs import DEFAULT_TIMELINE_TIMEZONE
from thyca.memories.archive_store import (
    CANDIDATE_CAP,  # noqa: F401 -- reason: re-exported
    DATE_RE,
    GET_MEMORY_CAP,
    SCHEMA_VERSION,  # noqa: F401 -- reason: re-exported
    ArchiveError,
    ArchiveStore,
    Hit,
    SearchResult,  # noqa: F401 -- reason: re-exported
    hit_from_row,
)
from thyca.memories.chunk import Chunk, Chunker
from thyca.memories.heading import day, format_ts, read_text_file

PROFILE_FILES = ("SOUL.md", "USER.md", "IDENTITY.md")


class ArchivedMemory:
    """Orchestrate chunking, reindex, and lexical search."""

    def __init__(
        self,
        thyca_dir: Path | None = None,
        timezone_name: str | None = None,
        store: ArchiveStore | None = None,
        chunker: Chunker | None = None,
    ) -> None:
        self.thyca_dir = Path(thyca_dir or Path.home() / ".thyca")
        self.timezone_name = timezone_name or DEFAULT_TIMELINE_TIMEZONE
        db_path = self.thyca_dir / "memory.sqlite"
        self.store = store or ArchiveStore(db_path)
        self.chunker = chunker or Chunker()

    def zone(self) -> ZoneInfo:
        try:
            return ZoneInfo(self.timezone_name)
        except (ZoneInfoNotFoundError, ValueError, KeyError):
            return ZoneInfo(DEFAULT_TIMELINE_TIMEZONE)

    def day(self, now: datetime | None = None) -> str:
        return day(now, self.zone())

    def lookup_memory_id(self, chunk_id: str, now: datetime | None = None) -> str:
        now_ts = format_ts(now)
        row = self.store.get_chunk(chunk_id, now_ts)
        if row is None:
            raise self._chunk_miss_error(chunk_id, now_ts)
        return str(row["memory_id"])

    def reindex(self, now: datetime | None = None) -> None:
        """Match the index to the files of the folder, wherever the folder is now."""
        today = self.day(now)
        sources = self._sources()
        here = {str(path) for path, _kind, _day in sources}
        elsewhere = [Path(path) for path in self.store.list_paths() if path not in here]
        by_name = {path.name: path for path, _kind, _day in sources} if elsewhere else {}
        moved: dict[Path, Path] = {}
        for indexed in elsewhere:
            if indexed.name in by_name:
                moved[indexed] = by_name[indexed.name]
            else:
                self.store.drop_source(str(indexed))
        if moved:
            self._follow_folder(moved, sources)
        for path, kind, timeline_day in sources:
            self._reindex_file(path, kind, timeline_day, today)

    def fts_hits(
        self,
        query: str,
        timeline_day: str | None,
        now: datetime | None,
        limit: int,
        *,
        project: str | None = None,
        chat_session: str | None = None,
        reader: str | None = None,
        task: str | None = None,
        kind: str | None = None,
        status: str | None = None,
    ) -> list[Hit]:
        return self.store.fts_search(
            query, timeline_day, limit, format_ts(now),
            project=project, chat_session=chat_session, reader=reader,
            task=task, kind=kind, status=status,
        )

    def fts_memory_hits(
        self,
        query: str,
        timeline_day: str | None,
        now: datetime | None,
        limit: int,
        *,
        project: str | None = None,
        chat_session: str | None = None,
        reader: str | None = None,
        task: str | None = None,
        kind: str | None = None,
        status: str | None = None,
    ) -> tuple[list[Hit], int, bool]:
        """One FTS5-fused hit per distinct memory_id plus sibling/cap counts."""
        return self.store.fts_search_memories(
            query, timeline_day, limit, format_ts(now),
            project=project, chat_session=chat_session, reader=reader,
            task=task, kind=kind, status=status,
        )

    def trigram_hits(
        self,
        query: str,
        timeline_day: str | None,
        now: datetime | None,
        limit: int,
        *,
        project: str | None = None,
        chat_session: str | None = None,
        reader: str | None = None,
        task: str | None = None,
        kind: str | None = None,
        status: str | None = None,
    ) -> list[Hit]:
        return self.store.trigram_search(
            self.chunker.normalize(query), timeline_day, limit, format_ts(now),
            project=project, chat_session=chat_session, reader=reader,
            task=task, kind=kind, status=status,
        )

    def recent_hits(self, limit: int, now: datetime | None = None, *, reader: str | None = None) -> list[Hit]:
        return [
            hit_from_row(row, "recent", snippet=row["text_raw"][:250])
            for row in self.store.recent_rows(limit, format_ts(now), reader=reader)
        ]

    def with_counts(self, hits: list[Hit], now: datetime | None = None) -> list[Hit]:

        if not hits:
            return []
        now_ts = format_ts(now)
        counts = self.store.memory_leaf_counts([hit.memory_id for hit in hits], now_ts)
        return [
            _replace(
                hit,
                memory_leaf_count=(count := counts.get(hit.memory_id, 0)),
                has_more=count > 1,
            )
            for hit in hits
        ]

    def get(
        self,
        *,
        chunk_id: str | None = None,
        memory_id: str | None = None,
        now: datetime | None = None,
    ) -> str:
        selectors = [item for item in (chunk_id, memory_id) if item]
        if len(selectors) != 1:
            raise ArchiveError("exactly one of chunk_id, memory_id is required")
        now = format_ts(now)
        if chunk_id:
            row = self.store.get_chunk(chunk_id, now)
            if row is None:
                raise self._chunk_miss_error(chunk_id, now)
            return row["text_raw"]
        rows = self.store.get_memory(memory_id or "", now)
        if not rows:
            raise self._memory_miss_error(memory_id or "", now)
        heading = rows[0]["heading_raw"]
        body = [row["text_raw"] for row in rows[:GET_MEMORY_CAP]]
        text = "\n".join([heading, *body] if heading else body)
        if len(rows) > GET_MEMORY_CAP:
            text += f"\n<!-- more:{len(rows) - GET_MEMORY_CAP} -->"
        return text

    def profile_changed(self) -> bool:
        """True when a file of the shared profile is no longer what the index holds."""
        for name in PROFILE_FILES:
            path = self.thyca_dir / name
            stat = path.stat() if path.is_file() and not path.is_symlink() else None
            if self.store.source_stat(str(path)) != (stat and (stat.st_mtime_ns, stat.st_size)):
                return True
        return False

    def _sources(self) -> list[tuple[Path, str, str | None]]:
        """Files the index covers, as ``(path, source_kind, timeline_day)``."""
        sources: list[tuple[Path, str, str | None]] = [
            (self.thyca_dir / name, "canonical", None)
            for name in PROFILE_FILES
        ]
        sources.extend(
            (path, "daily", path.stem)
            for path in sorted((self.thyca_dir / "memory").glob("????-??-??.md"))
            if DATE_RE.fullmatch(path.stem)
        )
        return [source for source in sources if source[0].is_file() and not source[0].is_symlink()]

    def _follow_folder(
        self, moved: dict[Path, Path], sources: list[tuple[Path, str, str | None]]
    ) -> None:
        """Move sources indexed under an old folder path to where the folder is now.

        A heading without an id is known by a hash of its full path, so its
        leaves and usage counters also change id. Today's file has counters but
        is not indexed yet, so every file is read, not only the moved ones."""
        folders = {
            path.parent.parent if DATE_RE.fullmatch(path.stem) else path.parent for path in moved
        }
        renamed: dict[str, Chunk] = {}
        for path, kind, timeline_day in sources:
            text = self._read(path)
            if text is None:
                continue
            leaves = self.chunker.chunk_markdown(
                path, text, source_kind=kind, timeline_day=timeline_day
            )
            current = {leaf.chunk_id for leaf in leaves}
            for folder in folders:
                before = self.chunker.chunk_markdown(
                    folder / path.relative_to(self.thyca_dir),
                    text,
                    source_kind=kind,
                    timeline_day=timeline_day,
                )
                renamed.update(
                    (old.chunk_id, leaf)
                    for old, leaf in zip(before, leaves, strict=True)
                    if old.chunk_id not in current
                )
        self.store.move_sources({str(old): str(new) for old, new in moved.items()}, renamed)

    @staticmethod
    def _read(path: Path) -> str | None:
        try:
            return read_text_file(path)
        except UnicodeDecodeError as exc:
            raise ArchiveError(f"memory file is not valid UTF-8: {path}") from exc
        except FileNotFoundError:
            return None

    def _reindex_file(self, path: Path, kind: str, day: str | None, today: str) -> None:
        if kind == "daily" and day is not None and day >= today:
            self.store.drop_source(str(path))
            return
        if not path.is_file() or path.is_symlink():
            self.store.drop_source(str(path))
            return
        stat = path.stat()
        prev = self.store.source_stat(str(path))
        if prev == (stat.st_mtime_ns, stat.st_size):
            return
        text = self._read(path)
        if text is None:
            self.store.drop_source(str(path))
            return
        chunks = self.chunker.chunk_markdown(path, text, source_kind=kind, timeline_day=day)
        self.store.replace_source(str(path), kind, day, stat.st_mtime_ns, stat.st_size, chunks)

    def _chunk_miss_error(self, chunk_id: str, now: str) -> ArchiveError:
        row = self.store.get_chunk_any(chunk_id)
        if row is None:
            return ArchiveError(f"chunk not found: {chunk_id}")
        reason = _invisible_reason(row, now)
        if reason is None:
            return ArchiveError(f"chunk not found: {chunk_id}")
        return ArchiveError(f"chunk {reason}: {chunk_id}")

    def _memory_miss_error(self, memory_id: str, now: str) -> ArchiveError:
        rows = self.store.get_memory_any(memory_id)
        if not rows:
            return ArchiveError(f"memory not found: {memory_id}")
        reasons = {_invisible_reason(row, now) for row in rows} - {None}
        if "forgotten" in reasons:
            return ArchiveError(f"memory forgotten: {memory_id}")
        if "expired" in reasons:
            return ArchiveError(f"memory expired: {memory_id}")
        return ArchiveError(f"memory not found: {memory_id}")


NO_FALLBACK_PREFIXES = (
    "chunk expired:",
    "chunk forgotten:",
    "memory expired:",
    "memory forgotten:",
)


def _invisible_reason(row, now: str) -> str | None:
    if row["forgotten_at"] is not None:
        return "forgotten"
    expires_at = row["expires_at"]
    if expires_at is not None and expires_at <= now:
        return "expired"
    return None


def dedup_siblings(hits: list[Hit]) -> list[Hit]:
    seen: set[str] = set()
    out: list[Hit] = []
    for hit in hits:
        if hit.memory_id in seen:
            continue
        seen.add(hit.memory_id)
        out.append(hit)
    return out

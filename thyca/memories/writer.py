"""Markdown mutations for memory headings. No search/index."""
from __future__ import annotations

import os
import re
import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import ClassVar

from thyca.configs import atomic_write_text
from thyca.memories.archive_store import ArchiveError
from thyca.memories.heading import (
    TTL_DAYS,
    HeadingMeta,
    is_expired,
    is_visible,
    iter_session_blocks,
    lifetime_ts,
    render_heading,
    validate_task_meta,
)

_TASK_UPDATED_LINE_RE = re.compile(r"^\s*-\s*updated:\s*(\d{4}-\d{2}-\d{2})\s*$")


class MemoryWriter:
    _locks: ClassVar[dict[str, threading.RLock]] = {}
    _guard = threading.Lock()
    _mutation_lock = threading.RLock()

    def __init__(self, thyca_dir: Path) -> None:
        self.thyca_dir = thyca_dir

    def lock_for(self, path: Path) -> threading.RLock:
        key = str(path.resolve())
        with MemoryWriter._guard:
            return MemoryWriter._locks.setdefault(key, threading.RLock())

    def mutation_lock(self) -> threading.RLock:
        return MemoryWriter._mutation_lock

    def locate(self, memory_id: str) -> tuple[Path, str]:
        if memory_id.startswith("canonical#"):
            raise ArchiveError("cannot forget or reinforce SOUL/USER as a whole")
        if "#" not in memory_id:
            raise ArchiveError(f"invalid memory_id {memory_id!r}")
        prefix, entry = memory_id.split("#", 1)
        if prefix == "memory":
            raise ArchiveError("MEMORY.md is no longer supported")
        if len(prefix) == 10 and prefix[4] == "-" and prefix[7] == "-":
            return self.thyca_dir / "memory" / f"{prefix}.md", entry
        raise ArchiveError(f"invalid memory_id {memory_id!r}")

    def day_files(self) -> list[Path]:
        """The day files, oldest first; symlinks are never followed."""
        memory_dir = self.thyca_dir / "memory"
        dailies = sorted(memory_dir.glob("????-??-??.md")) if memory_dir.is_dir() else []
        return [path for path in dailies if path.is_file() and not path.is_symlink()]

    def read_lines(self, path: Path) -> list[str]:
        return _read_lines(path)

    def replace_headings(self, path: Path, headings: dict[int, HeadingMeta]) -> None:
        """Write these headings at their line numbers; every other line stays."""
        with self.lock_for(path):
            lines = _read_lines(path)
            for line, meta in headings.items():
                lines[line] = render_heading(meta)
            _atomic_write(path, "".join(lines))

    def append(self, path: Path, text: str) -> None:
        with self.lock_for(path), path.open("a", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())

    def map_heading(self, path: Path, entry_id: str, mutate: Callable[[HeadingMeta], HeadingMeta]) -> HeadingMeta:
        with self.lock_for(path):
            if not path.is_file():
                raise ArchiveError(f"memory file missing: {path}")
            lines = _read_lines(path)
            found: HeadingMeta | None = None
            out: list[str] = []
            pos = 0
            for meta, resolved, start, end in iter_session_blocks(lines, str(path)):
                out.extend(lines[pos:start])
                pos = end
                if resolved != entry_id:
                    out.extend(lines[start:end])
                    continue
                if meta.entry_id is None:
                    meta = replace(meta, entry_id=resolved)
                found = mutate(meta)
                if found.entry_id is None:
                    found = replace(found, entry_id=resolved)
                out.append(render_heading(found))
                out.extend(lines[start + 1 : end])
                break
            out.extend(lines[pos:])
            if found is None:
                raise ArchiveError(f"memory not found: {entry_id}")
            _atomic_write(path, "".join(out))
            return found

    def forget(
        self, memory_id: str, before: Callable[[HeadingMeta], None] | None = None
    ) -> HeadingMeta:
        """Delete one entry; ``before`` runs first and keeps the entry when it fails."""
        path, entry = self.locate(memory_id)
        with self.lock_for(path):
            return self._remove_session(path, entry, before)

    def update_memory(
        self,
        memory_id: str,
        *,
        time: str | None = None,
        topic: str | None = None,
        body_lines: list[str] | None = None,
        proj: str | None = None,
        chat: str | None = None,
        keep_details: bool = False,
        task: str | None = None,
        cont: str | None = None,
        kind: str | None = None,
        status: str | None = None,
        habit: str | None = None,
        habit_explicit: bool | None = None,
        importance: int | None = None,
        due: str | None = None,
        remind_at: str | None = None,
        about_user: bool | None = None,
        task_updated_day: str | None = None,
        now: datetime | None = None,
    ) -> None:
        """Rewrite one session's title, body, and/or linking metadata in place.

        entry_id stays untouched — the id the index and callers hold never
        changes. Every field only changes when the caller passes it (omit =
        keep); an empty ``due`` or ``remind_at`` clears it. A new importance
        and any change of a task renew the lifetime from ``now``; other edits
        keep the expiry. keep_details keeps the existing body lines after the
        summary line (summary-only update).
        """
        path, entry = self.locate(memory_id)
        with self.lock_for(path):
            self._update_memory(
                path, entry, time=time, topic=topic, body_lines=body_lines,
                proj=proj, chat=chat, keep_details=keep_details,
                task=task, cont=cont, kind=kind, status=status, habit=habit,
                habit_explicit=habit_explicit,
                importance=importance,
                due=due,
                remind_at=remind_at,
                about_user=about_user,
                origin_day=memory_id.split("#", 1)[0],
                task_updated_day=task_updated_day,
                now=now,
            )

    def _update_memory(
        self,
        path: Path,
        entry_id: str,
        *,
        time: str | None = None,
        topic: str | None,
        body_lines: list[str] | None,
        proj: str | None = None,
        chat: str | None = None,
        keep_details: bool = False,
        task: str | None = None,
        cont: str | None = None,
        kind: str | None = None,
        status: str | None = None,
        habit: str | None = None,
        habit_explicit: bool | None = None,
        importance: int | None = None,
        due: str | None = None,
        remind_at: str | None = None,
        about_user: bool | None = None,
        origin_day: str = "",
        task_updated_day: str | None = None,
        now: datetime | None = None,
    ) -> None:
        if not path.is_file():
            raise ArchiveError(f"memory file missing: {path}")
        if time is not None and re.fullmatch(r"\d{2}:\d{2}", time) is None:
            raise ArchiveError(f"invalid time {time!r}")
        if topic is not None and not topic.strip():
            raise ArchiveError("topic must not be blank")
        if (
            time is None
            and topic is None
            and body_lines is None
            and proj is None
            and chat is None
            and task is None
            and cont is None
            and kind is None
            and status is None
            and habit is None
            and habit_explicit is None
            and importance is None
            and due is None
            and remind_at is None
            and about_user is None
        ):
            return
        lines = _read_lines(path)
        out: list[str] = []
        pos = 0
        found = False
        for meta, resolved, start, end in iter_session_blocks(lines, str(path)):
            out.extend(lines[pos:start])
            pos = end
            if resolved != entry_id:
                out.extend(lines[start:end])
                continue
            found = True
            new_meta = replace(
                meta,
                time=time if time is not None else meta.time,
                title=topic if topic is not None else meta.title,
                entry_id=meta.entry_id or resolved,
                proj=meta.proj if proj is None else proj,
                chat=meta.chat if chat is None else chat,
                task=meta.task if task is None else task,
                cont=meta.cont if cont is None else cont,
                kind=meta.kind if kind is None else kind,
                status=meta.status if status is None else status,
                habit=meta.habit if habit is None else habit,
                habit_explicit=meta.habit_explicit if habit_explicit is None else habit_explicit,
                importance=meta.importance if importance is None else importance,
                due=meta.due if due is None else due or None,
                remind_at=meta.remind_at if remind_at is None else remind_at or None,
                about_user=meta.about_user if about_user is None else about_user,
                private=meta.private if about_user is None else not about_user,
                prof=() if about_user is False else meta.prof,
            )
            try:
                validate_task_meta(
                    new_meta.task, new_meta.cont, new_meta.kind,
                    new_meta.status, new_meta.habit, new_meta.habit_explicit,
                )
            except ValueError as exc:
                raise ArchiveError(str(exc)) from exc
            if new_meta.task is not None or importance is not None:
                new_meta = replace(
                    new_meta,
                    expires_at=lifetime_ts(
                        new_meta.task, new_meta.status, new_meta.importance, now
                    ),
                )
            out.append(render_heading(new_meta))
            stamp_updated = (
                new_meta.task is not None
                and task_updated_day is not None
                and bool(origin_day)
                and task_updated_day > origin_day
            )
            if body_lines is not None:
                merged = list(body_lines)
                if keep_details:
                    merged.extend(lines[start + 1 : end][1:])
                if stamp_updated:
                    merged = [
                        line
                        for line in merged
                        if not _TASK_UPDATED_LINE_RE.match(line.rstrip("\r\n"))
                    ]
                    merged.append(f"  - updated: {task_updated_day}")
                out.extend(
                    line if line.endswith("\n") else f"{line}\n" for line in merged
                )
            elif stamp_updated:
                existing_body = [
                    line
                    for line in lines[start + 1 : end]
                    if not _TASK_UPDATED_LINE_RE.match(line.rstrip("\r\n"))
                ]
                existing_body.append(f"  - updated: {task_updated_day}\n")
                out.extend(existing_body)
            else:
                out.extend(lines[start + 1 : end])
            break
        out.extend(lines[pos:])
        if not found:
            raise ArchiveError(f"memory not found: {entry_id}")
        _atomic_write(path, "".join(out))

    def reinforce(
        self,
        memory_id: str,
        importance: int | None = None,
        now: datetime | None = None,
    ) -> str:
        if importance is not None and importance not in TTL_DAYS:
            raise ArchiveError(f"importance must be 1..5, got {importance}")
        path, entry = self.locate(memory_id)

        def touch(meta: HeadingMeta) -> HeadingMeta:
            imp = importance if importance is not None else meta.importance
            return replace(
                meta,
                importance=imp,
                expires_at=lifetime_ts(meta.task, meta.status, imp, now),
            )

        with self.lock_for(path):
            return self.map_heading(path, entry, touch).expires_at or ""

    def read_memory(self, memory_id: str, now: datetime | None = None) -> str:
        path, entry = self.locate(memory_id)
        if not path.is_file():
            raise ArchiveError(f"memory not found: {memory_id}")
        lines = _read_lines(path)
        for _meta, resolved, start, end in iter_session_blocks(lines, str(path)):
            if resolved != entry:
                continue
            if not is_visible(_meta.expires_at, now):
                raise ArchiveError(f"memory not found: {memory_id}")
            return "".join(lines[start:end])
        raise ArchiveError(f"memory not found: {memory_id}")

    def purge_expired(
        self, now: datetime, *, keep_day: str | None = None
    ) -> None:
        effective_keep = keep_day if keep_day is not None else now.strftime("%Y-%m-%d")
        for path in self.day_files():
            with self.lock_for(path):
                self._purge(path, now, keep_day=effective_keep)

    def remove_bot_entries(self, bot_id: str) -> int:
        """Drop private entries owned exactly by ``[bot_id]`` (BE-5 delete).

        Team entries (``team``), legacy entries (no field), and group
        entries stay with the team. Returns the removed block count."""
        removed = 0
        for path in self.day_files():
            with self.lock_for(path):
                lines = _read_lines(path)
                out: list[str] = []
                pos = 0
                file_removed = 0
                for meta, _resolved, start, end in iter_session_blocks(lines, str(path)):
                    out.extend(lines[pos:start])
                    pos = end
                    if meta.bots is not None and list(meta.bots) == [bot_id]:
                        removed += 1
                        file_removed += 1
                        continue
                    out.extend(lines[start:end])
                if file_removed:
                    out.extend(lines[pos:])
                    _atomic_write(path, "".join(out))
        return removed

    def _remove_session(
        self, path: Path, entry_id: str, before: Callable[[HeadingMeta], None] | None = None
    ) -> HeadingMeta:
        if not path.is_file():
            raise ArchiveError(f"memory file missing: {path}")
        lines = _read_lines(path)
        out: list[str] = []
        pos = 0
        removed: HeadingMeta | None = None
        for meta, resolved, start, end in iter_session_blocks(lines, str(path)):
            out.extend(lines[pos:start])
            pos = end
            if resolved == entry_id and removed is None:
                removed = meta
                continue
            out.extend(lines[start:end])
        out.extend(lines[pos:])
        if removed is None:
            raise ArchiveError(f"memory not found: {entry_id}")
        if before is not None:
            before(removed)
        _atomic_write(path, "".join(out))
        return removed

    def _purge(
        self, path: Path, now: datetime, *, keep_day: str | None = None
    ) -> None:
        lines = _read_lines(path)
        out: list[str] = []
        pos = 0
        removed = False
        kept_blocks = 0
        for meta, _resolved, start, end in iter_session_blocks(lines, str(path)):
            out.extend(lines[pos:start])
            pos = end
            if is_expired(meta.expires_at, now):
                removed = True
                continue
            kept_blocks += 1
            out.extend(lines[start:end])
        is_past = keep_day is None or path.stem < keep_day
        if kept_blocks == 0 and is_past:
            path.unlink(missing_ok=True)
            return
        if not removed:
            return
        out.extend(lines[pos:])
        _atomic_write(path, "".join(out))


def _read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines(keepends=True)
    except UnicodeDecodeError as exc:
        raise ArchiveError(f"memory file is not valid UTF-8: {path}") from exc


def _atomic_write(path: Path, text: str) -> None:
    atomic_write_text(path, text)

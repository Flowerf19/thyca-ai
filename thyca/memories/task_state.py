"""One state for all cards of a task, kept in the headings of the day files.

A task can have several cards: one per chat or bot that wrote to it. A bot may
see only some of them, and any card can be forgotten, so every card carries the
state of the whole task. An open task has no expiry. This module reads and
writes only headings; text, day and time of a card stay as they are.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from thyca.memories.archive_store import ArchiveError
from thyca.memories.heading import (
    CLOSED_STATUSES,
    HeadingMeta,
    iter_session_blocks,
    lifetime_ts,
    memory_id,
)
from thyca.memories.ledger_common import extract_task_updated_day
from thyca.memories.writer import MemoryWriter


@dataclass(frozen=True)
class TaskCard:
    """One heading of a task in a day file."""

    path: Path
    line: int
    memory_id: str
    first_of_id: bool
    touched: tuple[str, str, int]
    meta: HeadingMeta


def read_task_cards(writer: MemoryWriter) -> dict[str, list[TaskCard]]:
    """Every card of every task, straight from the day files, oldest touch first."""
    cards: dict[str, list[TaskCard]] = {}
    for path in writer.day_files():
        lines = writer.read_lines(path)
        if not any('"task"' in line for line in lines):
            continue
        seen: set[str] = set()
        for meta, entry, start, end in iter_session_blocks(lines, str(path)):
            first = entry not in seen
            seen.add(entry)
            if meta.task is None:
                continue
            updated = extract_task_updated_day("".join(lines[start + 1 : end]))
            cards.setdefault(meta.task, []).append(
                TaskCard(
                    path=path,
                    line=start,
                    memory_id=memory_id(path.stem, entry),
                    first_of_id=first,
                    touched=(max(path.stem, updated or ""), path.stem, start),
                    meta=replace(meta, entry_id=entry),
                )
            )
    for members in cards.values():
        members.sort(key=lambda card: card.touched)
    return cards


def task_status(members: list[TaskCard]) -> str:
    """Status of the newest card that has one."""
    return next(
        (card.meta.status for card in reversed(members) if card.first_of_id and card.meta.status),
        "open",
    )


def newest_card(members: list[TaskCard]) -> TaskCard:
    return next((card for card in reversed(members) if card.first_of_id), members[-1])


def change_tasks(
    writer: MemoryWriter, change: Callable[[HeadingMeta], HeadingMeta]
) -> None:
    """Write ``change`` of the heading of every card; an equal result is not written."""
    _write_headings(
        writer,
        ((card, change(card.meta)) for cards in read_task_cards(writer).values() for card in cards),
    )


def _write_headings(
    writer: MemoryWriter, changes: Iterable[tuple[TaskCard, HeadingMeta]]
) -> None:
    wanted: dict[Path, dict[int, HeadingMeta]] = {}
    for card, meta in changes:
        if meta != card.meta:
            wanted.setdefault(card.path, {})[card.line] = meta
    for path, headings in wanted.items():
        writer.replace_headings(path, headings)


def settle_tasks(
    writer: MemoryWriter, now: datetime, changed: str | None = None
) -> None:
    """Give all cards of each task one state and one kind of lifetime.

    The state is status, due date, reminder and the last day of a mention.
    ``changed`` is the card that was just written: its state counts for the
    whole task, and a closed task then lives its full time from ``now``. Without
    a change the newest card decides, and a closed card keeps its expiry. While
    a day file cannot be read, the newest card is unknown and nothing changes;
    whoever needs that file reports it."""
    try:
        cards = read_task_cards(writer)
    except ArchiveError:
        return
    settled: list[tuple[TaskCard, HeadingMeta]] = []
    for task, members in cards.items():
        written = next(
            (card for card in members if card.first_of_id and card.memory_id == changed), None
        )
        source = written or newest_card(members)
        status = (written.meta.status if written is not None else None) or task_status(members)
        closed = status in CLOSED_STATUSES
        full = lifetime_ts(task, status, members[-1].meta.importance, now)
        kept = max((card.meta.expires_at or "" for card in members), default="") or full
        for card in members:
            meta = card.meta
            expires_at = full if not closed or written is not None else meta.expires_at or kept
            settled.append((card, replace(
                meta,
                status=status if closed or meta.status else None,
                due=source.meta.due,
                remind_at=None if closed else source.meta.remind_at,
                said=source.meta.said,
                expires_at=expires_at,
            )))
    _write_headings(writer, settled)

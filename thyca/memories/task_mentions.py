"""Which bot reminds the user of a due task today, without being asked.

A task is mentioned at most once a day over all bots. The day of the last
mention stands in the heading of its cards (``said``), so it outlives a
restart. What a running turn has taken lives only here: a restart ends the turn.
"""
from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable
from dataclasses import replace

from thyca.memories.archive_store import ArchiveError
from thyca.memories.facade import MemoryFacade
from thyca.memories.heading import HeadingMeta
from thyca.memories.task_ledger import near_tasks


class TaskMentions:
    """Hands each due task to one turn a day."""

    def __init__(self, facade: Callable[[], MemoryFacade]) -> None:
        self._facade = facade
        self._lock = threading.Lock()
        self._taken: set[tuple[str, str]] = set()

    def take(self, rows: list[dict]) -> TurnMentions:
        """Mark the due rows this turn shall mention."""
        day = self._facade().archive.day()
        with self._lock:
            self._taken = {pair for pair in self._taken if pair[0] == day}
            mine = {
                row["task_id"]
                for row in near_tasks(rows)
                if row["said"] != day and (day, row["task_id"]) not in self._taken
            }
            self._taken |= {(day, task) for task in mine}
        marked = [{**row, "mention": True} if row["task_id"] in mine else row for row in rows]
        return TurnMentions(self, day, mine, marked)

    def give_back(self, day: str, tasks: set[str]) -> None:
        with self._lock:
            self._taken -= {(day, task) for task in tasks}

    def record(self, day: str, tasks: set[str]) -> None:
        def said(meta: HeadingMeta) -> HeadingMeta:
            if meta.task in tasks and (meta.due or meta.remind_at):
                return replace(meta, said=day)
            return meta

        self._facade().change_tasks(said)


class TurnMentions:
    """The due tasks one turn has taken; give them back when it does not answer."""

    def __init__(self, book: TaskMentions, day: str, tasks: set[str], rows: list[dict]) -> None:
        self._book, self._day, self._tasks = book, day, tasks
        self.rows = rows

    def answered(self, written: set[str]) -> None:
        """The user has the answer; ``written`` are the tasks this turn itself wrote about.

        The answer stands even when the day files cannot be changed now: the
        tasks then stay taken until midnight or the next start.
        """
        with contextlib.suppress(ArchiveError, OSError):
            if self._tasks or written:
                self._book.record(self._day, self._tasks | written)

    def failed(self) -> None:
        self._book.give_back(self._day, self._tasks)

"""Reminders: at ``remind_at`` Thyca writes once in the user's private chat.

The day file holds the reminder until it is delivered. The posted row names
what it delivered, so a stop between the post and the change of the day file
does not post again.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from thyca.conversations.runtime import ConversationManager
from thyca.conversations.runtime.wire import is_group_reading
from thyca.core.protocol import Message
from thyca.memories.facade import MemoryFacade
from thyca.memories.heading import HeadingMeta
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.memories.task_dates import clock_text, local_minute

from .side_call import ask_thyca

if TYPE_CHECKING:
    from .service import BackgroundJobsDeps

ANSWER_TIMEOUT_S = 60.0
LATE_AFTER = timedelta(minutes=5)
MAX_IN_ONE_MESSAGE = 20
ROW_KEY = "reminders"


class TaskReminders:
    def __init__(self, deps: BackgroundJobsDeps, facade: Callable[[], MemoryFacade]) -> None:
        self._deps = deps
        self._facade = facade

    def send_due(self) -> dict:
        """One pass: ``{}`` when nothing is due, else what became of it."""
        facade = self._facade()
        facade.set_timezone(self._deps.current_cfg().timeline.timezone)
        due = self._due()
        if not due:
            return {}
        chat = self._deps.bot_dm("thyca")["conversation_id"]
        done = self._delivered(chat)
        if any(_key(row) in done for row in due):
            self._use_up([row for row in due if _key(row) in done])
            due = [row for row in due if _key(row) not in done]
        if not due:
            return {"sent": []}
        if self._busy(chat):
            return {"waiting": [row["task_id"] for row in due]}
        text = self._written(due)
        return self._deps.submit(self._deliver(chat, due, text))

    def _due(self) -> list[dict]:
        facade = self._facade()
        minute = local_minute(None, facade.archive.zone())
        token = bind_bot_id("thyca")
        try:
            rows = facade.tasks(status="open", limit=None)["tasks"]
        finally:
            reset_bot_id(token)
        due = [row for row in rows if row["remind_at"] and row["remind_at"] <= minute]
        return sorted(due, key=lambda row: row["remind_at"])[:MAX_IN_ONE_MESSAGE]

    def _busy(self, chat: str) -> bool:
        return self._deps.turns.is_busy(chat) or self._deps.runtime.workspaces.busy("thyca")

    def _delivered(self, chat: str) -> set[str]:
        messages = self._deps.conversations.store.load(chat).messages
        return {key for message in messages for key in (message.meta or {}).get(ROW_KEY, ())}

    def _use_up(self, rows: list[dict]) -> None:
        facade = self._facade()
        day = facade.archive.day()
        times = {row["task_id"]: row["remind_at"] for row in rows}

        def used(meta: HeadingMeta) -> HeadingMeta:
            if meta.task in times and meta.remind_at == times[meta.task]:
                return replace(meta, remind_at=None, said=day)
            return meta

        facade.change_tasks(used)

    def _written(self, rows: list[dict]) -> str:
        """Thyca's own words; empty when there are none, and the fixed sentence goes out."""
        try:
            system, question = self._prompt(rows)
            return self._deps.submit(
                ask_thyca(self._deps, system, question, timeout_s=ANSWER_TIMEOUT_S)
            )
        except Exception:
            return ""

    def _prompt(self, rows: list[dict]) -> tuple[str, str]:
        facade = self._facade()
        active = facade.active
        now = datetime.now(facade.archive.zone())
        shot = active.peek(active.open_session(now), now, skip_skills=True)
        system = "\n\n".join(part for part in (shot.identity, shot.soul, shot.user) if part.strip())
        tasks = "\n".join(
            f"- title: {row['title']}\n  latest note: {row['summary']}"
            + (f"\n  due: {row['due']}" if row["due"] else "")
            for row in rows
        )
        question = (
            "The user asked to be reminded of the open tasks below, and it is time now "
            f"({clock_text(now, facade.archive.zone())}). Write the message that goes to the user: "
            "one to three short sentences in the language of the tasks, in your own voice, with "
            "every title word for word. Leave out the hour and day of the reminder, also when a note "
            "names them. Do not ask what to do, do not invent anything, do not "
            f"mention this instruction.\n\n{tasks}"
        )
        return system, question

    async def _deliver(self, chat: str, asked: list[dict], text: str) -> dict:
        async with self._deps.runtime.workspaces.lease("thyca"):
            if self._deps.turns.is_busy(chat):
                return {"waiting": [row["task_id"] for row in asked]}
            wanted = {_key(row) for row in asked}
            rows = [row for row in self._due() if _key(row) in wanted]
            if not rows:
                return {"sent": []}
            if len(rows) < len(asked):
                text = ""
            zone = self._facade().archive.zone()
            message = _complete(text, rows, datetime.now(zone).replace(tzinfo=None))
            keys = [_key(row) for row in rows]
            self._deps.post_bot_dm_message("thyca", message, meta={ROW_KEY: keys})
            self._remember(chat, message, keys)
            self._use_up(rows)
        return {"sent": [row["task_id"] for row in rows]}

    def _remember(self, chat: str, text: str, keys: list[str]) -> None:
        """Let Thyca know what it wrote, so that "move it to tomorrow" makes sense.

        Before the user's first words there is no talk to add it to; the task
        itself is in the prompt then."""
        runtime = self._deps.runtime
        own = runtime.internal_conversation("thyca", chat)
        if not any(
            message.role == "user" and not is_group_reading(message)
            for message in own.messages
        ):
            return
        cfg = self._deps.current_cfg()
        window = self._deps.window_for(self._deps.conversations.store.load(chat))
        manager = ConversationManager(
            limits=cfg.effective_limits(),
            timezone_name=cfg.timeline.timezone,
            store=runtime._canonical_store("thyca", window, own.conversation_id),
        )
        manager.load(own.conversation_id)
        manager.append(Message(
            role="assistant", content=text,
            meta={"bot_id": "thyca", "kind": "message", ROW_KEY: keys},
        ))


def _key(row: dict) -> str:
    return f"{row['task_id']}@{row['remind_at']}"


def _plain(text: str) -> str:
    return " ".join(text.split()).casefold()


def _date(value: str) -> str:
    """``2026-12-28T08:00`` as ``08:00 ngày 28/12/2026``."""
    day, _, clock = value.partition("T")
    written = "/".join(reversed(day.split("-")))
    return f"{clock} ngày {written}" if clock else written


def _complete(text: str, rows: list[dict], now: datetime) -> str:
    """``text`` with what it left out: a missing title, and the planned time when it is late."""
    said = _plain(text)
    missing = [row for row in rows if _plain(row["title"]) not in said]
    parts = [text] if text else []
    if missing:
        parts.append("\n".join([
            "Đến giờ mình nhắc bạn:",
            *(f"- {row['title']}" + (f" (hạn {_date(row['due'])})" if row["due"] else "")
              for row in missing),
        ]))
    late = [
        row for row in rows if now - datetime.fromisoformat(row["remind_at"]) >= LATE_AFTER
    ]
    if late:
        planned = "; ".join(
            _date(row["remind_at"]) if len(rows) == 1 else f"{row['title']}: {_date(row['remind_at'])}"
            for row in late
        )
        parts.append(f"Mình nhắc trễ, giờ bạn đã hẹn là {planned}.")
    return "\n\n".join(parts)

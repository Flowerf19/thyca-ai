"""A real memory folder, a real app and a scripted model for the memory tests."""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from seeded_config import seeded_config

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.configs import load, save
from thyca.core.protocol import ToolCall
from thyca.llms.llm_base import ChatReply
from thyca.memories.facade import MemoryFacade
from thyca.memories.heading import HeadingMeta, parse_heading
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.tools.memory_tools import (
    bind_chat_conversation,
    register_memory_tools,
    reset_chat_conversation,
)
from thyca.tools.registry import ToolRegistry

TZ_NAME = "Asia/Ho_Chi_Minh"
TZ = ZoneInfo(TZ_NAME)
START = datetime(2026, 3, 2, 9, 0, tzinfo=TZ)
TASK = "task-0123abcd"


def open_memory(root: Path, tz: str = TZ_NAME) -> MemoryFacade:
    return MemoryFacade(root, timezone_name=tz)


async def call(facade: MemoryFacade, tool: str, bot: str = "thyca",
               chat: str = "dm-1", **args) -> str:
    registry = ToolRegistry()
    register_memory_tools(registry, facade)
    bot_token, chat_token = bind_bot_id(bot), bind_chat_conversation(chat)
    try:
        return await registry.get(tool).handler(args)
    finally:
        reset_chat_conversation(chat_token)
        reset_bot_id(bot_token)


def headings(root: Path) -> dict[str, HeadingMeta]:
    return {
        f"{path.stem}#{meta.entry_id}": meta
        for path in sorted((root / "memory").glob("*.md"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if (meta := parse_heading(line)) is not None
    }


def stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def days_left(meta: HeadingMeta) -> float:
    end = datetime.strptime(meta.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    return round((end - datetime.now(UTC)).total_seconds() / 86400, 1)


def write_day(root: Path, day: str, body: str, *, newline: str = "\n") -> Path:
    path = root / "memory" / f"{day}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(f"# {day}\n{body}".replace("\n", newline).encode())
    return path


def card(time: str, title: str, text: str, **meta) -> str:
    return f"## {time} — {title} <!-- thyca {json.dumps(meta, separators=(',', ':'))} -->\n- {text}\n"


def open_ids(facade: MemoryFacade, now: datetime) -> list[str]:
    return [row["task_id"] for row in facade.tasks(status="open", now=now)["tasks"]]


class Model:
    """Answers every call with ``answer(prompt)``; tool calls run in the real app."""

    def __init__(self, answer: Callable[[str], object] = lambda prompt: "vâng ạ") -> None:
        self.answer = answer
        self.prompts: list[str] = []
        self.tools: list[list[str]] = []

    async def chat(self, messages, tools=None) -> ChatReply:
        prompt = "\n".join(str(message.content or "") for message in messages)
        self.prompts.append(prompt)
        self.tools.append([tool["function"]["name"] for tool in tools or []])
        answer = self.answer(prompt)
        if isinstance(answer, Exception):
            raise answer
        usage = {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}
        if isinstance(answer, dict):
            return ChatReply(content="", model="m", usage=usage, tool_calls=[
                ToolCall(id="call-1", name=answer["tool"], arguments=answer["args"])])
        return ChatReply(content=answer, model="m", usage=usage)


def open_app(root: Path, model: Model, tz: str = TZ_NAME) -> ChatApp:
    config = seeded_config()
    save(replace(config, timeline=replace(config.timeline, timezone=tz)), root / "config.json")
    return ChatApp(root, load(root / "config.json"), connect=model)


def task_lines(prompt: str) -> list[str]:
    """What the prompt says in its last ``<memory_tasks>`` section."""
    found = re.findall(r"<memory_tasks>\n(.*?)\n</memory_tasks>", prompt, re.DOTALL)
    return found[-1].splitlines() if found else []


def on_day(days: int, clock: str = "", tz: ZoneInfo = TZ) -> str:
    day = (datetime.now(tz).date() + timedelta(days=days)).isoformat()
    return f"{day}T{clock}" if clock else day


def seed(root: Path, *rows: tuple[str, str, dict]) -> None:
    """A day file of yesterday with one open card per ``(task id, title, dates)``."""
    write_day(root, on_day(-1), "".join(
        card("09:00", title, f"bước đầu của {title}", id=task[-8:], imp=4, bots=["thyca"],
             task=task, kind="checkpoint", status="open", **dates)
        for task, title, dates in rows))


def user_turn(app, model: Model, bot: str = "thyca", text: str = "chào bạn") -> list[str]:
    app.turn(app.bot_dm(bot)["conversation_id"], text)
    return task_lines(model.prompts[-1])


def two_bots(root: Path, model: Model):
    app = open_app(root, model)
    if not app._bots.exists("coder"):
        app._bots.create(BotCard(bot_id="coder", name="Coder", role="Coder", description="viết code"))
    return app

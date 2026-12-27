"""A bot that asks another bot gets the answer in the same call.

Rules approved by the user on 2026-12-26: ``bot_send`` and ``bot_delegate``
wait for the reply for up to 10 minutes, whatever the soft timeout of the other
tools is; past that the recipient's turn is stopped and the sender is told so.
A stop follows the rules S1 to S3 of ``.agents/decisions/2026-12-27-stop-and-busy.md``.
The ask and report tools are given to every child bot.
"""
from __future__ import annotations

import asyncio
import json
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest
from seeded_config import seeded_config

from thyca.app.chat_app import ChatApp, TurnCancelled
from thyca.bots.admin_tools import peer
from thyca.bots.card import BotCard
from thyca.bots.runtime import filtered_tool_schemas
from thyca.configs import load, save
from thyca.conversations.store import AdminStore
from thyca.core.protocol import ToolCall
from thyca.llms.llm_base import ChatReply

ANSWER = "the model is deepseek-v4.1"


class SlowHelper:
    """The asker calls one tool once; the helper needs ``delay`` seconds."""

    def __init__(self, tool: str, arguments: dict, delay: float) -> None:
        self.tool = tool
        self.arguments = arguments
        self.delay = delay
        self.results: list[str] = []
        self.helper_calls = 0
        self.helper_cancelled = 0

    async def chat(self, messages, tools=None):
        if "PERSONA-HELPER" in (messages[0].content or ""):
            self.helper_calls += 1
            try:
                await asyncio.sleep(self.delay)
            except asyncio.CancelledError:
                self.helper_cancelled += 1
                raise
            return ChatReply(content=ANSWER, model="m")
        if messages[-1].role == "tool":
            self.results.append(messages[-1].content or "")
            return ChatReply(content="asker done", model="m")
        return ChatReply(content=None, model="m", tool_calls=[
            ToolCall(id=f"ask-{len(self.results)}", name=self.tool,
                     arguments=dict(self.arguments)),
        ])


@pytest.fixture
def start(tmp_path: Path):
    apps: list[ChatApp] = []

    def _start(llm) -> ChatApp:
        cfg = seeded_config()
        save(replace(cfg, limits=replace(cfg.limits, softTimeoutS=1)),
             tmp_path / "config.json")
        app = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=llm)
        apps.append(app)
        app._bots.create(BotCard(bot_id="asker", name="asker", role="Asker",
                                 description="Asks.", persona="PERSONA-ASKER"))
        app._bots.create(BotCard(bot_id="helper", name="helper", role="Helper",
                                 description="Helps.", persona="PERSONA-HELPER"))
        return app

    yield _start
    for app in apps:
        app.shutdown()


@pytest.mark.parametrize(("sender", "tool", "arguments"), [
    ("asker", "bot_send", {"bot_id": "helper", "message": "which model?"}),
    ("thyca", "bot_send", {"bot_id": "helper", "message": "which model?"}),
    ("thyca", "bot_delegate", {"bot_id": "helper", "task": "find the model"}),
])
def test_a_reply_slower_than_the_soft_timeout_reaches_the_sender(
    start, sender: str, tool: str, arguments: dict
) -> None:
    llm = SlowHelper(tool, arguments, delay=1.8)
    app = start(llm)
    detail = app.turn(app.bot_dm(sender)["conversation_id"], "ask the helper")
    assert detail["reply"] == "asker done"
    assert llm.helper_calls == 1
    assert len(llm.results) == 1
    out = json.loads(llm.results[0])
    assert out["delivered"] is True
    assert out["reply"] == ANSWER


def test_the_wait_ends_after_ten_minutes() -> None:
    assert peer.REPLY_LIMIT_S == 600


@pytest.mark.parametrize(("sender", "tool", "arguments"), [
    ("asker", "bot_send", {"bot_id": "helper", "message": "which model?"}),
    ("thyca", "bot_delegate", {"bot_id": "helper", "task": "find the model"}),
])
def test_past_the_limit_the_helper_is_stopped_and_the_sender_is_told(
    start, monkeypatch, sender: str, tool: str, arguments: dict
) -> None:
    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 0.4)
    llm = SlowHelper(tool, arguments, delay=30)
    app = start(llm)
    began = time.monotonic()
    detail = app.turn(app.bot_dm(sender)["conversation_id"], "ask the helper")
    assert time.monotonic() - began < 10
    assert detail["reply"] == "asker done"
    assert llm.helper_cancelled == 1
    assert llm.results[0].startswith(f"{tool} failed: helper ")
    assert "still running" not in llm.results[0]
    assert "tool_read" not in llm.results[0]

    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 20)
    llm.delay = 0
    app.turn(app.bot_dm(sender)["conversation_id"], "ask again")
    assert json.loads(llm.results[1])["reply"] == ANSWER


def test_a_request_that_never_started_is_not_delivered_later(
    start, monkeypatch
) -> None:
    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 0.4)
    llm = SlowHelper("bot_send", {"bot_id": "helper", "message": "STALE-QUESTION"},
                     delay=0)
    app = start(llm)
    seen: list[str] = []
    chat = llm.chat

    async def spy(messages, tools=None):
        if "PERSONA-HELPER" in (messages[0].content or ""):
            seen.append("\n".join(m.content or "" for m in messages))
        return await chat(messages, tools)

    llm.chat = spy

    async def hold(held: asyncio.Event, release: asyncio.Event) -> None:
        async with app._runtime.workspaces.lease("helper"):
            held.set()
            await release.wait()

    held, release = asyncio.Event(), asyncio.Event()
    holder = asyncio.run_coroutine_threadsafe(hold(held, release), app._loop)
    asyncio.run_coroutine_threadsafe(held.wait(), app._loop).result(5)
    try:
        app.turn(app.bot_dm("asker")["conversation_id"], "ask the helper")
    finally:
        app._loop.call_soon_threadsafe(release.set)
        holder.result(5)
    assert llm.results[0].startswith("bot_send failed: helper ")
    assert seen == []
    app.turn(app.bot_dm("helper")["conversation_id"], "hello")
    assert len(seen) == 1
    assert "STALE-QUESTION" not in seen[0]


class Chain:
    """asker asks helper, helper asks third; the last one needs ``delay`` seconds.

    helper needs ``think`` seconds before it asks, so its own limit ends later."""

    def __init__(self, delay: float, last: str = "third", think: float = 0) -> None:
        self.delay = delay
        self.think = think
        self.last = last
        self.asks = True
        self.working = threading.Event()
        self.cancelled = 0
        self.finished = 0
        self.seen: list[str] = []

    async def chat(self, messages, tools=None):
        system = messages[0].content or ""
        who = next(n for n in ("asker", "helper", "third") if f"PERSONA-{n.upper()}" in system)
        if who == self.last:
            self.seen.append("\n".join(m.content or "" for m in messages))
            self.working.set()
            try:
                await asyncio.sleep(self.delay)
            except asyncio.CancelledError:
                self.cancelled += 1
                raise
            self.finished += 1
            return ChatReply(content="LATE-ANSWER", model="m")
        if messages[-1].role == "tool" or not self.asks:
            return ChatReply(content=f"{who} done", model="m")
        if who == "helper":
            await asyncio.sleep(self.think)
        target = {"asker": "helper", "helper": "third"}[who]
        return ChatReply(content=None, model="m", tool_calls=[
            ToolCall(id=f"{who}-1", name="bot_send",
                     arguments={"bot_id": target, "message": "STOPPED-QUESTION"})])


def _add_third(app: ChatApp) -> None:
    app._bots.create(BotCard(bot_id="third", name="third", role="Third",
                             description="Works.", persona="PERSONA-THIRD"))


def _stop_while(app: ChatApp, room: str, ready) -> None:
    ended: list[BaseException | None] = []

    def run() -> None:
        try:
            app.turn(room, "ask the helper")
            ended.append(None)
        except TurnCancelled as exc:
            ended.append(exc)

    worker = threading.Thread(target=run)
    worker.start()
    assert ready()
    app.cancel(room)
    worker.join(10)
    assert len(ended) == 1 and isinstance(ended[0], TurnCancelled)


def test_past_the_limit_a_third_bot_is_stopped_too(start, monkeypatch) -> None:
    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 1.5)
    llm = Chain(delay=3, think=0.8)
    app = start(llm)
    _add_third(app)
    detail = app.turn(app.bot_dm("asker")["conversation_id"], "ask the helper")
    assert detail["reply"] == "asker done"
    assert llm.working.is_set()
    assert not app._runtime.workspaces.busy("third")
    assert not app._runtime.workspaces.busy("helper")
    assert (llm.cancelled, llm.finished) == (1, 0)


@pytest.mark.parametrize("last", ["helper", "third"])
def test_a_stop_by_the_user_reaches_every_bot_and_leaves_no_answer(start, last: str) -> None:
    llm = Chain(delay=2, last=last)
    app = start(llm)
    _add_third(app)
    room = app.bot_dm("asker")["conversation_id"]
    _stop_while(app, room, lambda: llm.working.wait(5))
    assert not app._runtime.workspaces.busy(last)
    assert (llm.cancelled, llm.finished) == (1, 0)
    time.sleep(2.2)
    assert llm.finished == 0
    rows = [m.content or "" for m in app._conversations.store.load(room).messages]
    assert not any("LATE-ANSWER" in row for row in rows)
    llm.delay = 0
    app.turn(app.bot_dm(last)["conversation_id"], "hello")
    assert "hello" in llm.seen[-1]


@pytest.mark.parametrize("by", ["user", "limit"])
@pytest.mark.parametrize("place", ["dm", "group"])
def test_a_request_stopped_before_it_started_is_taken_back(
    start, tmp_path: Path, monkeypatch, place: str, by: str
) -> None:
    llm = Chain(delay=0, last="helper")
    app = start(llm)
    if place == "group":
        room = AdminStore(tmp_path).create_group(["asker", "helper"], title="Team").ref.id
    else:
        room = app.bot_dm("asker")["conversation_id"]
    if by == "limit":
        monkeypatch.setattr(peer, "REPLY_LIMIT_S", 0.4)

    async def hold(held: asyncio.Event, release: asyncio.Event) -> None:
        async with app._runtime.workspaces.lease("helper"):
            held.set()
            await release.wait()

    def queued() -> bool:
        end = time.monotonic() + 5
        while time.monotonic() < end:
            if app._runtime._bus.pending("helper"):
                return True
            time.sleep(0.02)
        return False

    held, release = asyncio.Event(), asyncio.Event()
    holder = asyncio.run_coroutine_threadsafe(hold(held, release), app._loop)
    asyncio.run_coroutine_threadsafe(held.wait(), app._loop).result(5)
    try:
        if by == "user":
            _stop_while(app, room, queued)
        else:
            app.turn(room, "@asker ask the helper")
    finally:
        app._loop.call_soon_threadsafe(release.set)
        holder.result(5)
    assert llm.seen == []
    llm.asks = False
    app.turn(room, "@asker something else")
    app.turn(room if place == "group" else app.bot_dm("helper")["conversation_id"], "@helper hello")
    assert len(llm.seen) == 1
    assert "hello" in llm.seen[0]
    assert "STOPPED-QUESTION" not in llm.seen[0]
    if by == "user":
        rows = [m.content or "" for m in app._conversations.store.load(room).messages]
        assert not any("STOPPED-QUESTION" in row for row in rows)


@pytest.mark.parametrize("name", [
    "ask_user", "message_user", "report_error", "ask_private", "private_followup",
])
def test_every_child_bot_can_ask_and_report(name: str) -> None:
    card = BotCard(bot_id="helper", name="helper", role="Helper",
                   description="Helps.", tools=())
    schemas = [{"type": "function", "function": {"name": name}}]
    assert filtered_tool_schemas(schemas, card) == schemas

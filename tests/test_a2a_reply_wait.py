"""A bot that asks another bot gets the answer in the same call.

Rules approved by the user on 2026-12-26: ``bot_send`` and ``bot_delegate``
wait for the reply for up to 10 minutes, whatever the soft timeout of the other
tools is; past that the recipient's turn is stopped and the sender is told so.
The ask and report tools are given to every child bot.
"""
from __future__ import annotations

import asyncio
import json
import time
from dataclasses import replace
from pathlib import Path

import pytest
from seeded_config import seeded_config

from thyca.app.chat_app import ChatApp
from thyca.bots.admin_tools import peer
from thyca.bots.card import BotCard
from thyca.bots.runtime import filtered_tool_schemas
from thyca.configs import load, save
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


@pytest.mark.parametrize("name", [
    "ask_user", "message_user", "report_error", "ask_private", "private_followup",
])
def test_every_child_bot_can_ask_and_report(name: str) -> None:
    card = BotCard(bot_id="helper", name="helper", role="Helper",
                   description="Helps.", tools=())
    schemas = [{"type": "function", "function": {"name": name}}]
    assert filtered_tool_schemas(schemas, card) == schemas

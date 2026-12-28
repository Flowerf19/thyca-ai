"""A child bot can always ask the user or report a problem.

Rule of the user (2026-12-26, item 12 of ``docs/TECH_DEBT.md``): the five
ask and report tools are defaults of every child bot. They are named here
one by one, so a name that leaves the defaults fails a test.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from memory_world import open_app

from thyca.bots import BotCard
from thyca.llms.llm_base import ChatReply

ASK_AND_REPORT = ("ask_user", "message_user", "report_error", "ask_private", "private_followup")


class Recorder:
    def __init__(self) -> None:
        self.tools: set[str] = set()

    async def chat(self, messages, tools=None) -> ChatReply:
        self.tools = {t["function"]["name"] for t in tools or []}
        return ChatReply(content="xong", model="m", usage={
            "prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12})


def _sent_tools(tmp_path: Path, **fields) -> set[str]:
    model = Recorder()
    app = open_app(tmp_path, model)
    try:
        app._bots.create(BotCard(
            bot_id="kid", name="Kid", role="Kid", description="một bot con", **fields))
        app.turn(app.bot_dm("kid")["conversation_id"], "chào")
        return model.tools
    finally:
        app.shutdown()


@pytest.mark.parametrize("tools", [(), ("read",)])
def test_a_child_bot_always_gets_the_ask_and_report_tools(tmp_path: Path, tools) -> None:
    assert set(ASK_AND_REPORT) - _sent_tools(tmp_path, tools=tools) == set()


def test_the_card_can_still_hide_one_of_them(tmp_path: Path) -> None:
    sent = _sent_tools(tmp_path, hidden_tools=("ask_user",))
    assert set(ASK_AND_REPORT) - sent == {"ask_user"}

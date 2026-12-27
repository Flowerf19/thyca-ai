"""Where the changing parts of a prompt stand, and what a bot is told about tools.

Written from the rules in ``.agents/decisions/2026-12-26-prompt-parts.md``.
"""
from __future__ import annotations

import asyncio
import re
from dataclasses import replace
from pathlib import Path

import pytest
from memory_world import call, open_app, open_memory

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BASELINE_BOT_TOOLS, BotCard
from thyca.configs import load, save
from thyca.conversations.store import AdminStore
from thyca.core.protocol import Message, ToolCall
from thyca.llms.llm_base import ChatReply

LIVE = ("today", "today_elsewhere", "open_tasks", "memory_tasks", "recalled")


class Recorder:
    """Keeps every request; makes the planned tool calls, then answers."""

    def __init__(self) -> None:
        self.plan: list[tuple[str, dict]] = []
        self.seen: list[list[Message]] = []
        self.tools: list[dict[str, dict]] = []

    async def chat(self, messages, tools=None) -> ChatReply:
        self.seen.append(list(messages))
        self.tools.append({t["function"]["name"]: t["function"] for t in tools or []})
        usage = {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}
        if self.plan:
            name, args = self.plan.pop(0)
            return ChatReply(content="", model="m", usage=usage, tool_calls=[
                ToolCall(id=f"c{len(self.seen)}", name=name, arguments=args)])
        return ChatReply(content="xong", model="m", usage=usage)


@pytest.fixture
def start(tmp_path: Path):
    apps: list[ChatApp] = []

    def _start(card: BotCard | None = None, soft_timeout: int = 60) -> tuple[ChatApp, Recorder]:
        model = Recorder()
        open_app(tmp_path, model).shutdown()
        config = load(tmp_path / "config.json")
        save(replace(config, limits=replace(config.limits, softTimeoutS=soft_timeout)),
             tmp_path / "config.json")
        app = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=model)
        apps.append(app)
        if card is not None:
            app._bots.create(card)
        return app, model

    yield _start
    for app in apps:
        app.shutdown()


def _bot(**fields) -> BotCard:
    return BotCard(bot_id="kid", name="Kid", role="Kid", description="một bot con", **fields)


def _room(app: ChatApp, bot: str) -> str:
    return app.bot_dm(bot)["conversation_id"]


def _write(root: Path, tool: str, bot: str, room: str, **args) -> None:
    asyncio.run(call(open_memory(root), tool, bot, room, **args))


def _wire(messages: list[Message]) -> list[tuple]:
    return [(m.role, m.content, m.tool_calls, m.tool_call_id) for m in messages]


def _last_user(messages: list[Message]) -> int:
    return max(i for i, m in enumerate(messages) if m.role == "user")


def _rules(messages: list[Message]) -> str:
    return re.search(r"<rules>\n(.*?)\n</rules>", messages[0].content, re.DOTALL).group(1)


@pytest.mark.parametrize("bot", ["thyca", "kid"])
def test_a_new_note_or_task_leaves_the_earlier_request_as_it_was(
    start, tmp_path: Path, bot: str
) -> None:
    app, model = start(_bot())
    room = _room(app, bot)
    app.turn(room, "câu một")
    _write(tmp_path, "memory_note", bot, room, topic="Ghi chú", summary="mã hộp là 6389")
    app.turn(room, "câu hai")
    _write(tmp_path, "memory_task", bot, room, topic="Dọn kho", summary="còn hai kệ")
    app.turn(room, "câu ba")
    first, second, third = model.seen
    assert first[0].content == second[0].content == third[0].content
    for before, after in ((first, second), (second, third)):
        kept = _last_user(before)
        assert _wire(after)[:kept] == _wire(before)[:kept]
    assert [m.content for m in third if m.role == "user"][:-1] == ["câu một", "câu hai"]
    assert "6389" in second[-1].content and "6389" in third[-1].content
    assert "Dọn kho" in third[-1].content and "Dọn kho" not in second[-1].content


def test_the_changing_parts_follow_the_words_of_the_user_once_and_are_not_saved(
    start, tmp_path: Path
) -> None:
    app, model = start()
    room = _room(app, "thyca")
    _write(tmp_path, "memory_note", "thyca", room, topic="Ghi chú", summary="mã hộp là 6389")
    _write(tmp_path, "memory_note", "thyca", "dm-other", topic="Nơi khác", summary="việc khác")
    _write(tmp_path, "memory_task", "thyca", room, topic="Dọn kho", summary="còn hai kệ")
    model.plan = [("task_open", {"title": "việc đang mở"})]
    app.turn(room, "câu một")
    app.turn(room, "câu hai")
    system, newest = model.seen[-1][0].content, model.seen[-1][-1].content
    assert newest.startswith("câu hai\n<today>\n")
    for name in ("today", "today_elsewhere", "open_tasks", "memory_tasks"):
        assert newest.count(f"\n<{name}>\n") == 1, name
    for name in LIVE:
        assert f"\n</{name}>" not in system, name
    assert "việc đang mở" in newest
    stored = [m.content or "" for m in app._conversations.store.load(room).messages]
    assert "câu hai" in stored
    raw = b"".join(p.read_bytes() for p in tmp_path.rglob("*") if p.is_file() and p.suffix != ".md")
    assert b"\n<today>" not in raw and b"\\n<today>" not in raw


def test_one_turn_sends_the_same_notes_on_every_call_and_on_a_retry(start, tmp_path: Path) -> None:
    app, model = start()
    room = _room(app, "thyca")
    model.plan = [("memory_note", {"topic": "Mới", "summary": "mã mới 7712"})]
    app.turn(room, "nhớ giúp")
    asked, answered = model.seen
    assert _wire(answered)[: len(asked)] == _wire(asked)
    app.turn(room, retry=True)
    users = [m.content for m in model.seen[-1] if m.role == "user"]
    assert users[-1].startswith("nhớ giúp\n<today>\n")
    assert users[-1].count("\n<today>\n") == 1


def test_the_rules_say_that_the_added_parts_are_not_the_words_of_the_user(start) -> None:
    app, model = start()
    app.turn(_room(app, "thyca"), "chào")
    assert re.search(r"added by Thyca.*not written by the user", _rules(model.seen[0]))


def test_a_bot_without_file_or_shell_tools_is_not_told_to_use_them(start) -> None:
    app, model = start(_bot(bash="deny"))
    app.turn(_room(app, "kid"), "chào")
    rules = _rules(model.seen[0])
    assert not {"read", "write", "edit", "bash"} & set(model.tools[0])
    assert not re.search(r"\bbash\b|write/edit|\bedit\b|config\.json|SKILL\.md|create-skill", rules)
    assert re.search(r"lasting fact about the user.*memory_note.*about_user", rules)
    for kept in ("request_key", "propose_mcp", "<today>", "memory_task", "Never reveal DM content"):
        assert kept in rules
    assert "[needs" not in rules


def test_a_bot_is_told_about_the_tools_that_it_has(start) -> None:
    app, model = start(_bot(bash="allow", tools=("read", "write", "edit", "bash")))
    app.turn(_room(app, "kid"), "chào")
    app.turn(_room(app, "thyca"), "chào")
    for request in model.seen:
        rules = _rules(request)
        for told in ("write/edit", "USER.md", "config.json", "SKILL.md", "no sandbox", "create-skill"):
            assert told in rules
        assert "[needs" not in rules


def _exec_id(text: str) -> str:
    return re.search(r"exec\d+", text).group(0)


def _tool(app: ChatApp, model: Recorder, room: str, name: str, **args) -> str:
    model.plan = [(name, args)]
    app.turn(room, "@kid làm đi")
    return model.seen[-1][-1].content


def test_a_child_bot_reads_its_late_and_its_clipped_result(start) -> None:
    app, model = start(_bot(bash="allow", tools=("bash",)), soft_timeout=1)
    room = _room(app, "kid")
    late = _tool(app, model, room, "bash", command="sleep 1.6; echo xong-6389")
    assert "still running" in late
    assert "xong-6389" in _tool(app, model, room, "tool_read", id=_exec_id(late), wait=5)
    clipped = _tool(app, model, room, "bash", command="seq 1 20000")
    page = _tool(app, model, room, "tool_read", id=_exec_id(clipped.split("[... clipped")[1]),
                 offset=9001, limit=2)
    assert page.startswith("9001\n9002\n")


def test_waiting_for_a_result_is_not_cut_by_the_soft_timeout(start) -> None:
    app, model = start(_bot(bash="allow", tools=("bash",)), soft_timeout=1)
    room = _room(app, "kid")
    late = _tool(app, model, room, "bash", command="sleep 4; echo xong-6389")
    waited = _tool(app, model, room, "tool_read", id=_exec_id(late), wait=10)
    assert "xong-6389" in waited and "tool_read is still executing" not in waited


def test_a_result_from_a_private_talk_is_unknown_in_a_group(start, tmp_path: Path) -> None:
    app, model = start(_bot(bash="allow", tools=("bash",)))
    group = AdminStore(tmp_path).create_group(["kid", "thyca"], title="Nhóm").ref.id
    clipped = _tool(app, model, _room(app, "kid"), "bash", command="seq 1 20000")
    eid = _exec_id(clipped.split("[... clipped")[1])
    refused = _tool(app, model, group, "tool_read", id=eid, offset=9000, limit=2)
    assert "unknown execution id" in refused and "9001" not in refused
    own = _tool(app, model, _room(app, "kid"), "tool_read", id=eid, offset=9000, limit=2)
    assert "9001" in own


class PrivateChain:
    """In a group: thyca asks ``via`` (not a member), and that bot asks the member ``kid``."""

    def __init__(self) -> None:
        self.plan: list[tuple[str, dict]] = []
        self.kid_results: list[str] = []
        self.via = "out"

    async def chat(self, messages, tools=None) -> ChatReply:
        system, last = messages[0].content, messages[-1]
        who = next((n for n in ("kid", "out", "far") if f"PERSONA-{n.upper()}" in system), "thyca")
        if who == "kid" and last.role == "tool":
            self.kid_results.append(last.content)
        step = None
        if who == "kid" and self.plan:
            step = self.plan.pop(0)
        elif who != "kid" and last.role != "tool":
            step = ("bot_send", {"bot_id": self.via if who == "thyca" else "kid", "message": "hỏi riêng"})
        calls = [] if step is None else [
            ToolCall(id=f"{who}{len(messages)}", name=step[0], arguments=step[1])]
        return ChatReply(content="" if calls else "xong", model="m", tool_calls=calls)


def test_a_result_of_a_private_question_inside_a_group_stays_private(tmp_path: Path) -> None:
    model = PrivateChain()
    open_app(tmp_path, model).shutdown()
    app = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=model)
    try:
        app._bots.create(_bot(bash="allow", tools=("bash",), persona="PERSONA-KID"))
        for name in ("out", "far"):
            app._bots.create(BotCard(bot_id=name, name=name, role=name, description="ở ngoài nhóm",
                                     persona=f"PERSONA-{name.upper()}"))
        group = AdminStore(tmp_path).create_group(["thyca", "kid"], title="Nhóm").ref.id
        model.plan = [("bash", {"command": "echo KIN-6389; seq 1 20000"})]
        app.turn(group, "@thyca hỏi giúp")
        private = model.kid_results[-1]
        assert "KIN-6389" in private
        eid = _exec_id(private.split("[... clipped")[1])

        model.plan = [("tool_read", {"id": "exec1"})]
        app.turn(group, "@kid đọc đi")
        assert eid not in model.kid_results[-1]
        model.plan = [("tool_read", {"id": eid, "offset": 0, "limit": 3})]
        app.turn(group, "@kid đọc đi")
        assert "unknown execution id" in model.kid_results[-1]
        assert "KIN-6389" not in model.kid_results[-1]

        model.via = "far"
        model.plan = [("tool_read", {"id": eid, "offset": 0, "limit": 3})]
        app.turn(group, "@thyca hỏi giúp nơi khác")
        assert model.plan == []
        assert "unknown execution id" in model.kid_results[-1]

        model.plan = [("bash", {"command": "echo CHUNG-7712; seq 1 20000"})]
        app.turn(group, "@kid chạy đi")
        own = _exec_id(model.kid_results[-1].split("[... clipped")[1])
        model.plan = [("tool_read", {"id": own, "offset": 0, "limit": 3})]
        app.turn(group, "@kid đọc đi")
        assert "CHUNG-7712" in model.kid_results[-1]
    finally:
        app.shutdown()


def test_the_tools_say_what_a_bot_must_know(start) -> None:
    app, model = start(_bot())
    app.turn(_room(app, "kid"), "chào")
    app.turn(_room(app, "thyca"), "chào")
    kid, thyca = model.tools
    for text in (kid["bot_send"]["description"], thyca["bot_delegate"]["description"]):
        assert "several minutes" in text
        assert re.search(r"waiting.*first|first.*waiting", text)
    created = thyca["bot_create"]["description"]
    assert [name for name in BASELINE_BOT_TOOLS if name not in created] == []
    assert "tool_kill" not in kid
    assert {"tool_read", "ask_user", "message_user", "report_error", "ask_private", "private_followup"} <= set(kid)

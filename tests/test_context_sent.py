"""What goes to the model: a stable prompt prefix, long results that stay
readable, and big rounds that do not end the turn."""
from __future__ import annotations

import asyncio
import re
from dataclasses import replace
from pathlib import Path

import pytest
from memory_world import open_app

from thyca.app.chat_app import ChatApp
from thyca.configs import load, save
from thyca.conversations.runtime import ConversationManager
from thyca.core.protocol import Message, ToolCall, ToolResult
from thyca.llms.llm_base import ChatReply
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.tools.builtin import register_file_tools
from thyca.tools.gateway import ToolGateway
from thyca.tools.gateway.background import BackgroundProcs
from thyca.tools.gateway.gateway import tool_read_spec
from thyca.tools.path_guard import PathGuard
from thyca.tools.registry import ToolRegistry, ToolSpec
from thyca.tools.task_store import TaskStore

FILLER = 70_000


_LIVE_TAGS = ("today", "today_elsewhere", "open_tasks", "memory_tasks", "recalled", "context_budget")


def _only_live_sections(content: str, text: str) -> bool:
    if not content.startswith(text):
        return False
    rest = content[len(text):]
    while rest:
        if not rest.startswith("\n<"):
            return False
        rest = rest[1:]
        for tag in _LIVE_TAGS:
            close = f"\n</{tag}>"
            if rest.startswith(f"<{tag}>\n") and close in rest:
                rest = rest[rest.index(close) + len(close):]
                break
        else:
            return False
    return True



class Script:
    """Keeps every prompt; asks for the planned tool calls, then answers."""

    def __init__(self) -> None:
        self.plan: list[list[tuple[str, dict]]] = []
        self.seen: list[list[Message]] = []
        self._calls = 0

    async def chat(self, messages, tools=None) -> ChatReply:
        self.seen.append(list(messages))
        calls = []
        for name, args in self.plan.pop(0) if self.plan else []:
            self._calls += 1
            calls.append(ToolCall(id=f"c{self._calls}", name=name, arguments=args))
        usage = {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}
        return ChatReply(content="" if calls else "xong", model="m", usage=usage, tool_calls=calls)


def _app(root: Path, limit: int) -> tuple[ChatApp, Script, str]:
    script = Script()
    open_app(root, script).shutdown()
    config = load(root / "config.json")
    save(replace(config, limits=replace(config.limits, contextTokens=limit)), root / "config.json")
    app = ChatApp(root, load(root / "config.json"), connect=script)
    return app, script, app.bot_dm("thyca")["conversation_id"]


def _saved_bytes(root: Path) -> bytes:
    return b"".join(path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file())


def _wire(prompt: list[Message]) -> str:
    return "".join(f"|{m.role}|{m.content or ''}" for m in prompt)


def test_below_80_percent_a_request_begins_the_next_one(tmp_path: Path) -> None:
    app, script, room = _app(tmp_path, 100_000)
    note = tmp_path / "note.txt"
    note.write_text("nội dung\n", encoding="utf-8")
    try:
        script.plan = [[("read", {"path": str(note)})]]
        app.turn(room, "câu thứ nhất")
        app.turn(room, "câu thứ hai")
    finally:
        app.shutdown()
    last_of_first, second = script.seen[1], script.seen[2]
    sent = [(m.role, m.content, m.tool_calls, m.tool_call_id) for m in second]
    assert last_of_first[1].role == "user" and second[1].role == "user"
    assert _only_live_sections(last_of_first[1].content or "", "câu thứ nhất")
    assert second[1].content == "câu thứ nhất"
    plain_first = [
        replace(m, content="câu thứ nhất") if i == 1 else m
        for i, m in enumerate(last_of_first)
    ]
    assert [(m.role, m.content, m.tool_calls, m.tool_call_id)
            for m in plain_first] == sent[: len(plain_first)]
    assert _only_live_sections(second[-1].content or "", "câu thứ hai")
    assert "<context_budget>" not in _wire(second)


def _nearly_full(app: ChatApp, room: str) -> None:
    """Earlier talk in Thyca's log that brings a 32k context past 80 %."""
    runtime = app._runtime
    internal = runtime.internal_conversation("thyca", room)
    log = ConversationManager(store=runtime._canonical_store(
        "thyca", runtime._window_for_room(room), internal.conversation_id))
    log.load(internal.conversation_id)
    log.append(Message(role="user", content="x" * FILLER))
    log.append(Message(role="assistant", content="y"))


def test_from_80_percent_the_budget_line_is_sent_and_never_saved(tmp_path: Path) -> None:
    app, script, room = _app(tmp_path, 32_000)
    try:
        _nearly_full(app, room)
        app.turn(room, "câu thứ nhất")
        app.turn(room, "câu thứ hai")
    finally:
        app.shutdown()
    first, second = script.seen
    assert first[0].content == second[0].content
    assert "<context_budget>" not in first[0].content
    assert first[-1].content.endswith("</context_budget>")
    assert first[-1].content.count("<context_budget>") == 1
    assert "state=prepare" in second[-1].content
    assert _wire(second).count("<context_budget>") == 1
    previous = next(i for i, m in enumerate(second) if "câu thứ nhất" in (m.content or ""))
    reusable = next(
        i for i, (a, b) in enumerate(zip(_wire(first), _wire(second), strict=False)) if a != b)
    assert reusable >= len(_wire(second[: previous + 1]))
    assert b"<context_budget>" not in _saved_bytes(tmp_path)


def test_one_turn_and_its_retry_keep_the_budget_on_the_user_message(tmp_path: Path) -> None:
    app, script, room = _app(tmp_path, 32_000)
    note = tmp_path / "note.txt"
    note.write_text("nội dung\n", encoding="utf-8")
    try:
        _nearly_full(app, room)
        script.plan = [[("read", {"path": str(note)})]]
        app.turn(room, "đọc giúp")
        app.turn(room, retry=True)
    finally:
        app.shutdown()
    users = [[m.content for m in prompt if m.role == "user"][-1] for prompt in script.seen]
    assert users[0] == users[1]
    assert all(text.count("<context_budget>") == 1 for text in users)
    assert "đọc giúp" in users[2]
    assert b"<context_budget>" not in _saved_bytes(tmp_path)


@pytest.mark.parametrize(
    ("count", "lines", "rest"),
    [(4, 1900, 'via tool_read id="exec'), (6, 1300, "with read offset/limit]")],
    ids=["clipped-and-kept", "whole"],
)
def test_many_big_results_are_shortened_and_the_turn_answers(
    tmp_path: Path, count: int, lines: int, rest: str
) -> None:
    files = []
    for n in range(count):
        path = tmp_path / f"big{n}.txt"
        path.write_text(f"file {n}\n" + "dòng dữ liệu dài\n" * lines, encoding="utf-8")
        files.append(path)
    app, script, room = _app(tmp_path / "home", 32_000)
    try:
        script.plan = [[("read", {"path": str(path)}) for path in files]]
        reply = app.turn(room, "đọc hết")
        saved = app._conversations.store.load(room).messages
    finally:
        app.shutdown()
    assert reply["reply"] == "xong"
    results = [m.content for m in script.seen[-1] if m.role == "tool"]
    assert [text.split("\n", 1)[0] for text in results] == [f"file {n}" for n in range(count)]
    lengths = [len(text) for text in results]
    assert max(lengths) - min(lengths) <= 2
    assert all(rest in text for text in results)
    assert not any(m.content == "context limit reached" for m in saved)


def _tools(tmp_path: Path, extra: dict | None = None) -> tuple[ToolGateway, ToolRegistry]:
    registry = ToolRegistry()
    background = BackgroundProcs()
    register_file_tools(registry, PathGuard(tmp_path / "home"), background)
    gateway = ToolGateway(registry, TaskStore(), background)
    registry.register(tool_read_spec(gateway))
    for name, handler in (extra or {}).items():
        registry.register(ToolSpec(
            name=name, description=name,
            parameters={"type": "object", "properties": {}, "additionalProperties": True},
            handler=handler,
        ))
    return gateway, registry


def _submit(gateway: ToolGateway, name: str, args: dict, bot: str = "thyca") -> ToolResult:
    async def run() -> ToolResult:
        token = bind_bot_id(bot)
        try:
            return await gateway.submit(ToolCall(id="c1", name=name, arguments=args))
        finally:
            reset_bot_id(token)

    return asyncio.run(run())


def _lines(tag: str) -> str:
    return "".join(f"{tag} line {n:05d} ü\n" for n in range(6000))


def test_a_clipped_result_is_read_in_full_by_its_owner_only(tmp_path: Path) -> None:
    async def long_error(args: dict) -> ToolResult:
        return ToolResult(tool_call_id="x", name="boom", content=_lines("err"), is_error=True)

    gateway, _ = _tools(tmp_path, {"boom": long_error})
    for name, tag in (("a.txt", "alpha"), ("b.txt", "beta")):
        (tmp_path / name).write_text(_lines(tag), encoding="utf-8")
    first = _submit(gateway, "read", {"path": str(tmp_path / "a.txt")}, "coder")
    second = _submit(gateway, "read", {"path": str(tmp_path / "b.txt")}, "writer")
    failed = _submit(gateway, "boom", {}, "coder")
    assert 'read more: tool_read id="exec1" offset/limit]' in first.content
    assert (first.exec_ref, second.exec_ref, failed.exec_ref) == ("exec1", "exec2", "exec3")
    assert failed.is_error
    page = {"id": "exec1", "offset": 3000, "limit": 2}
    assert "alpha line 03000" in _submit(gateway, "tool_read", page, "coder").content
    assert "alpha line 03000" in _submit(gateway, "tool_read", page).content
    denied = _submit(gateway, "tool_read", page, "writer")
    assert denied.is_error and "unknown execution id" in denied.content


def test_reading_a_clipped_result_makes_no_further_copy(tmp_path: Path) -> None:
    gateway, _ = _tools(tmp_path)
    (tmp_path / "a.txt").write_text(_lines("alpha"), encoding="utf-8")
    _submit(gateway, "read", {"path": str(tmp_path / "a.txt")})
    again = _submit(gateway, "tool_read", {"id": "exec1"})
    wide = _submit(gateway, "tool_read", {"id": "exec1", "offset": 0, "limit": 5000})
    assert again.exec_ref == wide.exec_ref == "exec1"
    assert again.content.count("[... clipped") == wide.content.count("[... clipped") == 1
    assert list(gateway.executions) == ["exec1"]


def test_an_unclipped_result_is_dropped_and_a_dead_id_is_said_to_be_unknown(tmp_path: Path) -> None:
    gateway, _ = _tools(tmp_path)
    (tmp_path / "a.txt").write_text("short\n", encoding="utf-8")
    assert _submit(gateway, "read", {"path": str(tmp_path / "a.txt")}).exec_ref is None
    assert gateway.executions == {}
    restarted = _submit(gateway, "tool_read", {"id": "exec1"})
    assert restarted.is_error and "unknown execution id: exec1" in restarted.content


def test_a_clipped_shell_result_is_kept(tmp_path: Path) -> None:
    gateway, _ = _tools(tmp_path)
    result = _submit(gateway, "bash", {"command": "seq 1 20000"})
    assert 'tool_read id="exec1"' in result.content
    page = _submit(gateway, "tool_read", {"id": "exec1", "offset": 5000, "limit": 3})
    assert page.content.startswith("5000\n5001\n5002\n[page: lines 5001-5003 of 20001 retained]")


def test_read_pages_a_file_by_lines_under_the_same_guard(tmp_path: Path) -> None:
    gateway, _ = _tools(tmp_path)
    (tmp_path / "a.txt").write_text("không\nmột\nhai\nba\n", encoding="utf-8")
    path = str(tmp_path / "a.txt")
    page = _submit(gateway, "read", {"path": path, "offset": 1, "limit": 2})
    assert page.content == "một\nhai\n[page: lines 2-3 of 4]"
    assert _submit(gateway, "read", {"path": path}).content == "không\nmột\nhai\nba\n"
    assert _submit(gateway, "read", {"path": path, "limit": 0}).is_error
    secret = str(tmp_path / "home" / "secrets.db")
    refused = _submit(gateway, "read", {"path": secret, "offset": 0}, "coder")
    assert refused.is_error and "read denied" in refused.content


def test_an_id_from_before_a_restart_never_names_a_newer_result(tmp_path: Path) -> None:
    home = tmp_path / "home"
    app, script, room = _app(home, 272_000)
    for name in ("old", "new"):
        (tmp_path / f"{name}.txt").write_text(_lines(name), encoding="utf-8")

    def results() -> list[str]:
        return [m.content for m in script.seen[-1] if m.role == "tool"]

    def marker_id(text: str) -> str:
        return re.search(r'tool_read id="(exec\d+)"', text).group(1)

    try:
        script.plan = [[("read", {"path": str(tmp_path / "old.txt")})]]
        app.turn(room, "đọc file cũ")
        old = marker_id(results()[-1])
        script.plan = [[("tool_read", {"id": old, "offset": 1, "limit": 1})]]
        app.turn(room, "đọc lại ở lượt sau")
        assert "old line 00001" in results()[-1]
    finally:
        app.shutdown()
    app = ChatApp(home, load(home / "config.json"), connect=script)
    try:
        script.plan = [
            [("read", {"path": str(tmp_path / "new.txt")})],
            [("tool_read", {"id": old, "offset": 1, "limit": 1})],
        ]
        app.turn(room, "sau khi mở lại")
    finally:
        app.shutdown()
    assert marker_id(results()[-2]) != old
    assert results()[-1].startswith(f"unknown execution id: {old} ")

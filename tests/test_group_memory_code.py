"""How a bot's log of a group keeps what it read: counting, old rows, retry,
and a shortened group."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from test_group_memory import PLAN, Group

from thyca.agents import loop as agent_loop
from thyca.bots.room_context import room_delta
from thyca.bots.runtime import runner as bot_runtime
from thyca.conversations.runtime import ConversationManager
from thyca.conversations.runtime.compaction import ConversationCompactor
from thyca.conversations.runtime.wire import is_group_reading, turn_slices
from thyca.core.protocol import Message


@pytest.fixture
def group(tmp_path: Path):
    world = Group(tmp_path)
    yield world
    world.app.shutdown()


def _log(group: Group, bot: str = "coder") -> ConversationManager:
    runtime = group.app._runtime
    internal = runtime.internal_conversation(bot, group.room)
    manager = ConversationManager(store=runtime._canonical_store(
        bot, runtime._window_for_room(group.room), internal.conversation_id))
    manager.load(internal.conversation_id)
    return manager


def _row(text: str, **meta) -> Message:
    return Message(role="user", content=text, meta=meta or None)


def test_the_row_stands_before_the_message_it_answers(group: Group) -> None:
    group.say(f"@thyca {PLAN}")
    group.say("@coder câu một")
    rows = _log(group).current.messages
    assert [(row.role, is_group_reading(row)) for row in rows] == [
        ("user", True), ("user", False), ("assistant", False)]
    assert rows[0].content.startswith("<room_history>\n")
    assert rows[0].meta == {"kind": "room_context"}


def test_the_flush_check_and_the_loop_count_the_same(group: Group, monkeypatch) -> None:
    counted: dict[str, list[int]] = {"runtime": [], "loop": []}
    for name, module in (("runtime", bot_runtime), ("loop", agent_loop)):
        def spy(rows, *args, _name=name, _real=module.estimate_wire_tokens):
            found = _real(rows, *args)
            if any(is_group_reading(row) for row in rows) and len(rows) == 2:
                counted[_name].append(found)
            return found

        monkeypatch.setattr(module, "estimate_wire_tokens", spy)
    group.app._runtime.memory_flush = lambda *args, **kwargs: None
    group.say(f"@thyca {PLAN}")
    group.say("@coder câu một")
    assert counted["loop"] and counted["loop"] == counted["runtime"]


def test_a_row_of_an_old_log_is_not_what_the_user_said(group: Group) -> None:
    group.say("@coder câu một")
    log = _log(group)
    old = _row("<room_history>\ncũ\n</room_history>", kind="room_context")
    log.append(old)
    assert log.truncate_to_last_user()
    assert [row.content for row in log.current.messages] == ["@coder câu một"]
    asked = _row("hỏi")
    assert turn_slices([old, asked]) == [[old, asked]]
    assert turn_slices([asked, old]) == [[asked]]


def test_compaction_never_parts_the_row_from_its_message() -> None:
    rows = [_row("một"), Message(role="assistant", content="ok"),
            _row("đọc", kind="room_context"), _row("hai"),
            Message(role="assistant", content="ok")]
    assert ConversationCompactor._turns(rows) == [rows[:2], rows[2:]]


def test_a_retry_puts_the_row_directly_before_the_user_row(group: Group) -> None:
    group.say("@coder câu một")
    log = _log(group)
    first = list(log.current.messages)
    log.append(_row("câu hai"))
    log.append(Message(role="assistant", content="dở dang"))
    row = _row("đọc thêm", kind="room_context")
    assert log.truncate_to_last_user(before=row)
    kept = _log(group).current.messages
    assert [item.content for item in kept] == [
        *[item.content for item in first], "đọc thêm", "câu hai"]


def test_a_shortened_room_delivers_only_what_follows_the_last_read_one() -> None:
    rows = [_row(text) for text in ("một", "hai", "ba")]
    rows = [replace(row, ts=f"2026-01-01T00:00:0{n}Z") for n, row in enumerate(rows)]
    _, cursor = room_delta(rows[:2], "coder")
    text, moved = room_delta(rows[1:], "coder", cursor)
    assert "ba" in text and "hai" not in text and "đã thay đổi" not in text
    assert moved[0] == 2 and moved != cursor
    nothing, current = room_delta(rows[1:2], "coder", cursor)
    assert nothing == "" and current == (1, cursor[1])
    again, _ = room_delta(rows[2:], "coder", cursor)
    assert "đã thay đổi" in again and "ba" in again

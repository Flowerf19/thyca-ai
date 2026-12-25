"""BE-4: Thyca memory sidecar job (tool-driven extract -> apply, idle decision)."""
from __future__ import annotations

import asyncio
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from memory_world import Model, open_app

from thyca.conversations.runtime import ConversationManager
from thyca.core.protocol import Message, ToolCall
from thyca.llms.llm_base import ChatReply
from thyca.memories import jobs
from thyca.memories.facade import MemoryFacade
from thyca.memories.heading import parse_heading
from thyca.tools.memory_tools import sidecar_memory_tools


def test_should_idle_sweep() -> None:
    assert jobs.should_idle_sweep("2026-08-01T10:00:00Z", "2026-08-01T10:16:00Z") is True
    assert jobs.should_idle_sweep("2026-08-01T10:00:00Z", "2026-08-01T10:14:59Z") is False
    assert jobs.should_idle_sweep("bogus", "2026-08-01T10:16:00Z") is False
    assert jobs.should_idle_sweep(
        "2026-08-01T10:00:00Z", "2026-08-01T10:15:00Z", idle_s=900
    ) is True


def test_extract_memories_passes_builtin_note_and_task_tools(tmp_path: Path) -> None:
    class FakeConnect:
        def __init__(self) -> None:
            self.seen_messages: list = []
            self.seen_tools: list = []

        async def chat(self, messages, tools=None):
            self.seen_messages.append(messages)
            self.seen_tools.append(tools)
            return ChatReply(
                content="",
                tool_calls=[
                    ToolCall(
                        id="c1",
                        name="memory_note",
                        arguments={"topic": "gift", "summary": "egg coffee"},
                    )
                ],
            )

    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    connect = FakeConnect()
    out = asyncio.run(
        jobs.extract_memories(
            connect, facade, "user likes egg coffee", bot_id="coder", chat="room-1"
        )
    )
    assert len(out["written"]) == 1
    assert connect.seen_messages and isinstance(connect.seen_messages[0][0], Message)
    tool_names = [t["function"]["name"] for t in (connect.seen_tools[0] or [])]
    assert tool_names == ["memory_note", "memory_task"]

    day, entry_id = out["written"][0].split("#")
    meta = next(
        parsed
        for line in (tmp_path / "memory" / f"{day}.md").read_text(encoding="utf-8").splitlines()
        if (parsed := parse_heading(line)) is not None and parsed.entry_id == entry_id
    )
    assert meta.bots == ("coder",)
    assert meta.chat == "room-1"


def test_extract_memories_failure_respects_strict_flag(tmp_path: Path) -> None:
    class BadConnect:
        async def chat(self, messages, tools=None):
            raise RuntimeError("provider down")

    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    assert asyncio.run(jobs.extract_memories(BadConnect(), facade, "hi")) == {"written": []}
    with pytest.raises(jobs.ExtractionError):
        asyncio.run(jobs.extract_memories(BadConnect(), facade, "hi", strict=True))


def test_apply_memory_tool_calls_ignores_invalid_and_unknown_tools(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    registry = sidecar_memory_tools(facade)
    out = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(id="x1", name="memory_forget", arguments={"memory_id": "2026-01-01#deadbeef"}),
                ToolCall(id="x2", name="memory_note", arguments={"topic": "", "summary": "bad"}),
                ToolCall(
                    id="x3",
                    name="memory_task",
                    arguments={"topic": "hallucinated", "summary": "s", "task": "task-99999999"},
                ),
                ToolCall(
                    id="x4",
                    name="memory_note",
                    arguments={"topic": "OS", "summary": "Fedora Bazzite"},
                ),
            ],
            bot_id="march7th",
            chat="room-m7",
        )
    )
    assert len(out["written"]) == 1
    day, entry_id = out["written"][0].split("#")
    meta = next(
        parsed
        for line in (tmp_path / "memory" / f"{day}.md").read_text(encoding="utf-8").splitlines()
        if (parsed := parse_heading(line)) is not None and parsed.entry_id == entry_id
    )
    assert meta.bots == ("march7th",)
    assert meta.title == "OS"


def test_apply_memory_tool_calls_updates_existing_task_and_groups_duplicate_new_tasks(
    tmp_path: Path,
) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    first = facade.remember(
        "step one", "alpha", importance=5, now=datetime(2026, 11, 1, 12, tzinfo=UTC)
    )
    catalog = [
        {
            "task_id": "task-aaaaaaaa",
            "title": "Goal",
            "latest_memory_id": first,
            "last_day": "2026-11-01",
        }
    ]
    registry = sidecar_memory_tools(facade)
    out = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="t1",
                    name="memory_task",
                    arguments={
                        "topic": "step two",
                        "summary": "beta",
                        "content": "- done: step one\n- processing: step two",
                        "task": "task-aaaaaaaa",
                    },
                )
            ],
            open_tasks=catalog,
        )
    )
    assert out["written"] == [first]
    day = first.split("#")[0]
    text = (tmp_path / "memory" / f"{day}.md").read_text(encoding="utf-8")
    assert text.count("## ") == 1
    meta = parse_heading(text.splitlines()[1])
    assert meta is not None and meta.task == "task-aaaaaaaa" and meta.status == "open"
    assert "beta" in text

    out2 = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="n1",
                    name="memory_task",
                    arguments={"topic": "Fix  Sink ", "summary": "one"},
                ),
                ToolCall(
                    id="n2",
                    name="memory_task",
                    arguments={"topic": "fix sink", "summary": "two", "status": "done"},
                ),
            ],
        )
    )
    assert len(out2["written"]) == 1
    day2 = out2["written"][0].split("#")[0]
    metas = [
        m
        for line in (tmp_path / "memory" / f"{day2}.md").read_text(encoding="utf-8").splitlines()
        if (m := parse_heading(line)) is not None
    ]
    assert len(metas) == 1
    assert metas[0].task and metas[0].task.startswith("task-")
    assert metas[0].status == "done"


def test_apply_memory_tool_calls_can_cancel_open_task_and_revise_same_day_note_inplace(
    tmp_path: Path,
) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    tid = facade.new_task_id()
    sid_task = facade.remember("Old migration", "Planned", task=tid, status="open", importance=5)
    sid_note = facade.append_other_journal(
        "Quy trình bản tin", "Bản nháp 1: gửi lúc 20h", chat="room-m7"
    )
    assert sid_note is not None
    catalog = [
        {"task_id": tid, "title": "Old migration", "latest_memory_id": sid_task, "last_day": sid_task.split("#")[0]}
    ]
    registry = sidecar_memory_tools(facade)
    out = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="c1",
                    name="memory_task",
                    arguments={
                        "topic": "Old migration",
                        "summary": "User cancelled the old migration plan",
                        "task": tid,
                        "status": "cancelled",
                    },
                ),
                ToolCall(
                    id="c2",
                    name="memory_note",
                    arguments={
                        "memory_id": sid_note,
                        "topic": "Quy trình bản tin",
                        "summary": "Bản chốt: gửi 4 dòng lúc 21h tối thứ Sáu",
                        "content": "",
                    },
                ),
            ],
            open_tasks=catalog,
            chat="room-m7",
        )
    )
    assert sid_task in out["written"]
    assert sid_note in out["written"]
    assert facade.tasks(status="open")["tasks"] == []
    assert [t["task_id"] for t in facade.tasks(status="cancelled")["tasks"]] == [tid]
    day = sid_note.split("#")[0]
    daily = (tmp_path / "memory" / f"{day}.md").read_text(encoding="utf-8")
    assert "Bản chốt: gửi 4 dòng lúc 21h tối thứ Sáu" in daily
    assert "Bản nháp 1" not in daily


def test_apply_memory_tool_calls_dedupes_habits_and_groups_other_journal(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    registry = sidecar_memory_tools(facade)
    out1 = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="a1",
                    name="memory_note",
                    arguments={"topic": "OS", "summary": "Máy chạy Fedora Bazzite"},
                ),
                ToolCall(
                    id="a2",
                    name="memory_note",
                    arguments={
                        "topic": "Tea",
                        "summary": "Uống trà sáng",
                        "habit": "uong tra sang",
                    },
                ),
            ],
            bot_id="coder",
            chat="room-1",
        )
    )
    out2 = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="b1",
                    name="memory_note",
                    arguments={"topic": "OS", "summary": "May chay Fedora Bazzite"},
                ),
                ToolCall(
                    id="b2",
                    name="memory_note",
                    arguments={"topic": "CI", "summary": "CI dùng Fedora container"},
                ),
                ToolCall(
                    id="b3",
                    name="memory_note",
                    arguments={
                        "topic": "Tea",
                        "summary": "Khẳng định thích trà sáng",
                        "habit": "Uống trà sáng",
                        "explicit": True,
                    },
                ),
            ],
            bot_id="coder",
            chat="room-1",
        )
    )
    assert len(out1["written"]) == 2
    assert out2["written"][0] == out1["written"][0]
    assert out2["written"][2] == out1["written"][1]
    assert out2["written"][1] not in set(out1["written"])
    day = out1["written"][0].split("#")[0]
    text = (tmp_path / "memory" / f"{day}.md").read_text(encoding="utf-8")
    metas = [m for line in text.splitlines() if (m := parse_heading(line)) is not None]
    assert len(metas) == 3
    assert text.count("Fedora Bazzite") == 1
    assert "CI dùng Fedora container" in text
    habit_meta = next(m for m in metas if m.kind == "habit")
    assert habit_meta.habit_explicit is True


def test_extraction_prompt_carries_language_lock_noise_filter_and_delta_rules() -> None:
    open_tasks = [
        {
            "task_id": "task-aaaaaaaa",
            "title": "Fix sink",
            "latest_memory_id": "2026-11-16#deadbeef",
            "last_day": "2026-11-16",
            "summary": "Bought washer",
        }
    ]
    today_entries = [
        {
            "memory_id": "2026-11-17#11111111",
            "title": "Tea",
            "kind": "habit",
            "habit": "uong tra",
            "body": "- likes morning tea",
        },
        {
            "memory_id": "2026-11-17#22222222",
            "title": "OS",
            "kind": None,
            "task": None,
            "body": "- Fedora Bazzite",
        },
    ]
    prompt = jobs.extraction_prompt(
        "hello",
        open_tasks=open_tasks,
        today_entries=today_entries,
        known_habits=["uong tra", "tra loi ngan"],
    )
    assert "Bought washer" in prompt
    assert "TODAY'S NOTES:" in prompt
    assert "TODAY'S CLOSED TASKS:" in prompt
    assert "2026-11-17#11111111" in prompt
    assert "Fedora Bazzite" in prompt
    assert "KNOWN HABIT LABELS: uong tra, tra loi ngan" in prompt
    assert "NEVER attach stable facts" in prompt
    assert "LANGUAGE:" in prompt
    assert "TWIN.md" in prompt
    assert "web-search" in prompt
    assert "recalled/cited from memory" in prompt
    assert "memory_id" in prompt
    assert '"bots":' not in prompt


def test_apply_memory_tool_calls_skips_recreating_task_closed_today(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    tid = facade.new_task_id()
    sid = facade.remember(
        "Dựng pipeline backup Postgres lên S3",
        "Hoàn thành 100%",
        task=tid,
        kind="checkpoint",
        status="done",
        importance=5,
        chat="thyca",
    )
    today = facade.today_entries(chat="thyca", reader="thyca")
    prompt = jobs.extraction_prompt("User: đóng task", today_entries=today)
    assert tid in prompt
    assert "TODAY'S CLOSED TASKS (ALREADY DONE/CANCELLED" in prompt

    registry = sidecar_memory_tools(facade)
    out = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="dup-done",
                    name="memory_task",
                    arguments={
                        "topic": "Dựng pipeline backup Postgres lên S3",
                        "summary": "Đã hoàn thành backup",
                        "status": "done",
                    },
                )
            ],
            bot_id="thyca",
            open_tasks=[],
            today_entries=today,
            chat="thyca",
        )
    )
    assert out["written"] == []
    assert [t["task_id"] for t in facade.tasks()["tasks"]] == [tid]
    assert sid in facade.today_entries(chat="thyca", reader="thyca")[0]["memory_id"]


def test_transcript_parts_skip_sidecars_and_keep_room_context() -> None:
    messages = [
        Message(
            role="assistant",
            content="x",
            ts="2026-08-01T10:00:00Z",
            meta={"kind": "compaction"},
        ),
        Message(role="user", content="remember this", ts="2026-08-01T10:01:00Z"),
        Message(
            role="user",
            content="Tin CÔNG KHAI",
            ts="2026-08-01T10:02:00Z",
            meta={"kind": "room_context", "room_cursor": 2, "room_fingerprint": "abc"},
        ),
    ]
    [part] = jobs.transcript_parts(messages)
    tail = part.text
    assert "remember this" in tail
    assert "CÔNG KHAI" in tail
    assert tail.count("[assistant") == 0


def test_transcript_parts_after_cursor_emit_delta_only() -> None:
    m1 = Message(role="user", content="old day 1", ts="2026-11-20T10:00:00Z")
    m2 = Message(role="assistant", content="ack day 1", ts="2026-11-20T10:01:00Z")
    m3 = Message(role="user", content="old day 2", ts="2026-11-23T10:00:00Z")
    m4 = Message(role="assistant", content="ack day 2", ts="2026-11-23T10:01:00Z")
    cursor = jobs.transcript_parts([m1, m2, m3, m4])[-1].cursor
    assert jobs.transcript_parts([m1, m2, m3, m4], after_cursor=cursor) == []

    m5 = Message(role="user", content="brand new today", ts="2026-11-25T09:00:00Z")
    [part] = jobs.transcript_parts([m1, m2, m3, m4, m5], after_cursor=cursor)
    tail = part.text
    assert "RECENT CONTEXT (ALREADY EXTRACTED — DO NOT RE-EXTRACT):" in tail
    assert "NEW TRANSCRIPT:" in tail
    ctx_part, new_part = tail.split("NEW TRANSCRIPT:", 1)
    assert "old day 1" not in tail
    assert "old day 2" in ctx_part and "ack day 2" in ctx_part
    assert "brand new today" in new_part
    assert "old day 2" not in new_part

    [after_compact] = jobs.transcript_parts([m5], after_cursor=cursor)
    assert "brand new today" in after_compact.text
    assert "RECENT CONTEXT" not in after_compact.text

    assert jobs.transcript_parts([m1, m2], after_cursor=cursor) == []


def test_apply_memory_tool_calls_matches_accent_and_punctuation_variants(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    tid_open = facade.new_task_id()
    sid_open = facade.remember(
        "Triển khai CI/CD",
        "Đang chuẩn bị pipeline",
        task=tid_open,
        kind="checkpoint",
        status="open",
        importance=5,
        chat="thyca",
    )
    tid_done = facade.new_task_id()
    facade.remember(
        "Dựng pipeline backup Postgres lên S3",
        "Hoàn tất 100%",
        task=tid_done,
        kind="checkpoint",
        status="done",
        importance=5,
        chat="thyca",
    )
    open_tasks = facade.tasks(status="open")["tasks"]
    today = facade.today_entries(chat="thyca", reader="thyca")
    registry = sidecar_memory_tools(facade)

    out = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="u1",
                    name="memory_task",
                    arguments={
                        "topic": "trien khai ci - cd",
                        "summary": "Đã chạy pass toàn bộ job CI",
                    },
                ),
                ToolCall(
                    id="d1",
                    name="memory_task",
                    arguments={
                        "topic": "Dung pipeline backup Postgres len S3",
                        "summary": "Đã hoàn thành backup",
                        "status": "done",
                    },
                ),
            ],
            bot_id="thyca",
            open_tasks=open_tasks,
            today_entries=today,
            chat="thyca",
        )
    )
    assert out["written"] == [sid_open]
    assert [t["task_id"] for t in facade.tasks(status="open")["tasks"]] == [tid_open]
    assert [t["task_id"] for t in facade.tasks(status="done")["tasks"]] == [tid_done]
    assert "pass toàn bộ job CI" in facade.tasks(status="open")["tasks"][0]["summary"]


def test_extract_memories_resolves_near_duplicate_task_and_habit_in_followup(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    tid = facade.new_task_id()
    facade.remember(
        "Dựng pipeline backup Postgres lên S3",
        "Đang cấu hình lịch chạy đêm",
        task=tid,
        kind="checkpoint",
        status="open",
        importance=5,
        bots=["thyca"],
        chat="thyca",
    )
    habit_sid = facade.record_habit_entry(
        "Trà",
        "Uống trà buổi sáng",
        habit="uống trà buổi sáng",
        bots=["thyca"],
        chat="thyca",
    )
    open_tasks = facade.tasks(status="open")["tasks"]
    today = facade.today_entries(chat="thyca", reader="thyca")

    class TwoRoundConnect:
        def __init__(self) -> None:
            self.prompts: list[str] = []

        async def chat(self, messages, tools=None):
            prompt = messages[-1].content or ""
            self.prompts.append(prompt)
            if len(self.prompts) == 1:
                return ChatReply(
                    content="",
                    tool_calls=[
                        ToolCall(
                            id="ok1",
                            name="memory_note",
                            arguments={"topic": "Server", "summary": "Cổng nội bộ 8088"},
                        ),
                        ToolCall(
                            id="dup-t",
                            name="memory_task",
                            arguments={
                                "topic": "Backup Postgres lên S3",
                                "summary": "Đã hoàn tất script upload S3",
                            },
                        ),
                        ToolCall(
                            id="dup-h",
                            name="memory_note",
                            arguments={
                                "topic": "Trà",
                                "summary": "Vẫn giữ thói quen uống trà sáng",
                                "habit": "trà buổi sáng",
                                "explicit": True,
                            },
                        ),
                    ],
                )
            assert tid in prompt
            assert "uống trà buổi sáng" in prompt
            return ChatReply(
                content="",
                tool_calls=[
                    ToolCall(
                        id="fix-t",
                        name="memory_task",
                        arguments={
                            "task": tid,
                            "summary": "Đã hoàn tất script upload S3",
                        },
                    ),
                    ToolCall(
                        id="fix-h",
                        name="memory_note",
                        arguments={
                            "topic": "Trà",
                            "summary": "Vẫn giữ thói quen uống trà sáng",
                            "habit": "uống trà buổi sáng",
                            "explicit": True,
                        },
                    ),
                ],
            )

    connect = TwoRoundConnect()
    out = asyncio.run(
        jobs.extract_memories(
            connect,
            facade,
            "User: xong script upload S3 rồi, sáng vẫn uống trà",
            bot_id="thyca",
            open_tasks=open_tasks,
            today_entries=today,
            known_habits=["uống trà buổi sáng"],
            chat="thyca",
        )
    )
    assert len(connect.prompts) == 2
    assert len(out["written"]) == 3
    assert habit_sid in out["written"]
    open_after = facade.tasks(status="open")["tasks"]
    assert len(open_after) == 1
    assert open_after[0]["task_id"] == tid
    assert "script upload S3" in open_after[0]["summary"]


def test_extract_memories_round2_updates_intra_batch_and_handler_discovered_tasks(
    tmp_path: Path,
) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    preexisting_tid = facade.new_task_id()
    facade.remember(
        "Tối ưu hiệu năng truy vấn SQLite",
        "Đang đo benchmark FTS5",
        task=preexisting_tid,
        kind="checkpoint",
        status="open",
        importance=5,
        bots=["thyca"],
        chat="thyca",
    )

    class IntraBatchAndStaleConnect:
        def __init__(self) -> None:
            self.prompts: list[str] = []

        async def chat(self, messages, tools=None):
            prompt = messages[-1].content or ""
            self.prompts.append(prompt)
            if len(self.prompts) == 1:
                return ChatReply(
                    content="",
                    tool_calls=[
                        ToolCall(
                            id="r1-new",
                            name="memory_task",
                            arguments={
                                "topic": "Dựng pipeline backup Postgres lên S3",
                                "summary": "Bước 1: tạo bucket",
                            },
                        ),
                        ToolCall(
                            id="r1-intra",
                            name="memory_task",
                            arguments={
                                "topic": "Backup Postgres lên S3",
                                "summary": "Bước 2: xong script pg_dump",
                            },
                        ),
                        ToolCall(
                            id="r1-stale",
                            name="memory_task",
                            arguments={
                                "topic": "Tối ưu truy vấn SQLite",
                                "summary": "Đã thêm index cho bảng chunks",
                            },
                        ),
                    ],
                )
            assert "(last_day=?)" not in prompt
            assert preexisting_tid in prompt
            minted_tid = next(
                t["task_id"]
                for t in facade.tasks(status="open")["tasks"]
                if t["task_id"] != preexisting_tid
            )
            assert minted_tid in prompt
            return ChatReply(
                content="",
                tool_calls=[
                    ToolCall(
                        id="r2-intra",
                        name="memory_task",
                        arguments={
                            "task": minted_tid,
                            "summary": "Bước 2: xong script pg_dump",
                        },
                    ),
                    ToolCall(
                        id="r2-stale",
                        name="memory_task",
                        arguments={
                            "task": preexisting_tid,
                            "summary": "Đã thêm index cho bảng chunks",
                        },
                    ),
                ],
            )

    connect = IntraBatchAndStaleConnect()
    out = asyncio.run(
        jobs.extract_memories(
            connect,
            facade,
            "User: tạo bucket + xong pg_dump + thêm index SQLite",
            bot_id="thyca",
            open_tasks=[],
            chat="thyca",
        )
    )
    assert len(connect.prompts) == 2
    assert len(out["written"]) == 2
    by_title = {t["title"]: t for t in facade.tasks(status="open")["tasks"]}
    assert len(by_title) == 2
    assert "pg_dump" in by_title["Dựng pipeline backup Postgres lên S3"]["summary"]
    assert "index cho bảng chunks" in by_title["Tối ưu hiệu năng truy vấn SQLite"]["summary"]


def test_apply_memory_tool_calls_respects_force_new_on_exact_title(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    tid = facade.new_task_id()
    facade.remember(
        "Triển khai CI/CD",
        "Đợt 1",
        task=tid,
        kind="checkpoint",
        status="open",
        importance=5,
        bots=["thyca"],
        chat="thyca",
    )
    open_tasks = facade.tasks(status="open")["tasks"]
    registry = sidecar_memory_tools(facade)
    out = asyncio.run(
        jobs.apply_memory_tool_calls(
            registry,
            [
                ToolCall(
                    id="f1",
                    name="memory_task",
                    arguments={
                        "topic": "Triển khai CI/CD",
                        "summary": "Đợt 2 tách riêng",
                        "force_new": True,
                    },
                )
            ],
            bot_id="thyca",
            open_tasks=open_tasks,
            chat="thyca",
        )
    )
    assert len(out["written"]) == 1
    assert len(facade.tasks(status="open")["tasks"]) == 2


def _live_talk(app, bot_id: str, room_id: str) -> ConversationManager:
    internal = app._runtime.internal_conversation(bot_id, room_id)
    window = app._runtime._window_for_room(room_id)
    manager = ConversationManager(
        store=app._runtime._canonical_store(bot_id, window, internal.conversation_id)
    )
    manager.load(internal.conversation_id)
    return manager


def _now_stamp(offset_s: int = 0) -> str:
    return (datetime.now(UTC) + timedelta(seconds=offset_s)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _seed_live_rows(app, bot_id: str, room_id: str, count: int, size: int) -> None:
    manager = _live_talk(app, bot_id, room_id)
    start = len(manager.current.messages)
    for number in range(start, start + count):
        marker = f"MARK-{number} "
        manager.append(
            Message(
                role="user" if number % 2 == 0 else "assistant",
                content=marker + "x" * (size - len(marker)),
                ts=_now_stamp(number - 100),
            )
        )


def _talk_messages(app, bot_id: str, room_id: str) -> list[Message]:
    return list(_live_talk(app, bot_id, room_id).current.messages)


def _binding_cursor(app, bot_id: str, room_id: str):
    return app._runtime.workspaces.store.get_binding(bot_id, room_id).memory_cursor


def _extract_prompts(model: Model) -> list[str]:
    return [p for p in model.prompts if p.startswith("You extract durable memories")]


def _new_text(prompt: str) -> str:
    return prompt.split("\n\nTRANSCRIPT:\n", 1)[1].split("\n\nNEW TRANSCRIPT:\n", 1)[-1]


def _bot_key(app, bot_id: str, room_id: str) -> str:
    internal_id = app._runtime.internal_conversation(bot_id, room_id).conversation_id
    return f"{bot_id}:{internal_id}"


def test_not_idle_talk_with_less_than_one_full_part_is_not_read(tmp_path: Path) -> None:
    model = Model()
    app = open_app(tmp_path, model)
    try:
        room = app.bot_dm("thyca")["conversation_id"]
        _seed_live_rows(app, "thyca", room, count=1, size=11_000)
        messages = _talk_messages(app, "thyca", room)
        assert jobs.transcript_parts(messages)
        assert jobs.full_parts(messages) == []

        report = app.sweep_idle_conversations()

        assert report["bots"] == {}
        assert _extract_prompts(model) == []
        assert _binding_cursor(app, "thyca", room) is None
    finally:
        app.shutdown()


def test_not_idle_talk_reads_full_parts_once_then_idle_reads_the_rest(tmp_path: Path) -> None:
    model = Model()
    app = open_app(tmp_path, model)
    try:
        room = app.bot_dm("thyca")["conversation_id"]
        _seed_live_rows(app, "thyca", room, count=6, size=7_000)
        messages = _talk_messages(app, "thyca", room)
        full = jobs.full_parts(messages)
        tail = jobs.transcript_parts(messages)[len(full):]
        assert len(full) >= 2 and tail
        expected_full = [part.text.split("\n\nNEW TRANSCRIPT:\n")[-1] for part in full]

        first = app.sweep_idle_conversations()["bots"][_bot_key(app, "thyca", room)]
        prompts_after_first = _extract_prompts(model)

        assert first == {"read_ahead": True}
        assert [_new_text(p) for p in prompts_after_first] == expected_full
        assert _binding_cursor(app, "thyca", room) == full[-1].cursor
        assert app._background_jobs._idle_swept == {}
        assert app._runtime._reinject_pending == set()

        second = app.sweep_idle_conversations()["bots"]
        assert second == {}
        assert _extract_prompts(model) == prompts_after_first

        model.prompts.clear()
        idle_entry = app.sweep_idle_conversations(idle_s=0)["bots"][_bot_key(app, "thyca", room)]
        rest = [_new_text(p) for p in _extract_prompts(model)]

        assert idle_entry.get("read_ahead") is not True
        assert rest
        after_idle = "\n".join(rest)
        for part in tail:
            new_lines = part.text.split("\n\nNEW TRANSCRIPT:\n")[-1]
            for line in new_lines.splitlines():
                assert line in after_idle
        for line in "\n".join(expected_full).splitlines():
            assert line not in after_idle

        model.prompts.clear()
        app.sweep_idle_conversations(idle_s=0)
        assert _extract_prompts(model) == []
    finally:
        app.shutdown()


def test_a_waiting_turn_stops_read_ahead_after_the_current_part(tmp_path: Path) -> None:
    entered = threading.Event()
    release = threading.Event()

    class BlockingModel(Model):
        async def chat(self, messages, tools=None) -> object:
            prompt = "\n".join(str(message.content or "") for message in messages)
            if prompt.startswith("You extract durable memories") and not entered.is_set():
                entered.set()
                await asyncio.to_thread(release.wait, 10)
            return await super().chat(messages, tools)

    model = BlockingModel()
    app = open_app(tmp_path, model)
    try:
        room = app.bot_dm("thyca")["conversation_id"]
        _seed_live_rows(app, "thyca", room, count=6, size=7_000)
        messages = _talk_messages(app, "thyca", room)
        full = jobs.full_parts(messages)
        assert len(full) >= 3

        swept: list[dict] = []
        thread = threading.Thread(
            target=lambda: swept.append(app.sweep_idle_conversations()["bots"]),
            daemon=True,
        )
        thread.start()
        assert entered.wait(10)
        turn_thread = threading.Thread(
            target=lambda: app.turn(room, "xin chào giữa chừng"), daemon=True
        )
        turn_thread.start()
        deadline = time.monotonic() + 10
        while not app._runtime.workspaces.wanted("thyca") and time.monotonic() < deadline:
            time.sleep(0.01)
        release.set()
        thread.join(timeout=10)
        turn_thread.join(timeout=10)

        assert not thread.is_alive() and not turn_thread.is_alive()
        assert swept == [{_bot_key(app, "thyca", room): {"read_ahead": True, "turn_waiting": True}}]
        first_prompts = _extract_prompts(model)
        assert 1 <= len(first_prompts) < len(full)
        read_texts = [_new_text(p) for p in first_prompts]
        all_parts = jobs.transcript_parts(messages)
        assert read_texts == [
            part.text.split("\n\nNEW TRANSCRIPT:\n")[-1]
            for part in all_parts[: len(read_texts)]
        ]
        done_cursor = all_parts[len(read_texts) - 1].cursor
        assert _binding_cursor(app, "thyca", room) == done_cursor
        remaining = [
            part.text.split("\n\nNEW TRANSCRIPT:\n")[-1]
            for part in jobs.full_parts(messages, after_cursor=done_cursor)
        ]

        model.prompts.clear()
        after = app.sweep_idle_conversations()["bots"]
        next_prompts = _extract_prompts(model)

        assert next(iter(after.values())) == {"read_ahead": True}
        assert [_new_text(p) for p in next_prompts] == remaining
    finally:
        release.set()
        app.shutdown()


def test_a_failing_model_reports_error_and_keeps_cursor_before_failed_part(tmp_path: Path) -> None:
    calls = 0

    def answer(prompt: str):
        nonlocal calls
        if prompt.startswith("You extract durable memories"):
            calls += 1
            if calls == 2:
                return RuntimeError("provider down")
        return "vâng ạ"

    model = Model(answer)
    app = open_app(tmp_path, model)
    try:
        room = app.bot_dm("thyca")["conversation_id"]
        _seed_live_rows(app, "thyca", room, count=6, size=7_000)
        messages = _talk_messages(app, "thyca", room)
        full = jobs.full_parts(messages)
        assert len(full) >= 2

        entry = app.sweep_idle_conversations()["bots"][_bot_key(app, "thyca", room)]

        assert entry["read_ahead"] is True
        assert entry["error"] == "ExtractionError"
        assert "turn_waiting" not in entry and "compacted" not in entry
        assert calls == 2
        assert _binding_cursor(app, "thyca", room) == full[0].cursor
        last_line = full[1].text.split("\n\nNEW TRANSCRIPT:\n")[-1].splitlines()[-1]
        assert last_line not in _new_text(_extract_prompts(model)[0])
        assert last_line in _new_text(_extract_prompts(model)[1])
    finally:
        app.shutdown()

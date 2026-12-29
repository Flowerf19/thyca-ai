"""AgentLoop tests — TASK-321 verification."""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field, replace
from pathlib import Path

from thyca.agents.act import Act
from thyca.agents.assemble import Assemble
from thyca.agents.events import TurnEvent
from thyca.agents.loop import AgentLoop, _delta_callback
from thyca.agents.observe import Observe
from thyca.agents.reply import ContentDelta
from thyca.agents.think import ChatReply, Think
from thyca.agents.thinking import ThinkingDelta
from thyca.bots.runtime.runner import _aggregate_turn_meta, _aggregate_turn_rounds
from thyca.bots.timeline import CanonicalConversationStore, WorkspaceTimeline
from thyca.configs import LimitsCfg, PricingCfg
from thyca.conversations.runtime import ConversationManager, calibration_factor
from thyca.core.channel import WindowRef
from thyca.core.protocol import Message, ToolCall, ToolResult
from thyca.memories.active import ActiveSnapshot
from thyca.memories.facade import MemoryFacade
from thyca.tools.gateway import ToolGateway
from thyca.tools.memory_tools import register_memory_tools
from thyca.tools.registry import ToolRegistry
from thyca.tools.task_store import TaskStore


def _canonical_manager(root: Path, limits=None) -> ConversationManager:

    timeline = WorkspaceTimeline(root, "thyca")
    window = WindowRef(
        window_id="thyca", channel_id="webui", kind="dm", participants=("thyca",))
    conversation_id = "2026-01-01T00-00-00_ab12"
    store = CanonicalConversationStore(
        root / "bots" / "thyca" / "sessions",
        timeline=timeline, window=window, conversation_id=conversation_id)
    manager = ConversationManager(store=store, limits=limits)
    manager.load(conversation_id)
    return manager


@dataclass
class FakeLLM:
    replies: list[ChatReply]
    events: list[str] = field(default_factory=list)
    requests: list[list[Message]] = field(default_factory=list)

    async def chat(self, messages: list[Message], tools: list | None = None) -> ChatReply:
        self.events.append("chat")
        self.requests.append(list(messages))
        if not self.replies:
            raise AssertionError("FakeLLM queue is empty")
        return self.replies.pop(0)


@dataclass
class FakeDispatcher:
    results: dict[str, ToolResult]
    delays: dict[str, float] = field(default_factory=dict)
    calls: list[ToolCall] = field(default_factory=list)
    completed: list[str] = field(default_factory=list)

    async def submit(self, call: ToolCall) -> ToolResult:
        self.calls.append(call)
        await asyncio.sleep(self.delays.get(call.id, 0))
        self.completed.append(call.id)
        return self.results[call.id]


def _wrap_compaction(manager: ConversationManager, events: list[str]) -> None:
    original = manager.compact_if_needed

    def compact(**kwargs) -> bool:
        events.append("compact")
        return original(**kwargs)

    manager.compact_if_needed = compact  # type: ignore[method-assign] -- reason: test spy method replacement


def _load_messages(tmp_path: Path, conversation_id: str) -> list[Message]:
    return _canonical_manager(tmp_path).load(conversation_id).messages


def _loop(
    manager: ConversationManager,
    llm: FakeLLM,
    dispatcher: FakeDispatcher,
    *,
    loop_max: int = 3,
) -> AgentLoop:
    return AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(dispatcher),
        observe=Observe(manager),
        loop_max=loop_max,
    )


def test_text_only_event_order_and_persist_unchanged(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    llm = FakeLLM([ChatReply(content="hello back")])
    dispatcher = FakeDispatcher({})
    events: list[TurnEvent] = []

    assert (
        asyncio.run(_loop(manager, llm, dispatcher).run("hello", event_sink=events.append))
        == "hello back"
    )
    assert [(event.type, event.round, event.tool_count) for event in events] == [
        ("turn.accepted", None, None),
        ("llm.started", 1, None),
        ("llm.finished", 1, 0),
    ]
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [(message.role, message.content) for message in messages] == [
        ("user", "hello"),
        ("assistant", "hello back"),
    ]


def test_tool_round_then_text_emits_round_and_tool_events(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    call = ToolCall(id="call-1", name="echo", arguments={"value": "x"})
    llm = FakeLLM(
        [
            ChatReply(content=None, tool_calls=[call]),
            ChatReply(content="finished"),
        ]
    )
    dispatcher = FakeDispatcher(
        {"call-1": ToolResult(tool_call_id="call-1", name="echo", content="x")}
    )
    events: list[TurnEvent] = []

    assert (
        asyncio.run(_loop(manager, llm, dispatcher).run("use echo", event_sink=events.append))
        == "finished"
    )
    assert [(event.type, event.round, event.tool_count) for event in events] == [
        ("turn.accepted", None, None),
        ("llm.started", 1, None),
        ("llm.finished", 1, 1),
        ("tool.started", 1, None),
        ("tool.finished", 1, None),
        ("llm.started", 2, None),
        ("llm.finished", 2, 0),
    ]
    started, finished = events[3:5]
    assert (started.type, started.round, started.call_id, started.name) == (
        "tool.started",
        1,
        "call-1",
        "echo",
    )
    assert (finished.type, finished.round, finished.call_id, finished.name, finished.ok) == (
        "tool.finished",
        1,
        "call-1",
        "echo",
        True,
    )
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [message.role for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert messages[-1].content == "finished"


def test_loop_limit_marker_is_not_a_second_model_call(tmp_path: Path) -> None:
    call = ToolCall(id="call-1", name="echo", arguments={})

    class SlowLLM(FakeLLM):
        async def chat(self, messages, tools=None):
            await asyncio.sleep(0.01)
            return await super().chat(messages, tools)

    llm = SlowLLM([
        ChatReply(
            content=None,
            tool_calls=[call],
            model="m",
            usage={"prompt_tokens": 11, "completion_tokens": 2},
        )
    ])
    dispatcher = FakeDispatcher({
        "call-1": ToolResult(tool_call_id="call-1", name="echo", content="result")
    })
    manager = _canonical_manager(tmp_path)
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(dispatcher),
        observe=Observe(manager),
        loop_max=1,
        model="m",
        pricing={"m": PricingCfg(input=909.09, cache=0, output=0)},
    )
    assert asyncio.run(loop.run("stop after one")) == "loop limit reached"


    rows = manager.current.messages
    actual, marker = rows[1], rows[-1]
    assert marker.content == "loop limit reached"
    assert marker.meta["status"] == "loop_limit"
    model, usage, cost, latency, requests, tool_calls = _aggregate_turn_meta(rows)
    assert model == "m"
    assert usage == {"prompt_tokens": 11, "completion_tokens": 2}
    assert cost == 0.01
    assert latency == actual.meta["latency_ms"] > 0
    assert requests == 1
    assert tool_calls == 1
    assert _aggregate_turn_rounds(rows) == 1


def test_loop_max_emits_no_finished_for_skipped_round(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    call = ToolCall(id="call-1", name="echo")
    llm = FakeLLM([ChatReply(content=None, tool_calls=[call])])
    dispatcher = FakeDispatcher(
        {"call-1": ToolResult(tool_call_id="call-1", name="echo", content="result")}
    )
    events: list[TurnEvent] = []

    assert (
        asyncio.run(_loop(manager, llm, dispatcher, loop_max=1).run(
            "stop after one", event_sink=events.append
        ))
        == "loop limit reached"
    )
    assert [(event.type, event.round, event.tool_count) for event in events] == [
        ("turn.accepted", None, None),
        ("llm.started", 1, None),
        ("llm.finished", 1, 1),
        ("tool.started", 1, None),
        ("tool.finished", 1, None),
    ]
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [message.role for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert messages[-1].content == "loop limit reached"


def test_sink_raise_fails_open_turn_still_persists(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    llm = FakeLLM([ChatReply(content="hello back")])
    dispatcher = FakeDispatcher({})

    def boom(_event: TurnEvent) -> None:
        raise RuntimeError("sink exploded")

    assert (
        asyncio.run(_loop(manager, llm, dispatcher).run("hello", event_sink=boom))
        == "hello back"
    )
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [(message.role, message.content) for message in messages] == [
        ("user", "hello"),
        ("assistant", "hello back"),
    ]


def test_text_only_compacts_before_chat_and_persists_user_and_assistant(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    events: list[str] = []
    _wrap_compaction(manager, events)
    llm = FakeLLM([ChatReply(content="hello back")], events=events)
    dispatcher = FakeDispatcher({})

    assert asyncio.run(_loop(manager, llm, dispatcher).run("hello")) == "hello back"
    assert events == ["compact", "chat"]
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [(message.role, message.content) for message in messages] == [
        ("user", "hello"),
        ("assistant", "hello back"),
    ]


def test_one_tool_round_then_text_persists_complete_round(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    call = ToolCall(id="call-1", name="echo", arguments={"value": "x"})
    llm = FakeLLM(
        [
            ChatReply(content=None, tool_calls=[call]),
            ChatReply(content="finished"),
        ]
    )
    dispatcher = FakeDispatcher(
        {"call-1": ToolResult(tool_call_id="call-1", name="echo", content="x")}
    )

    assert asyncio.run(_loop(manager, llm, dispatcher).run("use echo")) == "finished"

    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [message.role for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert messages[1].content == ""
    assert messages[1].tool_calls == [call]
    assert messages[2].tool_call_id == "call-1"
    assert messages[2].content == "x"
    assert messages[3].content == "finished"
    assert llm.requests[1] == messages[:3]


def test_two_tool_calls_persist_results_in_declaration_order(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    first = ToolCall(id="first", name="slow")
    second = ToolCall(id="second", name="fast")
    llm = FakeLLM(
        [
            ChatReply(content="working", tool_calls=[first, second]),
            ChatReply(content="done"),
        ]
    )
    dispatcher = FakeDispatcher(
        {
            "first": ToolResult(tool_call_id="first", name="slow", content="one"),
            "second": ToolResult(tool_call_id="second", name="fast", content="two"),
        },
        delays={"first": 0.02, "second": 0},
    )

    assert asyncio.run(_loop(manager, llm, dispatcher).run("run both")) == "done"

    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [message.tool_call_id for message in messages if message.role == "tool"] == [
        "first",
        "second",
    ]
    assert dispatcher.completed == ["second", "first"]


def test_loop_max_persists_limit_message_without_second_chat(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    call = ToolCall(id="call-1", name="echo")
    llm = FakeLLM([ChatReply(content=None, tool_calls=[call])])
    dispatcher = FakeDispatcher(
        {"call-1": ToolResult(tool_call_id="call-1", name="echo", content="result")}
    )

    assert asyncio.run(_loop(manager, llm, dispatcher, loop_max=1).run("stop after one")) == (
        "loop limit reached"
    )

    assert len(llm.requests) == 1
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [message.role for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert messages[-1].content == "loop limit reached"


def test_parse_error_is_returned_as_tool_error_without_dispatch(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    call = ToolCall(id="bad-call", name="echo", parse_error="invalid arguments")
    llm = FakeLLM(
        [
            ChatReply(content=None, tool_calls=[call]),
            ChatReply(content="recovered"),
        ]
    )
    dispatcher = FakeDispatcher({})

    assert asyncio.run(_loop(manager, llm, dispatcher).run("bad tool call")) == "recovered"

    assert dispatcher.calls == []
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert messages[2].role == "tool"
    assert messages[2].tool_call_id == "bad-call"
    assert messages[2].content == "invalid arguments"


def test_persists_usage_cost_and_config_model_when_reply_omits_model(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    usage = {
        "prompt_tokens": 100,
        "cached_tokens": 20,
        "completion_tokens": 10,
        "total_tokens": 110,
    }
    llm = FakeLLM([ChatReply(content="hello back", usage=usage, finish_reason="stop")])
    dispatcher = FakeDispatcher({})
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(dispatcher),
        observe=Observe(manager),
        loop_max=3,
        model="gpt-4o-mini",
        pricing={"gpt-4o-mini": PricingCfg(input=0.15, cache=0.075, output=0.60)},
    )

    assert asyncio.run(loop.run("hello")) == "hello back"

    messages = _load_messages(tmp_path, conversation.conversation_id)
    meta = messages[-1].meta
    assert meta is not None
    assert meta["model"] == "gpt-4o-mini"
    assert meta["usage"] == usage
    assert meta["cost_usd"] == round((80 * 0.15 + 20 * 0.075 + 10 * 0.60) / 1_000_000, 6)
    assert isinstance(meta["latency_ms"], int)
    assert meta["kind"] == "llm"
    assert meta["round"] == 1


def test_unknown_model_persists_usage_without_cost(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    usage = {"prompt_tokens": 8, "cached_tokens": 0, "completion_tokens": 2, "total_tokens": 10}
    llm = FakeLLM([ChatReply(content="ok", usage=usage)])
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(FakeDispatcher({})),
        observe=Observe(manager),
        loop_max=3,
        model="foo/bar",
    )

    assert asyncio.run(loop.run("hello")) == "ok"

    meta = _load_messages(tmp_path, conversation.conversation_id)[-1].meta
    assert meta["model"] == "foo/bar"
    assert meta["usage"] == usage
    assert "cost_usd" not in meta


def test_tool_round_persists_tool_latency(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    call = ToolCall(id="call-1", name="echo", arguments={"value": "x"})
    llm = FakeLLM(
        [
            ChatReply(content=None, tool_calls=[call]),
            ChatReply(content="finished"),
        ]
    )
    dispatcher = FakeDispatcher(
        {"call-1": ToolResult(tool_call_id="call-1", name="echo", content="x")}
    )

    assert asyncio.run(_loop(manager, llm, dispatcher).run("use echo")) == "finished"

    messages = _load_messages(tmp_path, conversation.conversation_id)
    tool = messages[2]
    assert tool.role == "tool"
    assert tool.meta is not None
    assert isinstance(tool.meta["latency_ms"], int)
    assert tool.meta["round"] == 1


def test_reasoning_persists_without_thinking_events(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    llm = FakeLLM([ChatReply(content="hello back", reasoning="because")])
    events: list = []

    assert (
        asyncio.run(_loop(manager, llm, FakeDispatcher({})).run("hello", event_sink=events.append))
        == "hello back"
    )
    assert [event.type for event in events] == ["turn.accepted", "llm.started", "llm.finished"]
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert messages[-1].content == "hello back"
    assert messages[-1].reasoning == "because"


def test_on_reasoning_emits_thinking_deltas(tmp_path: Path) -> None:

    @dataclass
    class StreamingLLM:
        async def chat(self, messages, tools=None, on_reasoning=None):
            if on_reasoning:
                on_reasoning("First ")
                on_reasoning("check")
            return ChatReply(content="ok", reasoning="First check")

    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    events: list = []
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(StreamingLLM()),
        act=Act(FakeDispatcher({})),
        observe=Observe(manager),
        loop_max=3,
    )
    assert asyncio.run(loop.run("hello", event_sink=events.append)) == "ok"
    thinking = [event for event in events if isinstance(event, ThinkingDelta)]
    assert [event.to_dict() for event in thinking] == [
        {"type": "llm.thinking", "round": 1, "delta": "First "},
        {"type": "llm.thinking", "round": 1, "delta": "check"},
    ]
    assert _load_messages(tmp_path, conversation.conversation_id)[-1].reasoning == "First check"


def test_persist_user_false_does_not_append_user(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    manager.append(Message(role="user", content="hello"))
    llm = FakeLLM([ChatReply(content="again")])
    events: list[TurnEvent] = []

    assert (
        asyncio.run(
            _loop(manager, llm, FakeDispatcher({})).run(
                "ignored", event_sink=events.append, persist_user=False
            )
        )
        == "again"
    )
    assert [event.type for event in events] == [
        "turn.accepted",
        "llm.started",
        "llm.finished",
    ]
    messages = _load_messages(tmp_path, conversation.conversation_id)
    assert [(message.role, message.content) for message in messages] == [
        ("user", "hello"),
        ("assistant", "again"),
    ]
    assert [message.content for message in llm.requests[0] if message.role == "user"] == [
        "hello"
    ]


def test_over_cap_turn_sends_compacted_history(tmp_path: Path) -> None:

    manager = _canonical_manager(tmp_path, LimitsCfg(contextTokens=32000))
    conversation = manager.current
    for i in range(10):
        manager.append(Message(role="user", content=f"old-{i}-" + "x" * 8000))
        manager.append(Message(role="assistant", content=f"reply-{i}-" + "y" * 8000))
    llm = FakeLLM([ChatReply(content="ok")])

    assert asyncio.run(_loop(manager, llm, FakeDispatcher({})).run("new question")) == "ok"

    request = llm.requests[0]
    assert request[-1] == Message(role="user", content="new question", ts=request[-1].ts)
    assert all("old-0-" not in (message.content or "") for message in request)
    assert len(request) < 21
    stored = _load_messages(tmp_path, conversation.conversation_id)
    assert stored[0].role == "system" and "compaction" in (stored[0].content or "")


def test_x23_single_delta_callback_routes_by_class() -> None:

    assert _delta_callback(None, 1, ContentDelta) is None
    seen: list = []
    on_r = _delta_callback(seen.append, 2, ThinkingDelta)
    on_c = _delta_callback(seen.append, 3, ContentDelta)
    assert on_r is not None and on_c is not None
    on_r("")
    on_r("t")
    on_c("c")
    assert [item.to_dict() for item in seen] == [
        {"type": "llm.thinking", "round": 2, "delta": "t"},
        {"type": "llm.content", "round": 3, "delta": "c"},
    ]


def test_loop_records_raw_estimate_beside_usage(tmp_path: Path) -> None:
    manager = _canonical_manager(tmp_path)
    conversation = manager.current
    llm = FakeLLM(
        [ChatReply(content="ok", usage={"prompt_tokens": 12}, model="m")]
    )
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(FakeDispatcher({})),
        observe=Observe(manager),
        loop_max=3,
        model="m",
        context_tokens=100_000,
    )
    assert asyncio.run(loop.run("hello")) == "ok"
    assistant = _load_messages(tmp_path, conversation.conversation_id)[-1]
    assert assistant.meta["usage"]["prompt_tokens"] == 12
    estimate = assistant.meta["estimate_tokens"]
    assert isinstance(estimate, int) and estimate > 0

    factor = calibration_factor([assistant], model="m")
    assert factor == 12 / estimate


def test_loop_injects_context_budget_signal(tmp_path: Path) -> None:

    manager = _canonical_manager(tmp_path)
    manager.append(Message(role="user", content="x" * 330_000))
    manager.append(
        Message(
            role="assistant",
            content="",
            tool_calls=[
                ToolCall(
                    id="call-1",
                    name="memory_task",
                    arguments={
                        "topic": "Goal",
                        "summary": "State",
                        "task": "task-1234abcd",
                    },
                )
            ],
            meta={"usage": {"prompt_tokens": 83_000}},
        )
    )
    manager.append(
        Message(
            role="tool",
            content='{"conversation_id": "2026-10-19#abc", "task_id": "task-1234abcd"}',
            tool_call_id="call-1",
        )
    )
    llm = FakeLLM([ChatReply(content="ok")])
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(FakeDispatcher({})),
        observe=Observe(manager),
        loop_max=3,
        context_tokens=100_000,
    )

    assert (
        asyncio.run(
            loop.run("next", hot=ActiveSnapshot(soul="s", user="u", today="t"))
        )
        == "ok"
    )
    system = llm.requests[0][0]
    assert system.role == "system"
    assert "<context_budget>" not in (system.content or "")
    user = llm.requests[0][-1]
    assert "<context_budget>" in (user.content or "")
    assert "state=prepare" in (user.content or "")
    assert "checkpoint=recorded" in (user.content or "")


def test_loop_context_budget_warns_before_backstop(tmp_path: Path) -> None:

    manager = _canonical_manager(tmp_path)
    manager.append(Message(role="user", content="x" * 6500))
    manager.append(Message(role="assistant", content="y" * 4500))
    llm = FakeLLM([ChatReply(content="ok")])
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(FakeDispatcher({})),
        observe=Observe(manager),
        loop_max=3,
        context_tokens=4100,
    )

    assert (
        asyncio.run(
            loop.run("next", hot=ActiveSnapshot(soul="s", user="u", today="t"))
        )
        == "ok"
    )
    signal = llm.requests[0][-1].content or ""
    assert "checkpoint=none" in signal
    assert "state=prepare" in signal or "state=mandatory" in signal
    assert "Checkpoint" in signal


def test_loop_checkpoint_tool_call_is_seen_next_turn(tmp_path: Path) -> None:


    manager = _canonical_manager(tmp_path)
    manager.append(Message(role="user", content="x" * 330_000))
    conversation = manager.current
    facade = MemoryFacade(tmp_path / "home", timezone_name="Asia/Ho_Chi_Minh")
    registry = ToolRegistry()
    register_memory_tools(registry, facade)
    gateway = ToolGateway(registry, TaskStore())
    call = ToolCall(
        id="cp-1",
        name="memory_task",
        arguments={
            "topic": "Goal",
            "summary": "Done A; next B",
        },
    )
    llm = FakeLLM([
        ChatReply(
            content=None,
            tool_calls=[call],
            usage={"prompt_tokens": 83_000},
            model="m",
        ),
        ChatReply(content="saved"),
        ChatReply(content="continued"),
    ])
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(gateway),
        observe=Observe(manager),
        loop_max=3,
        tools=[
            {"type": "function", "function": {"name": "memory_task"}},
            {"type": "function", "function": {"name": "memory_search"}},
        ],
        model="m",
        context_tokens=100_000,
    )
    hot = ActiveSnapshot(soul="s", user="u", today="t")
    assert asyncio.run(loop.run("start", hot=hot)) == "saved"
    stored = _load_messages(tmp_path, conversation.conversation_id)
    tool_result = next(m for m in stored if m.role == "tool")
    checkpoint = json.loads(tool_result.content or "{}")
    assert checkpoint["task_id"].startswith("task-")
    assert "Done A; next B" in facade.get(memory_id=checkpoint["memory_id"])
    assert asyncio.run(loop.run("continue", hot=hot)) == "continued"
    next_signal = llm.requests[2][-1].content or ""
    assert "checkpoint=recorded" in next_signal


def test_loop_context_budget_marks_old_checkpoint_stale(tmp_path: Path) -> None:

    manager = _canonical_manager(tmp_path)
    manager.append(
        Message(
            role="assistant",
            content="",
            tool_calls=[
                ToolCall(
                    id="cp-1",
                    name="memory_task",
                    arguments={
                        "topic": "Goal",
                        "summary": "Old state",
                        "task": "task-1234abcd",
                    },
                )
            ],
            meta={"usage": {"prompt_tokens": 1000}},
        )
    )
    manager.append(
        Message(
            role="tool",
            content='{"conversation_id": "2026-10-19#abc", "task_id": "task-1234abcd"}',
            tool_call_id="cp-1",
        )
    )
    manager.append(Message(role="user", content="x" * 6500))
    manager.append(Message(role="assistant", content="y" * 4500))
    llm = FakeLLM([ChatReply(content="ok")])
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(FakeDispatcher({})),
        observe=Observe(manager),
        loop_max=3,
        context_tokens=4200,
    )
    assert (
        asyncio.run(
            loop.run("next", hot=ActiveSnapshot(soul="s", user="u", today="t"))
        )
        == "ok"
    )
    signal = llm.requests[0][-1].content or ""
    assert "checkpoint=stale" in signal
    assert "Refresh the checkpoint" in signal


def test_loop_context_budget_respects_unavailable_memory_tools(tmp_path: Path) -> None:

    manager = _canonical_manager(tmp_path)
    manager.append(Message(role="user", content="x" * 330_000))
    llm = FakeLLM([ChatReply(content="ok")])
    loop = AgentLoop(
        conversations=manager,
        assemble=Assemble(),
        think=Think(llm),
        act=Act(FakeDispatcher({})),
        observe=Observe(manager),
        loop_max=3,
        tools=[],
        context_tokens=100_000,
    )
    assert (
        asyncio.run(
            loop.run("next", hot=ActiveSnapshot(soul="s", user="u", today="t"))
        )
        == "ok"
    )
    signal = llm.requests[0][-1].content or ""
    assert "Memory write tools are unavailable" in signal
    assert "call memory_task" not in signal


def test_a_turn_at_the_edge_of_the_context_is_shortened_not_refused(tmp_path: Path) -> None:
    """The notice about a full context is part of the prompt, so it counts before the turn."""
    refused = []
    for extra in range(0, 8000, 160):
        root = tmp_path / str(extra)
        root.mkdir()
        manager = _canonical_manager(root)
        manager.limits = replace(manager.limits, contextTokens=32_000)
        for _ in range(10):
            manager.append(Message(role="user", content="x" * 5500))
            manager.append(Message(role="assistant", content="y" * 5500))
        loop = AgentLoop(
            conversations=manager,
            assemble=Assemble(),
            think=Think(FakeLLM([ChatReply(content="ok")])),
            act=Act(FakeDispatcher({})),
            observe=Observe(manager),
            loop_max=3,
            context_tokens=manager.limits.contextTokens,
        )
        hot = ActiveSnapshot(soul="s", user="u", today="t")
        if asyncio.run(loop.run("n" * (400 + extra), hot=hot)) != "ok":
            refused.append(extra)
    assert refused == []

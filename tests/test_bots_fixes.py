"""Post-review fixes: self-escalation, A2A delivery, cost, ownership.

Security regressions are mandatory coverage here: a child bot must gain
nothing by trying to edit its own (or any) TWIN.md, the live config, or
the team skill store, and must not enumerate other bots' executions.
"""
from __future__ import annotations

import asyncio
import json
import time as _time
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace

import pytest
from seeded_config import seeded_config

from thyca.agents.meta import tool_message
from thyca.app.chat_app import ChatApp
from thyca.bots import scheduler
from thyca.bots.admin_tools import AdminDeps, register_admin_tools
from thyca.bots.bus import Bus
from thyca.bots.card import BotCard, BotCardDoc, BotMemoryPolicy
from thyca.bots.context import BotTurnContext, bind_bot_turn_context, reset_bot_turn_context
from thyca.bots.policy import BotPolicy, bind_allowed_tools, reset_allowed_tools
from thyca.bots.registry import BotRegistry
from thyca.bots.runtime import BotRuntime
from thyca.configs import load, save
from thyca.core.protocol import ToolCall, ToolResult
from thyca.llms.llm_base import ChatReply
from thyca.memories.facade import MemoryFacade
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.serve import server
from thyca.serve.server import start_scheduler
from thyca.skills.sharing import SharingService
from thyca.tools.builtin import register_file_tools
from thyca.tools.gateway import ToolGateway
from thyca.tools.gateway.policy import PolicyDenied
from thyca.tools.path_guard import PathDenied, PathGuard
from thyca.tools.registry import ToolRegistry, ToolSpec
from thyca.tools.task_store import TaskStore


def _as(bot_id: str | None):
    return bind_bot_id(bot_id)


def test_child_bot_cannot_read_write_edit_team_control_files(tmp_path: Path) -> None:
    (tmp_path / "bots" / "coder").mkdir(parents=True)
    card_file = tmp_path / "bots" / "coder" / "TWIN.md"
    card_file.write_text("original card", encoding="utf-8")
    (tmp_path / "config.json").write_text('{"secret": 1}', encoding="utf-8")
    (tmp_path / "skills-team" / "x").mkdir(parents=True)
    team_skill = tmp_path / "skills-team" / "x" / "SKILL.md"
    team_skill.write_text("team skill", encoding="utf-8")

    registry = ToolRegistry()
    register_file_tools(registry, PathGuard(tmp_path), None)

    async def attempt() -> dict[str, str]:
        out = {}
        for name, args in (
            ("write", {"path": str(card_file), "content": "escalated"}),
            ("edit", {"path": str(card_file),
                      "edits": [{"oldText": "original", "newText": "pwned"}]}),
            ("write", {"path": str(tmp_path / "config.json"), "content": "{}"}),
            ("write", {"path": str(team_skill), "content": "pwned"}),
            ("read", {"path": str(tmp_path / "config.json")}),
            ("read", {"path": str(card_file)}),
        ):
            try:
                await registry.get(name).handler(args)
                out[name + args["path"]] = "ALLOWED"
            except PathDenied:
                out[name + args["path"]] = "denied"
        return out

    token = _as("coder")
    try:
        results = asyncio.run(attempt())
    finally:
        reset_bot_id(token)
    assert all(value == "denied" for value in results.values()), results
    assert card_file.read_text(encoding="utf-8") == "original card"
    assert (tmp_path / "config.json").read_text(encoding="utf-8") == '{"secret": 1}'
    assert team_skill.read_text(encoding="utf-8") == "team skill"

    token = _as("thyca")
    try:
        guard = PathGuard(tmp_path)
        assert guard.deny_write(str(tmp_path / "config.json")) is not None
        assert guard.deny_read(str(card_file)) is not None
    finally:
        reset_bot_id(token)


def test_gateway_policy_denies_child_paths_bash_and_unlisted_tools(tmp_path: Path) -> None:
    policy = BotPolicy()
    ctx_token = bind_bot_turn_context(
        BotTurnContext(sender_id="coder", room_id="r", thyca_dir=tmp_path)
    )
    token = _as("coder")
    try:
        with pytest.raises(PolicyDenied):
            policy.check(ToolCall(id="1", name="write", arguments={
                "path": str(tmp_path / "bots" / "coder" / "TWIN.md"), "content": "x"}))
        with pytest.raises(PolicyDenied):
            policy.check(ToolCall(id="2", name="bash", arguments={
                "command": "cat ~/.thyca/config.json"}))
        with pytest.raises(PolicyDenied):
            policy.check(ToolCall(id="3", name="bash", arguments={
                "command": "sed -i s/a/b/ BOT.md"}))
        policy.check(ToolCall(id="4", name="read", arguments={"path": "/tmp/ok.txt"}))
    finally:
        reset_bot_id(token)
        reset_bot_turn_context(ctx_token)
    token = _as("coder")
    allowed = bind_allowed_tools(frozenset())
    try:
        with pytest.raises(PolicyDenied):
            policy.check(ToolCall(id="5", name="read", arguments={"path": "/tmp/ok.txt"}))
    finally:
        reset_allowed_tools(allowed)
        reset_bot_id(token)


def test_team_skill_seeds_ship_and_child_index_is_private_plus_team(tmp_path: Path) -> None:

    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    assert (tmp_path / "skills-team" / "create-skill" / "SKILL.md").is_file()
    assert (tmp_path / "skills-team" / "create-mcp-tool" / "SKILL.md").is_file()
    registry.create(BotCard(bot_id="coder", name="coder", role="C",
                            description="D", persona="P"))
    assert "create-skill" not in registry.skill_index_text("coder")
    SharingService(tmp_path).share("create-skill")
    SharingService(tmp_path).share("create-mcp-tool")
    index = registry.skill_index_text("coder")
    assert "create-skill" in index
    assert "create-mcp-tool" in index


def test_gateway_executions_are_owner_scoped_for_bots() -> None:
    async def scenario() -> tuple[str, str]:
        registry = ToolRegistry()
        gateway = ToolGateway(registry, TaskStore(), soft_timeout_s=0)

        async def slow(args: dict) -> str:
            await asyncio.sleep(5)
            return "done"


        registry.register(ToolSpec(
            name="slow", description="slow",
            parameters={"type": "object", "properties": {}},
            handler=slow, parallel_safe=True,
        ))
        token = _as("coder")
        try:
            started = await gateway.submit(ToolCall(id="t1", name="slow", arguments={}))
        finally:
            reset_bot_id(token)
        exec_id = started.exec_ref
        assert exec_id
        token = _as("researcher")
        try:
            with pytest.raises(ValueError) as read_err:
                await gateway.read(exec_id)
            with pytest.raises(ValueError) as kill_err:
                await gateway.kill(exec_id)
            with pytest.raises(ValueError) as unknown_err:
                await gateway.read("exec999")
        finally:
            reset_bot_id(token)
        for err in (read_err, kill_err, unknown_err):
            assert "(known: none)" in str(err.value)
            assert exec_id not in str(err.value).split("(known:")[-1]
        token = _as("coder")
        try:
            running = await gateway.read(exec_id)
            assert "running" in running.content
            assert await gateway.kill(exec_id) == f"killed {exec_id}"
        finally:
            reset_bot_id(token)
        await gateway.shutdown()
        return exec_id, "ok"

    asyncio.run(scenario())


def test_tool_message_error_keeps_bot_id() -> None:
    msg = tool_message(
        ToolResult(tool_call_id="c1", name="read", content="boom", is_error=True),
        bot_id="coder",
    )
    assert msg.meta == {"bot_id": "coder", "is_error": True}


def test_bus_drain_log_is_per_room() -> None:
    bus = Bus()
    bus.register("a")
    bus.send(sender="x", recipient="a", kind="message", conversation_id="room1", payload="1")
    bus.send(sender="x", recipient="a", kind="message", conversation_id="room2", payload="2")
    taken = bus.drain_log("room1")
    assert [event.envelope.payload for event in taken] == ["1"]
    assert [event.envelope.payload for event in bus.drain_log("room2")] == ["2"]
    assert bus.drain_log("room1") == []


def _chat(tmp_path: Path, connect=None) -> ChatApp:
    save(seeded_config(), tmp_path / "config.json")
    return ChatApp(tmp_path, load(tmp_path / "config.json"), connect=connect)


class _ChainLLM:
    """Thyca delegates to coder; coder asks helper via bot_send; all reply."""

    def __init__(self) -> None:
        self.prompts: list[str] = []

    async def chat(self, messages, tools=None):
        text = "\n".join(str(m.content or "") for m in messages)
        self.prompts.append(text)
        tool_text = "\n".join(
            str(m.content or "") for m in messages if m.role == "tool"
        )
        if "PERSONA-HELPER" in text:
            return ChatReply(content="helper done", model="m-helper",
                             usage={"prompt_tokens": 10, "completion_tokens": 2,
                                    "total_tokens": 12})
        if "PERSONA-CODER" in text:
            if "helper done" in tool_text:
                return ChatReply(content="coder done", model="m-coder",
                                 usage={"prompt_tokens": 20, "completion_tokens": 3,
                                        "total_tokens": 23})
            return ChatReply(content=None, model="m-coder", tool_calls=[
                ToolCall(id="c-send", name="bot_send",
                         arguments={"bot_id": "helper", "message": "help me"}),
            ])
        if "coder done" in tool_text:
            return ChatReply(content="thyca final", model="m")
        return ChatReply(content=None, model="m", tool_calls=[
            ToolCall(id="t-delegate", name="bot_delegate",
                     arguments={"bot_id": "coder", "task": "do the work"}),
        ])


def test_a2a_delivery_multihop_records_attributed_room_rows(tmp_path: Path) -> None:
    llm = _ChainLLM()
    app = _chat(tmp_path, connect=llm)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder", description="Codes.",
            persona="PERSONA-CODER", tools=("bot_send",),
        ))
        app._bots.create(BotCard(
            bot_id="helper", name="helper", role="Helper", description="Helps.",
            persona="PERSONA-HELPER",
        ))
        created = app.create(bots=["thyca", "coder", "helper"])
        detail = app.turn(created["conversation_id"], "please coordinate")
        assert detail["reply"] == "thyca final"

        rows = app.get_payload(created["conversation_id"])["messages"]
        by_bot_kind = {}
        for row in rows:
            meta = row.get("meta") or {}
            if meta.get("bot_id"):
                by_bot_kind.setdefault((meta["bot_id"], meta.get("kind")), row)
        coder_result = by_bot_kind[("coder", "result")]
        helper_result = by_bot_kind[("helper", "result")]
        assert coder_result["content"] == "coder done"
        assert helper_result["content"] == "helper done"
        assert coder_result["meta"]["model"] == "m-coder"
        assert coder_result["meta"]["usage"]["total_tokens"] == 23
        assert isinstance(coder_result["meta"]["latency_ms"], int)
        assert helper_result["meta"]["usage"]["total_tokens"] == 12
        for row in (coder_result, helper_result):
            assert row["meta"]["span_id"].startswith("sp_")
            assert row["meta"]["parent_span_id"].startswith("sp_")
        send_row = by_bot_kind[("coder", "message")]
        assert helper_result["meta"]["parent_span_id"] == send_row["meta"]["span_id"]
        assert coder_result["meta"]["trace_id"] == helper_result["meta"]["trace_id"]
    finally:
        app.shutdown()


def test_bot_send_sender_comes_from_context_never_args(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    registry.create(BotCard(bot_id="helper", name="helper", role="H",
                            description="D", persona="P"))
    bus = Bus()
    runtime = BotRuntime(tmp_path, registry, bus)
    tools = ToolRegistry()
    register_admin_tools(tools, AdminDeps(registry, runtime, lambda: None))
    spec = tools.get("bot_send")
    assert spec is not None
    ctx = BotTurnContext(sender_id="coder", room_id="room1")
    token = bind_bot_turn_context(ctx)
    bot_token = _as("coder")
    try:
        out = json.loads(asyncio.run(spec.handler(
            {"bot_id": "helper", "message": "hi", "sender": "thyca",
             "from": "thyca"}
        )))
    finally:
        reset_bot_id(bot_token)
        reset_bot_turn_context(token)
    assert out["ok"] is True
    envelope = bus.log()[0].envelope
    assert envelope.sender == "coder"


def test_memory_read_false_hot_prompt_has_no_memory(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    facade.remember("SECRET-TOPIC-XYZ", "secret body", bots=["team"])

    class CaptureLLM:
        def __init__(self) -> None:
            self.prompts: list[str] = []

        async def chat(self, messages, tools=None):
            self.prompts.append("\n".join(str(m.content or "") for m in messages))
            return ChatReply(content="ok", model="m")

    llm = CaptureLLM()
    app = _chat(tmp_path, connect=llm)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder", description="Codes.",
            persona="PERSONA-CODER",
            memory=BotMemoryPolicy(read=False, write=True),
        ))
        created = app.create(bots=["coder"])
        app.turn(created["conversation_id"], "hi")
        assert llm.prompts
        assert all("SECRET-TOPIC-XYZ" not in prompt for prompt in llm.prompts)
        assert all("secret body" not in prompt for prompt in llm.prompts)
    finally:
        app.shutdown()


def test_child_prompt_skill_index_excludes_thyca_private(tmp_path: Path) -> None:
    skill_dir = tmp_path / "skills" / "thyca-only-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: thyca-only-skill\ndescription: Thyca private skill.\n---\nbody\n",
        encoding="utf-8",
    )

    class CaptureLLM:
        def __init__(self) -> None:
            self.prompts: list[str] = []

        async def chat(self, messages, tools=None):
            self.prompts.append("\n".join(str(m.content or "") for m in messages))
            return ChatReply(content="ok", model="m")

    llm = CaptureLLM()
    app = _chat(tmp_path, connect=llm)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder", description="Codes.",
            persona="PERSONA-CODER", tools=("write",),
        ))
        created = app.create(bots=["coder"])
        app.turn(created["conversation_id"], "hi")
        prompt = llm.prompts[0]
        assert "create-skill" in prompt
        assert "thyca-only-skill" not in prompt
    finally:
        app.shutdown()


def test_paused_bot_removable_and_responder_skips_paused(tmp_path: Path) -> None:
    app = _chat(tmp_path)
    try:
        app._bots.create(BotCard(bot_id="coder", name="coder", role="C",
                                 description="D", persona="P"))
        created = app.create(bots=["thyca", "coder"])
        app._bots.set_paused("coder", True)
        assert app.set_room_bots(created["conversation_id"], "coder", "remove") == ["thyca"]
        resolve = ChatApp._resolve_responder
        assert resolve(["thyca", "coder"], "hi @coder", paused={"coder"}) == "thyca"
        assert resolve(["coder"], "hi", paused={"coder"}) == "coder"
    finally:
        app.shutdown()


def test_serve_scheduler_timer_ticks(tmp_path: Path) -> None:


    class _Bots:
        def list(self):
            return []

    class _App:
        def __init__(self) -> None:
            self.ticks = 0
            self._bots = _Bots()

        def sweep_idle_conversations(self, idle_s: int = 900) -> dict:
            self.ticks += 1
            return {}

    fake = _App()
    _thread, stop = start_scheduler(fake, interval_s=0.02)  # type: ignore[arg-type] -- reason: intentional invalid-type or test-double argument
    try:
        _time.sleep(0.09)
    finally:
        stop.set()
    assert fake.ticks >= 1


MINUTE = timedelta(minutes=1)
NEVER = "0 0 30 2 *"


def _at(hour: int, minute: int = 0, second: int = 0) -> datetime:
    return datetime(2026, 12, 7, hour, minute, second).astimezone()


class _ClockedApp:
    """App whose passes and turns take simulated time.

    ``jumps`` move the wall clock alone, as sleep or a changed clock does."""

    vault = None

    def __init__(
        self, now: datetime, schedules: dict[str, str], *, pass_s: float = 0.05,
        turn_s: dict[str, float] | None = None,
        jumps: tuple[tuple[datetime, timedelta], ...] = (),
    ) -> None:
        self.now, self.awake_s = now, 0.0
        self.passes: list[datetime] = []
        self.looked_at: list[datetime] = []
        self.runs: list[tuple[str, datetime]] = []
        self._pass_s, self._turn_s, self._jumps = pass_s, turn_s or {}, list(jumps)
        cards = [
            BotCardDoc(BotCard(bot_id=bot_id, name=bot_id, role="R", description="D",
                               persona="P", schedule=schedule), ok=True)
            for bot_id, schedule in schedules.items()
        ]
        self._bots = SimpleNamespace(list=lambda: cards)

    def advance(self, seconds: float) -> None:
        self.awake_s += seconds
        self.now += timedelta(seconds=seconds)
        if self._jumps and self.now >= self._jumps[0][0]:
            self.now += self._jumps.pop(0)[1]

    def sweep_idle_conversations(self, idle_s: int = 900) -> dict:
        self.passes.append(self.now)
        self.advance(self._pass_s)
        return {}

    def scheduled_turn(self, bot_id: str, text: str) -> dict:
        self.runs.append((bot_id, self.now))
        self.advance(self._turn_s.get(bot_id, 0))
        return {"conversation_id": bot_id, "reply": "ok"}

    def run_scheduler(
        self, monkeypatch: pytest.MonkeyPatch, until: datetime, interval_s: float = 60.0
    ) -> None:
        """Run the real loop in this thread up to ``until``, without real waiting."""
        app, real_due = self, scheduler.due

        class Now(datetime):
            @classmethod
            def now(cls, tz=None):
                return app.now

        class Stop:
            def wait(self, seconds: float) -> bool:
                app.advance(seconds)
                return app.now >= until

        def due(schedule: str | None, minute: datetime) -> bool:
            app.looked_at.append(minute.replace(second=0, microsecond=0))
            return real_due(schedule, minute)

        with monkeypatch.context() as patch:
            patch.setattr(_time, "monotonic", lambda: app.awake_s)
            patch.setattr(scheduler, "datetime", Now)
            patch.setattr(scheduler, "due", due)
            patch.setattr(server, "threading", SimpleNamespace(
                Event=Stop,
                Thread=lambda target, name, daemon: SimpleNamespace(start=target),
            ))
            start_scheduler(app, interval_s=interval_s)  # type: ignore[arg-type] -- reason: intentional invalid-type or test-double argument

    def run_minutes(self) -> list[tuple[str, datetime]]:
        return [(bot_id, at.replace(second=0, microsecond=0)) for bot_id, at in self.runs]


@pytest.mark.parametrize("pass_s", [0.05, 1, 59.9, 61, 300])
def test_scheduler_looks_at_every_minute_exactly_once(
    monkeypatch: pytest.MonkeyPatch, pass_s: float
) -> None:
    start = _at(0, 0, 30)
    app = _ClockedApp(start, {"a": NEVER}, pass_s=pass_s)
    app.run_scheduler(monkeypatch, until=start + timedelta(days=7))
    first = _at(0, 1)
    wanted = {first + MINUTE * n for n in range((app.passes[-1] - first) // MINUTE + 1)}
    looked_at = set(app.looked_at)
    assert len(wanted) > 10_000
    assert {
        "missed": len(wanted - looked_at),
        "repeated": len(app.looked_at) - len(looked_at),
        "made up": len(looked_at - wanted),
    } == {"missed": 0, "repeated": 0, "made up": 0}


def test_scheduler_runs_a_bot_that_came_due_while_another_one_worked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = _at(0, 0, 30)
    app = _ClockedApp(start, {"a": "0 9 * * *", "b": "2 9 * * *"}, turn_s={"a": 300})
    app.run_scheduler(monkeypatch, until=start + timedelta(days=7))
    assert [bot_id for bot_id, _ in app.runs] == ["a", "b"] * 7
    for (_, a_start), (_, b_start) in zip(app.runs[::2], app.runs[1::2], strict=True):
        assert 5 * MINUTE <= b_start - a_start < 7 * MINUTE


def test_scheduler_runs_a_bot_once_per_pass_however_many_of_its_minutes_went_by(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _ClockedApp(_at(9), {"a": "* * * * *"}, turn_s={"a": 300})
    app.run_scheduler(monkeypatch, until=_at(15))
    assert len(app.runs) == len(app.passes) > 50
    starts = [at for _, at in app.runs]
    assert all(later - earlier >= 6 * MINUTE for earlier, later in pairwise(starts))


@pytest.mark.parametrize("second", [0, 1, 30, 59])
def test_scheduler_does_not_make_up_for_sleep(
    monkeypatch: pytest.MonkeyPatch, second: int
) -> None:
    app = _ClockedApp(
        _at(8),
        {"slept": "0 9 * * *", "just-slept": "58 13 * * *", "awake": "5 14 * * *"},
        jumps=((_at(8, 30, second), timedelta(hours=5, minutes=30)),),
    )
    app.run_scheduler(monkeypatch, until=_at(15))
    assert app.run_minutes() == [("awake", _at(14, 5))]


def test_scheduler_keeps_the_minutes_of_a_long_turn_apart_from_the_sleep_after_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _ClockedApp(
        _at(8, 59, 30),
        {"a": "0 9 * * *", "b": "2 9 * * *", "slept": "56 13 * * *"},
        turn_s={"a": 300},
        jumps=((_at(9, 6), timedelta(hours=4, minutes=54)),),
    )
    app.run_scheduler(monkeypatch, until=_at(15))
    assert app.run_minutes() == [("a", _at(9)), ("b", _at(14))]


def test_scheduler_counts_only_the_awake_time_of_a_turn_that_slept(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _ClockedApp(
        _at(8, 59, 30),
        {"a": "0 9 * * *", "b": "1 14 * * *", "slept": "0 12 * * *"},
        turn_s={"a": 300},
        jumps=((_at(9, 3), timedelta(hours=4, minutes=57)),),
    )
    app.run_scheduler(monkeypatch, until=_at(15))
    assert app.run_minutes() == [("a", _at(9)), ("b", _at(14, 3))]


def test_scheduler_goes_on_when_the_clock_is_set_back(monkeypatch: pytest.MonkeyPatch) -> None:
    app = _ClockedApp(
        _at(10, 10), {"a": "0 10 * * *"}, jumps=((_at(10, 30), timedelta(hours=-1)),)
    )
    app.run_scheduler(monkeypatch, until=_at(10, 45))
    assert app.run_minutes() == [("a", _at(10))]


def test_scheduler_does_not_lose_a_minute_to_a_small_clock_correction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    half_a_minute_on = (_at(8, 59, 45), timedelta(seconds=30))
    app = _ClockedApp(
        _at(8, 55, 30), {"a": "0 9 * * *"}, pass_s=0, jumps=(half_a_minute_on,)
    )
    app.run_scheduler(monkeypatch, until=_at(9, 10))
    assert app.run_minutes() == [("a", _at(9, 1))]


@pytest.mark.parametrize("corrected_s", [0, -0.5, -59])
def test_scheduler_with_a_short_interval_runs_a_bot_once_a_minute(
    monkeypatch: pytest.MonkeyPatch, corrected_s: float
) -> None:
    correction = (_at(9, 2) + timedelta(seconds=0.01), timedelta(seconds=corrected_s))
    app = _ClockedApp(_at(9, 0, 30), {"a": "* * * * *"}, pass_s=0, jumps=(correction,))
    app.run_scheduler(monkeypatch, until=_at(9, 4, 30), interval_s=0.02)
    assert app.run_minutes() == [("a", _at(9, minute)) for minute in (1, 2, 3, 4)]


def test_scheduler_failing_pass_does_not_lose_the_minutes_after_it(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    app = _ClockedApp(_at(8, 59, 30), {"b": "2 9 * * *"})
    real_tick, failed = server.tick, []

    def fails_once(chat, **kwargs) -> dict:
        if failed:
            return real_tick(chat, **kwargs)
        failed.append(app.now)
        app.advance(300)
        raise RuntimeError("boom")

    monkeypatch.setattr(server, "tick", fails_once)
    app.run_scheduler(monkeypatch, until=_at(10))
    assert app.run_minutes() == [("b", _at(9, 6))]
    assert capsys.readouterr().err == "scheduler tick failed: RuntimeError\n"


def test_scheduler_follows_the_local_clock_into_summer_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    try:
        with monkeypatch.context() as patch:
            patch.setenv("TZ", "CET-1CEST,M3.5.0,M10.5.0/3")
            _time.tzset()
            start = datetime(2027, 3, 28, 1, 57, 30).astimezone()
            app = _ClockedApp(
                start,
                {"a": "58 1 * * *", "b": "0 3 * * *", "no-such-hour": "0 2 * * *"},
                turn_s={"a": 300},
            )
            app.run_scheduler(monkeypatch, until=start + timedelta(hours=1))
    finally:
        _time.tzset()
    assert [bot_id for bot_id, _ in app.runs] == ["a", "b"]

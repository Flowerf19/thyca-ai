"""Idle memory job on a real ChatApp: it reads a whole talk, then summarizes it."""
from __future__ import annotations

import asyncio
import contextvars
import threading
import time
import unicodedata
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest
from seeded_config import seeded_config

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard, BotModel
from thyca.bots.workspace import WorkspaceRegistry
from thyca.configs import ModelCfg, load, save
from thyca.conversations.runtime import ConversationManager
from thyca.conversations.runtime.summary import SUMMARY_MAX_CHARS, summary_instruction
from thyca.core.protocol import Message, ToolCall
from thyca.llms.llm_base import ChatReply

PART_MAX = 12_000
USAGE = {"prompt_tokens": 1000, "completion_tokens": 100, "total_tokens": 1100}
SUMMARY = "Goal: chuyển nhà. Next: gọi thợ điện."


class ScriptedModel:
    """Fake model that tells the memory job, the summary and a turn apart."""

    def __init__(self) -> None:
        self.transcripts: list[str] = []
        self.prompts: list[str] = []
        self.summaries: list[str] = []
        self.on_extract: Callable[[int], list[ToolCall]] = lambda number: []
        self.on_summary: Callable[[], str] = lambda: SUMMARY
        self.hold: threading.Event | None = None
        self.held = threading.Event()
        self.closed = 0

    async def _wait(self) -> None:
        if self.hold is not None:
            self.held.set()
            while not self.hold.is_set():
                await asyncio.sleep(0.01)

    async def chat(self, messages, tools=None, **kwargs) -> ChatReply:
        last = messages[-1].content or ""
        if last.startswith("You extract durable memories"):
            self.prompts.append(last)
            self.transcripts.append(last.split("\n\nTRANSCRIPT:\n", 1)[1])
            await self._wait()
            return ChatReply(content="", tool_calls=self.on_extract(len(self.prompts)))
        if messages[0].role == "system" and messages[0].content == summary_instruction():
            self.summaries.append(last)
            await self._wait()
            return ChatReply(content=self.on_summary(), usage=dict(USAGE))
        return ChatReply(content="noted")

    async def aclose(self) -> None:
        self.closed += 1

    def new_text(self) -> list[str]:
        """What each call offered as new, without the read-only context."""
        return [text.split("\n\nNEW TRANSCRIPT:\n", 1)[-1] for text in self.transcripts]


def _app(root: Path, model: ScriptedModel | None, *, context_tokens: int = 1_000_000) -> ChatApp:
    cfg = seeded_config()
    save(
        replace(
            cfg,
            limits=replace(cfg.limits, contextTokens=context_tokens),
            models={"small-model": ModelCfg(input=1.0, output=2.0)},
        ),
        root / "config.json",
    )
    app = ChatApp(root, load(root / "config.json"), connect=model)
    app._background_jobs._profile_signatures = {}
    app._background_jobs.aggregate_team_profiles = lambda: {"ran": False}
    return app


def _coder(app: ChatApp) -> str:
    app._bots.create(
        BotCard(
            bot_id="coder", name="coder", role="Coder", description="Writes code.",
            persona="P", model=BotModel(id="small-model"),
        )
    )
    return app.bot_dm("coder")["conversation_id"]


def _talk(app: ChatApp, room: str) -> ConversationManager:
    internal = app._runtime.internal_conversation("coder", room)
    window = app._runtime._window_for_room(room)
    manager = ConversationManager(
        store=app._runtime._canonical_store("coder", window, internal.conversation_id)
    )
    manager.load(internal.conversation_id)
    return manager


def _say(app: ChatApp, room: str, *texts: str, start: int = 0) -> None:
    manager = _talk(app, room)
    for number, text in enumerate(texts, start=start):
        manager.append(
            Message(
                role="assistant" if number % 2 else "user",
                content=text,
                ts=f"2026-01-01T{number // 60:02d}:{number % 60:02d}:00Z",
            )
        )


def _read_a_big_file(app: ChatApp, room: str) -> None:
    """Fill the context with a tool result, which the memory job never reads."""
    manager = _talk(app, room)
    ts = "2026-01-01T00:00:00Z"
    call = ToolCall(id="big", name="read", arguments={"path": "log.txt"})
    manager.append(Message(role="assistant", content=None, ts=ts, tool_calls=[call]))
    manager.append(Message(role="tool", content="t" * 40_000, ts=ts, tool_call_id="big"))


def _sweep(app: ChatApp, idle_s: int = 900) -> dict:
    [entry] = app.sweep_idle_conversations(idle_s=idle_s)["bots"].values()
    return entry


def _bodies(parts: list[str]) -> str:
    """The parts as one text, with the line heads of the job taken out."""
    return "\n".join(line.split("] ", 1)[-1] for part in parts for line in part.split("\n"))


def test_every_part_of_a_long_talk_is_read_once_oldest_first(tmp_path: Path) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model)
    try:
        room = _coder(app)
        texts = ["FACT-0 mình dị ứng tôm. " + "a " * 988]
        texts += [f"FACT-{number} " + "b " * 996 for number in range(1, 30)]
        assert sum(map(len, texts)) > 59_000
        _say(app, room, *texts)

        entry = _sweep(app)

        assert "error" not in entry
        assert "FACT-0 mình dị ứng tôm." in model.new_text()[0]
        assert _bodies(model.new_text()) == "\n".join(texts)
        assert len(model.transcripts) >= 5
        assert max(map(len, model.transcripts)) <= PART_MAX
        assert "NEW TRANSCRIPT" not in model.transcripts[0]
        assert all("DO NOT RE-EXTRACT" in text for text in model.transcripts[1:])
    finally:
        app.shutdown()

    again = ScriptedModel()
    app = _app(tmp_path, again)
    try:
        _sweep(app)
        assert again.prompts == []
    finally:
        app.shutdown()


def test_a_failed_part_stops_the_sweep_and_the_next_run_goes_on_there(tmp_path: Path) -> None:
    def fail_third(number: int) -> list[ToolCall]:
        if number == 3:
            raise RuntimeError("provider 503")
        return []

    texts = [f"FACT-{number} " + "c " * 5_400 for number in range(5)]
    first = ScriptedModel()
    first.on_extract = fail_third
    app = _app(tmp_path, first, context_tokens=32_000)
    try:
        room = _coder(app)
        _read_a_big_file(app, room)
        _say(app, room, *texts)
        before = _talk(app, room).current.messages
        entry = _sweep(app)
        assert entry["error"] == "ExtractionError"
        assert "compacted" not in entry
        assert first.summaries == []
        assert _talk(app, room).current.messages == before
        assert len(first.prompts) == 3
    finally:
        app.shutdown()

    second = ScriptedModel()
    app = _app(tmp_path, second, context_tokens=32_000)
    try:
        entry = _sweep(app)
        assert entry["compacted"] is True
        good = first.new_text()[:2] + second.new_text()
        assert len(good) == 5
        assert _bodies(good) == "\n".join(texts)
    finally:
        app.shutdown()


def test_a_turn_that_compacts_reads_every_part_first(tmp_path: Path) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model, context_tokens=32_000)
    try:
        room = _coder(app)
        texts = [f"FACT-{number} " + "h" * 11_000 for number in range(12)]
        _say(app, room, *texts)
        assert app.turn(room, "tiếp nhé")["reply"] == "noted"
        assert _bodies(model.new_text()) == "\n".join(texts)
        assert SUMMARY in (_talk(app, room).current.messages[0].content or "")
    finally:
        app.shutdown()


def test_one_long_message_is_split_without_loss_and_resumed_inside(tmp_path: Path) -> None:
    def fail_second(number: int) -> list[ToolCall]:
        if number == 2:
            raise RuntimeError("provider 503")
        return []

    text = "".join(f"dòng {number} của báo cáo\n" for number in range(1_500))
    text = text[:30_000]
    first = ScriptedModel()
    first.on_extract = fail_second
    app = _app(tmp_path, first)
    try:
        room = _coder(app)
        _say(app, room, "mở đầu", "vâng", text, "đã nhận")
        assert _sweep(app)["error"] == "ExtractionError"
    finally:
        app.shutdown()

    second = ScriptedModel()
    app = _app(tmp_path, second)
    try:
        assert "error" not in _sweep(app)
    finally:
        app.shutdown()

    offered = first.new_text()[:1] + second.new_text()
    assert max(map(len, first.transcripts + second.transcripts)) <= PART_MAX
    assert len(offered) == 4
    assert first.new_text()[1] == second.new_text()[0]
    pieces = [part.split("] ", 1)[1] for part in offered[1:]]
    pieces[-1] = pieces[-1].split("\n[assistant ", 1)[0]
    assert "".join(pieces) == text
    assert all(piece.endswith("\n") for piece in pieces[:-1])
    assert offered[-1].endswith("đã nhận")


def test_a_failure_inside_a_long_message_resumes_at_the_saved_character(tmp_path: Path) -> None:
    def fail_second(number: int) -> list[ToolCall]:
        if number == 2:
            raise RuntimeError("provider 503")
        return []

    text = " ".join(f"mục-{number}" for number in range(4_000))[:30_000]
    first, second = ScriptedModel(), ScriptedModel()
    first.on_extract = fail_second
    app = _app(tmp_path, first)
    try:
        room = _coder(app)
        _say(app, room, text)
        assert _sweep(app)["error"] == "ExtractionError"
    finally:
        app.shutdown()
    app = _app(tmp_path, second)
    try:
        _sweep(app)
    finally:
        app.shutdown()
    offered = first.new_text()[:1] + second.new_text()
    assert "".join(part.split("] ", 1)[1] for part in offered) == text
    assert first.new_text()[0].rstrip()[-40:] in second.transcripts[0].split("NEW TRANSCRIPT")[0]


@pytest.mark.parametrize(
    "unit",
    [
        unicodedata.normalize("NFD", "tiếngviệtđượcgiữ"),
        "👨‍👩‍👧‍👦",
        "👍🏽",
        "🇻🇳",
        "❤️",
    ],
    ids=["vietnamese-nfd", "family", "skin-tone", "flag", "variation"],
)
@pytest.mark.parametrize("shift", range(3))
def test_a_cut_keeps_visible_characters_whole(tmp_path: Path, unit: str, shift: int) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model)
    try:
        room = _coder(app)
        text = "x" * shift + unit * (30_000 // len(unit))
        _say(app, room, text)
        assert "error" not in _sweep(app)
    finally:
        app.shutdown()
    pieces = [part.split("] ", 1)[1] for part in model.new_text()]
    assert len(pieces) == 3
    assert "".join(pieces) == text
    starts = {0}
    for index, char in enumerate(unit):
        joined = index and (unit[index - 1] == "\u200d" or char == "\u200d")
        extends = unicodedata.category(char).startswith("M") or "🏻" <= char <= "🏿"
        if not joined and not extends and unit != "🇻🇳":
            starts.add(index)
    for cut in (len(pieces[0]), len(pieces[0]) + len(pieces[1])):
        assert (cut - shift) % len(unit) in starts


def test_a_short_talk_is_one_call_with_the_same_text_as_before(tmp_path: Path) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model)
    try:
        room = _coder(app)
        _say(app, room, "chào bạn", "chào", "mình ở Huế", "đã rõ")
        _sweep(app)
        assert model.transcripts == [
            "[user 2026-01-01T00:00:00Z] chào bạn\n"
            "[assistant 2026-01-01T00:01:00Z] chào\n"
            "[user 2026-01-01T00:02:00Z] mình ở Huế\n"
            "[assistant 2026-01-01T00:03:00Z] đã rõ"
        ]
        _say(app, room, "à, mình chuyển vào Đà Nẵng", start=4)
        _sweep(app)
        assert model.transcripts[1:] == [
            "RECENT CONTEXT (ALREADY EXTRACTED — DO NOT RE-EXTRACT):\n"
            "[user 2026-01-01T00:02:00Z] mình ở Huế\n"
            "[assistant 2026-01-01T00:03:00Z] đã rõ\n\n"
            "NEW TRANSCRIPT:\n"
            "[user 2026-01-01T00:04:00Z] à, mình chuyển vào Đà Nẵng"
        ]
        assert model.summaries == []
    finally:
        app.shutdown()


def test_a_later_part_sees_what_an_earlier_part_wrote(tmp_path: Path) -> None:
    def write_first(number: int) -> list[ToolCall]:
        if number > 1:
            return []
        return [
            ToolCall(id="1", name="memory_note",
                     arguments={"topic": "Dị ứng", "summary": "Dị ứng tôm"}),
            ToolCall(id="2", name="memory_note",
                     arguments={"topic": "Trả lời", "summary": "Trả lời ngắn",
                                "habit": "trả lời ngắn", "explicit": True}),
            ToolCall(id="3", name="memory_task",
                     arguments={"topic": "Chuyển nhà tháng ba", "summary": "Tìm thợ điện"}),
        ]

    model = ScriptedModel()
    model.on_extract = write_first
    app = _app(tmp_path, model)
    try:
        room = _coder(app)
        _say(app, room, "a " * 5_500, "b " * 5_500)
        assert "error" not in _sweep(app)
        before, after = model.prompts
        for text in ("Dị ứng tôm", "Chuyển nhà tháng ba"):
            assert text not in before
            assert text in after
        assert "KNOWN HABIT LABELS: none." in before
        assert "KNOWN HABIT LABELS: trả lời ngắn" in after
    finally:
        app.shutdown()


def _long_talk(app: ChatApp, room: str) -> list[str]:
    """About 42,000 tokens: over the idle limit of 64,000, under that of a turn."""
    texts = [f"FACT-{number} " + "d" * 11_990 for number in range(14)]
    _say(app, room, *texts)
    return texts


def test_idle_compaction_keeps_a_model_summary_and_its_cost(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = ScriptedModel()
    asked: list[str] = []

    def create(kind, provider):
        asked.append(provider.model)
        return model

    monkeypatch.setattr("thyca.app.background_jobs.service.ConnectFactory.create", create)
    app = _app(tmp_path, None, context_tokens=64_000)
    try:
        room = _coder(app)
        texts = _long_talk(app, room)
        entry = _sweep(app)
        assert entry["compacted"] is True
        assert asked == ["small-model", "small-model"]
        assert model.closed == 2
        assert len(model.summaries) == 1
        assert "FACT-0 " in model.summaries[0]
        rows = _talk(app, room).current.messages
        assert SUMMARY in (rows[0].content or "")
        assert rows[-2].content == texts[-1]
        cost = rows[-1]
        assert cost.content is None
        assert cost.meta["kind"] == "compaction"
        assert cost.meta["model"] == "small-model"
        assert cost.meta["usage"] == USAGE
        assert cost.meta["cost_usd"] > 0
        assert app._runtime._reinject_pending == {("coder", room)}
    finally:
        app.shutdown()


@pytest.mark.parametrize("failure", ["error", "empty"])
def test_idle_compaction_falls_back_to_the_excerpt(tmp_path: Path, failure: str) -> None:
    def fail() -> str:
        if failure == "error":
            raise RuntimeError("provider 503")
        return ""

    model = ScriptedModel()
    model.on_summary = fail
    app = _app(tmp_path, model, context_tokens=64_000)
    try:
        room = _coder(app)
        texts = _long_talk(app, room)
        assert _sweep(app)["compacted"] is True
        assert len(model.summaries) == 1
        rows = _talk(app, room).current.messages
        assert (rows[0].content or "").endswith("d" * 1000 + "]")
        assert rows[-1].content == texts[-1]
    finally:
        app.shutdown()


def _in_thread(work: Callable[[], object]) -> tuple[threading.Thread, list]:
    result: list = []

    def run() -> None:
        try:
            result.append(work())
        except BaseException as exc:
            result.append(exc)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread, result


def test_a_message_during_the_summary_runs_at_once_and_nothing_is_lost(tmp_path: Path) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model, context_tokens=64_000)
    try:
        room = _coder(app)
        texts = _long_talk(app, room)
        app._background_jobs._flush_bot_memory = lambda *args, **kwargs: asyncio.sleep(0)
        model.hold = threading.Event()
        sweep, swept = _in_thread(lambda: _sweep(app))
        assert model.held.wait(10)
        assert len(model.summaries) == 1

        turn, answered = _in_thread(lambda: app.turn(room, "còn đó không?"))
        turn.join(timeout=10)
        assert not turn.is_alive()
        assert not model.hold.is_set()
        assert answered[0]["reply"] == "noted"
        sweep.join(timeout=10)
        assert swept[0]["turn_waiting"] is True
        assert "compacted" not in swept[0]
        assert "error" not in swept[0]

        rows = [m.content for m in _talk(app, room).current.messages]
        assert rows == [*texts, "còn đó không?", "noted"]

        model.hold = None
        assert _sweep(app, idle_s=0)["compacted"] is True
        rows = [m.content for m in _talk(app, room).current.messages]
        assert SUMMARY in rows[0]
        assert rows[-3:] == ["còn đó không?", "noted", None]
    finally:
        if model.hold is not None:
            model.hold.set()
        app.shutdown()


def test_a_message_during_the_reading_waits_for_one_part_only(tmp_path: Path) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model, context_tokens=64_000)
    try:
        room = _coder(app)
        texts = _long_talk(app, room)
        model.hold = threading.Event()
        sweep, swept = _in_thread(lambda: _sweep(app))
        assert model.held.wait(10)
        turn, answered = _in_thread(lambda: app.turn(room, "còn đó không?"))
        deadline = time.monotonic() + 10
        while not app._runtime.workspaces.wanted("coder") and time.monotonic() < deadline:
            time.sleep(0.01)
        model.hold.set()
        turn.join(timeout=10)
        sweep.join(timeout=10)
        assert answered[0]["reply"] == "noted"
        assert swept[0]["turn_waiting"] is True
        assert len(model.prompts) == 1
        assert model.summaries == []

        assert _sweep(app, idle_s=0)["compacted"] is True
        offered = "\n".join(model.new_text())
        assert all(offered.count(f"FACT-{number} ") == 1 for number in range(len(texts)))
        assert offered.count("còn đó không?") == 1
    finally:
        model.hold.set()
        app.shutdown()


def test_idle_compaction_starts_at_the_same_size_as_before(tmp_path: Path) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model, context_tokens=32_000)
    try:
        room = _coder(app)
        _say(app, room, *["e" * 9_300] * 8)
        manager = _talk(app, room)
        rows = list(manager.current.messages)
        plan = manager.compactor.plan
        assert plan(rows, 32_000, force=True) is None
        assert plan(rows, 32_000, force=True, body_chars=SUMMARY_MAX_CHARS) is not None
        assert _sweep(app)["compacted"] is False
        assert model.summaries == []
    finally:
        app.shutdown()


def test_a_summary_row_does_not_make_the_next_sweep_compact_again(tmp_path: Path) -> None:
    model = ScriptedModel()
    app = _app(tmp_path, model, context_tokens=32_000)
    try:
        room = _coder(app)
        _say(app, room, "f " * 5_000, "đã đọc", "g " * 45_000, "KEEP-ME")
        assert _sweep(app)["compacted"] is True
        rows = _talk(app, room).current.messages
        assert rows[-1].meta["kind"] == "compaction"
    finally:
        app.shutdown()
    app = _app(tmp_path, model, context_tokens=32_000)
    try:
        assert _sweep(app, idle_s=0)["compacted"] is False
        assert _talk(app, room).current.messages == rows
        assert len(model.summaries) == 1
    finally:
        app.shutdown()


async def test_a_lease_is_wanted_only_while_a_turn_queues_for_it(tmp_path: Path) -> None:
    registry = WorkspaceRegistry(tmp_path)

    async def turn() -> None:
        async with registry.lease("coder"):
            pass

    async with registry.lease("coder"):
        assert not registry.wanted("coder")
        waiting = asyncio.create_task(turn(), context=contextvars.Context())
        await asyncio.wait_for(registry.until_wanted("coder"), timeout=5)
        waiting.cancel()
        await asyncio.wait({waiting})
        assert not registry.wanted("coder")
        waiting = asyncio.create_task(turn(), context=contextvars.Context())
        await asyncio.wait_for(registry.until_wanted("coder"), timeout=5)
    await waiting
    assert not registry.wanted("coder")

"""The page says when a bot is busy; the bot that asks is not told so while it waits.

Rules B1 to B4 of ``.agents/decisions/2026-12-27-stop-and-busy.md``, checked
through the turn stream, the tool result and the real page markup.
"""
from __future__ import annotations

import asyncio
import json
import shutil
import threading
import time
from contextlib import contextmanager, suppress
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request, urlopen

import pytest
from seeded_config import seeded_config
from test_team_frontend import _run

from thyca.agents.events import TurnEvent
from thyca.app.chat_app import ChatApp, TurnCancelled
from thyca.bots.admin_tools import peer
from thyca.bots.admin_tools.lifecycle import _stop_spec
from thyca.bots.card import BotCard
from thyca.bots.workspace import WorkspaceTurnConflict
from thyca.configs import load, save
from thyca.conversations.store import AdminStore
from thyca.core.protocol import ToolCall
from thyca.llms.llm_base import ChatReply
from thyca.memories.facade import MemoryFacade
from thyca.serve import make_server

ROOT = Path(__file__).resolve().parents[1]


class Model:
    """``asker`` asks ``helper`` once per turn; ``helper`` needs ``delay`` seconds."""

    def __init__(self, delay: float = 0) -> None:
        self.delay = delay
        self.told: list[str] = []
        self.asker_rounds = 0

    async def chat(self, messages, tools=None):
        if "PERSONA-HELPER" in (messages[0].content or ""):
            await asyncio.sleep(self.delay)
            return ChatReply(content="helper answer", model="m")
        self.asker_rounds += 1
        if messages[-1].role == "tool":
            self.told.append(messages[-1].content or "")
            return ChatReply(content="asker done", model="m")
        return ChatReply(content=None, model="m", tool_calls=[
            ToolCall(id="ask-1", name="bot_send",
                     arguments={"bot_id": "helper", "message": "which model?"})])


@pytest.fixture
def app_for(tmp_path: Path):
    apps: list[ChatApp] = []

    def _make(model) -> ChatApp:
        cfg = seeded_config()
        save(replace(cfg, limits=replace(cfg.limits, softTimeoutS=1)), tmp_path / "config.json")
        app = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=model)
        apps.append(app)
        for name in ("asker", "helper"):
            app._bots.create(BotCard(bot_id=name, name=name, role=name, description=name,
                                     persona=f"PERSONA-{name.upper()}"))
        return app

    yield _make
    for app in apps:
        app.shutdown()


@contextmanager
def _busy(app: ChatApp, bot_id: str):
    """Keep ``bot_id`` at other work; the yielded call lets it go."""

    async def hold() -> None:
        async with app._runtime.workspaces.lease(bot_id):
            held.set()
            await release.wait()

    held, release = asyncio.Event(), asyncio.Event()
    holder = asyncio.run_coroutine_threadsafe(hold(), app._loop)
    asyncio.run_coroutine_threadsafe(held.wait(), app._loop).result(5)

    def let_go() -> None:
        app._loop.call_soon_threadsafe(release.set)

    try:
        yield let_go
    finally:
        let_go()
        holder.result(5)


@contextmanager
def _server(app: ChatApp, root: Path):
    httpd = make_server(host="127.0.0.1", port=0, webui=ROOT / "thyca" / "webui",
                        facade=MemoryFacade(root, timezone_name="Asia/Ho_Chi_Minh"), chat=app)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        thread.join(timeout=2)
        httpd.server_close()


def _open(url: str, data: bytes | None = None):
    return urlopen(Request(url, data=data, headers={"Content-Type": "application/json"}), timeout=5)


def _next(response) -> dict:
    return json.loads(response.readline().decode("utf-8"))


def _rest(response) -> list[dict]:
    return [json.loads(line) for line in response.read().decode("utf-8").splitlines() if line]


def test_b1_a_message_to_a_busy_bot_says_so_until_the_bot_starts(app_for, tmp_path: Path) -> None:
    app = app_for(Model())
    app.bot_dm("helper")
    door = "/api/bots/helper/dm/turn/stream"
    with (
        _server(app, tmp_path) as base,
        _busy(app, "helper") as let_go,
        _open(base + door, b'{"text":"hello"}') as mine,
        _open(base + door) as other_tab,
    ):
        assert _next(mine) == {"type": "turn.queued", "bot_id": "helper"}
        assert _next(other_tab) == {"type": "turn.queued", "bot_id": "helper"}
        let_go()
        lines = _rest(mine)
        assert [line["type"] for line in lines] == [
            "turn.accepted", "llm.started", "llm.finished", "turn.completed"]
        assert lines[-1]["detail"]["reply"] == "helper answer"


def test_b1_a_free_bot_is_not_called_busy(app_for) -> None:
    app = app_for(Model())
    seen: list = []
    app.turn(app.bot_dm("asker")["conversation_id"], "ask the helper", event_sink=seen.append)
    assert "turn.queued" not in [event.type for event in seen]
    assert [event.bot_id for event in seen if event.type == "turn.accepted"] == ["asker", "helper"]


def test_b1_a_message_stopped_while_it_waits_ends_as_stopped(app_for, tmp_path: Path) -> None:
    app = app_for(Model())
    room = app.bot_dm("helper")["conversation_id"]
    with _server(app, tmp_path) as base, _busy(app, "helper"), _open(
        base + "/api/bots/helper/dm/turn/stream", b'{"text":"hello"}'
    ) as mine:
        assert _next(mine)["type"] == "turn.queued"
        app.cancel(room)
        assert [line["type"] for line in _rest(mine)] == ["turn.cancelled"]


@pytest.mark.parametrize("place", ["dm", "group"])
def test_b2_the_page_hears_who_waits_for_whom_and_b4_the_asker_does_not(
    app_for, tmp_path: Path, monkeypatch, place: str
) -> None:
    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 5)
    model = Model()
    app = app_for(model)
    room = (AdminStore(tmp_path).create_group(["asker", "helper"], title="Team").ref.id
            if place == "group" else app.bot_dm("asker")["conversation_id"])
    seen: list[dict] = []
    rounds_while_waiting: list[int] = []
    with _busy(app, "helper") as let_go:

        def sink(event) -> None:
            line = event.to_dict()
            seen.append(line)
            if line["type"] == "turn.queued":
                rounds_while_waiting.append(model.asker_rounds)
                threading.Timer(0.3, let_go).start()

        detail = app.turn(room, "@asker ask the helper", event_sink=sink)
    assert detail["reply"] == "asker done"
    queued = [line for line in seen if line["type"] == "turn.queued"]
    assert queued == [{"type": "turn.queued", "bot_id": "helper", "asked_by": "asker"}]
    order = [line["type"] for line in seen if line["bot_id"] == "helper"]
    assert order[:3] == ["turn.queued", "turn.dequeued", "turn.accepted"]
    assert order.count("turn.dequeued") == 1
    assert rounds_while_waiting == [1]
    assert model.asker_rounds == 2
    assert json.loads(model.told[0])["reply"] == "helper answer"
    assert "busy" not in model.told[0]


def test_b3_the_asker_learns_that_the_other_bot_never_started(app_for, monkeypatch) -> None:
    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 0.4)
    model = Model()
    app = app_for(model)
    with _busy(app, "helper"):
        app.turn(app.bot_dm("asker")["conversation_id"], "ask the helper")
    assert model.told == [
        "bot_send failed: helper was busy with other work and did not start on this request "
        "within 0.4 seconds; the request was taken back."]


class Script:
    """Every bot calls ``bot_send`` once for each name in ``asks[bot]``, then answers."""

    def __init__(self, asks: dict[str, list[str]], delay: dict[str, float] | None = None) -> None:
        self.asks = asks
        self.delay = delay or {}
        self.heard: dict[str, list[str]] = {"asker": [], "helper": [], "third": []}

    async def chat(self, messages, tools=None):
        system = messages[0].content or ""
        who = next(name for name in self.heard if f"PERSONA-{name.upper()}" in system)
        self.heard[who].append(messages[-1].content or "")
        await asyncio.sleep(self.delay.get(who, 0))
        targets = self.asks.pop(who, [])
        if not targets:
            return ChatReply(content=f"{who} done", model="m")
        return ChatReply(content=None, model="m", tool_calls=[
            ToolCall(id=f"{who}-{name}", name="bot_send",
                     arguments={"bot_id": name, "message": f"QUESTION-FOR-{name.upper()}"})
            for name in targets])


def _add_third(app: ChatApp) -> None:
    app._bots.create(BotCard(bot_id="third", name="third", role="third", description="third",
                             persona="PERSONA-THIRD"))


def _group(root: Path) -> str:
    return AdminStore(root).create_group(["asker", "helper"], title="Team").ref.id


def _rows(app: ChatApp, room: str) -> list[str]:
    return [m.content or "" for m in app._conversations.store.load(room).messages]


def _until(ready) -> None:
    end = time.monotonic() + 5
    while not ready():
        assert time.monotonic() < end
        time.sleep(0.01)


def _background(run) -> threading.Thread:
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread


def test_s3_a_waiting_question_is_not_read_as_mail_by_other_work(app_for, tmp_path: Path) -> None:
    model = Script({"asker": ["helper"]})
    app = app_for(model)
    room, queued = _group(tmp_path), []
    with _busy(app, "helper"):
        mine = _background(lambda: app.turn(
            app.bot_dm("helper")["conversation_id"], "my own words", event_sink=queued.append))
        _until(lambda: queued)
        asking = _background(lambda: app.turn(room, "@asker go", event_sink=queued.append))
        _until(lambda: [e for e in queued if e.type == "turn.queued" and e.asked_by == "asker"])
    mine.join(5)
    asking.join(5)
    assert len(model.heard["helper"]) == 2
    assert "my own words" in model.heard["helper"][0]
    assert ["QUESTION-FOR-HELPER" in text for text in model.heard["helper"]] == [False, True]


def test_the_user_sees_a_waiting_question_in_the_open_work(app_for, tmp_path: Path) -> None:
    app = app_for(Script({"asker": ["helper"]}))
    room, seen = app.bot_dm("asker")["conversation_id"], []
    with _busy(app, "helper") as let_go:
        asking = _background(lambda: app.turn(room, "go", event_sink=seen.append))
        _until(lambda: [event for event in seen if event.type == "turn.queued"])
        waiting = app.bot_work("asker")["open"]
        let_go()
        asking.join(5)
    assert [(unit["title"], unit["waiting_on"]) for unit in waiting] == [("QUESTION-FOR-HELPER", "helper")]
    assert app.bot_work("asker")["open"] == []


def test_a_request_that_could_not_be_given_can_still_be_read_as_mail(app_for) -> None:
    app = app_for(Script({"asker": ["helper"], "helper": ["asker"]}))
    app.turn(app.bot_dm("asker")["conversation_id"], "go")
    assert [mail.payload for mail in app._runtime._bus.drain("asker")] == ["QUESTION-FOR-ASKER"]


def test_held_mail_keeps_its_place_and_leaves_with_a_stop_of_the_bot(app_for) -> None:
    app = app_for(Model())
    bus = app._runtime._bus
    bus.register("helper")
    room = app.bot_dm("asker")["conversation_id"]
    first, held, last = (
        bus.send(sender="asker", recipient="helper", conversation_id=room, kind="message", payload=text)
        for text in ("first", "held", "last"))
    bus.hold(held.span_id)
    assert [mail.payload for mail in bus.drain("helper")] == ["first", "last"]
    assert bus.drain_matching("helper", lambda mail: True) == []
    assert [event.envelope.span_id for event in bus.drain_log(room)] == [first.span_id, last.span_id]
    assert [mail.payload for mail in bus.pending_for("helper")] == ["held"]
    stop = _stop_spec(SimpleNamespace(bots=app._bots, runtime=app._runtime))
    told = asyncio.run_coroutine_threadsafe(stop.handler({"bot_id": "helper"}), app._loop).result(5)
    assert json.loads(told)["queued_dropped"] == 1 and bus.pending("helper") == 0


def test_s3_a_waiting_question_is_not_in_the_chat_before_the_bot_starts(app_for) -> None:
    model = Script({"asker": ["helper", "third"]})
    app = app_for(model)
    _add_third(app)
    room, seen = app.bot_dm("asker")["conversation_id"], []

    def turn() -> None:
        with suppress(TurnCancelled):
            app.turn(room, "go", event_sink=seen.append)

    with _busy(app, "helper"):
        asking = _background(turn)
        _until(lambda: any("third done" in row for row in _rows(app, room)))
        assert any("QUESTION-FOR-THIRD" in row for row in _rows(app, room))
        assert not any("QUESTION-FOR-HELPER" in row for row in _rows(app, room))
        app.cancel(room)
        asking.join(5)
    assert not any("QUESTION-FOR-HELPER" in row for row in _rows(app, room))


def test_a_question_that_waited_is_in_the_chat_once_the_bot_answered(app_for) -> None:
    model = Script({"asker": ["helper", "third"]})
    app = app_for(model)
    _add_third(app)
    room = app.bot_dm("asker")["conversation_id"]
    with _busy(app, "helper") as let_go:
        asking = _background(lambda: app.turn(room, "go"))
        _until(lambda: any("third done" in row for row in _rows(app, room)))
        let_go()
        asking.join(5)
    rows = _rows(app, room)
    asked, answered = rows.index("QUESTION-FOR-HELPER"), rows.index("helper done")
    assert asked < answered and rows.count("QUESTION-FOR-HELPER") == 1


def test_b2a_a_group_hears_nothing_of_a_wait_for_a_bot_outside(app_for, tmp_path: Path) -> None:
    model = Script({"asker": ["third"]})
    app = app_for(model)
    _add_third(app)
    seen: list = []
    with _busy(app, "third") as let_go:
        threading.Timer(0.3, let_go).start()
        app.turn(_group(tmp_path), "@asker go", event_sink=seen.append)
    assert model.heard["third"]
    assert "third" not in {event.bot_id for event in seen}
    assert not [event for event in seen if event.type in ("turn.queued", "turn.dequeued")]


def test_b2_the_page_hears_that_a_nested_wait_ended_with_the_bot_that_waited(
    app_for, monkeypatch
) -> None:
    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 0.6)
    model = Script({"asker": ["helper"], "helper": ["third"]}, delay={"helper": 0.3})
    app = app_for(model)
    _add_third(app)
    seen: list[dict] = []
    with _busy(app, "third"):
        app.turn(app.bot_dm("asker")["conversation_id"], "go",
                 event_sink=lambda event: seen.append(event.to_dict()))
    waits = [line for line in seen if line["type"] in ("turn.queued", "turn.dequeued")]
    assert waits == [
        {"type": "turn.queued", "bot_id": "third", "asked_by": "helper"},
        {"type": "turn.dequeued", "bot_id": "third", "asked_by": "helper"},
    ]
    last_round = max(i for i, line in enumerate(seen) if line["type"] == "llm.started")
    assert seen.index(waits[1]) < last_round


def test_only_a_request_that_really_waits_is_announced(app_for) -> None:
    app = app_for(Model())
    registry = app._runtime.workspaces
    told: list[str] = []

    async def hold(name: str, first: asyncio.Event, go: asyncio.Event, then: str | None = None) -> None:
        async with registry.lease(name, on_wait=lambda: told.append(f"free {name}")):
            first.set()
            await go.wait()
            if then:
                with suppress(WorkspaceTurnConflict):
                    async with registry.lease(then, on_wait=lambda: told.append(f"{name}->{then}")):
                        pass

    async def cycle() -> None:
        a, b, go = asyncio.Event(), asyncio.Event(), asyncio.Event()
        both = asyncio.gather(hold("asker", a, go, "helper"), hold("helper", b, go, "asker"))
        await a.wait()
        await b.wait()
        go.set()
        await asyncio.wait_for(both, 5)

    asyncio.run_coroutine_threadsafe(cycle(), app._loop).result(10)
    assert told == ["asker->helper"]


def test_the_event_carries_bot_ids_only() -> None:
    for kind in ("turn.queued", "turn.dequeued"):
        event = TurnEvent(type=kind, bot_id="helper", asked_by="not an id <b>")
        assert event.to_dict() == {"type": kind, "bot_id": "helper"}
    with pytest.raises(ValueError, match="asked_by"):
        TurnEvent(type="turn.accepted", bot_id="helper", asked_by="asker")


def test_b3_the_asker_learns_that_the_other_bot_did_not_finish(app_for, monkeypatch) -> None:
    monkeypatch.setattr(peer, "REPLY_LIMIT_S", 0.4)
    model = Model(delay=30)
    app = app_for(model)
    app.turn(app.bot_dm("asker")["conversation_id"], "ask the helper")
    assert model.told == [
        "bot_send failed: helper started on this request but did not finish "
        "within 0.4 seconds; the request was stopped."]


_PAGE = r"""
bots.length = 0;
bots.push(...roster(['asker', 'helper', 'third'].map(id => ({ id, name: { asker: 'Asker', helper: 'Helper', third: 'Third' }[id], role: 'bot', agent_status: { state: 'idle' } }))));
currentConversation = 'dm:asker'; selectedBot = 'asker';
renderTeam();
const waiting = [];
let wake = null;
const reader = { read: () => new Promise(done => { if (waiting.length) done(waiting.shift()); else wake = done; }) };
installFetch(url => (url.endsWith('/turn/stream') ? { ok: true, status: 200, json: async () => ({}), body: { getReader: () => reader } } : url === '/api/bots' ? { bots: [] } : { conversations: [], groups: [], messages: [], exchanges: [] }));
const fire = async event => {
  const chunk = { done: false, value: new TextEncoder().encode(JSON.stringify(event) + '\n') };
  if (wake) { const done = wake; wake = null; done(chunk); } else waiting.push(chunk);
  await tick(5);
};
const read = () => ({
  time: $('.running-response .message-byline time')?.textContent ?? null,
  text: $('.running-response .live-message span:last-child')?.textContent ?? null,
  asker: $('#bot-asker .info-label').textContent,
  helper: $('#bot-helper .info-label').textContent,
  roles: ['asker', 'helper'].map(id => $(`#bot-${id} .bot-role`).textContent),
});
const out = {};
const step = async (name, event) => { await fire(event); out[name] = read(); };
void sendTurn('xin chào', 'asker');
await tick(5);
"""


def _page(body: str) -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return _run(node, _PAGE + body + "\nreturn out;", via="app")


def test_b1_the_page_says_that_the_bot_is_at_other_work() -> None:
    out = _page(r"""
        await step('queued', { type: 'turn.queued', bot_id: 'asker' });
        await step('accepted', { type: 'turn.accepted', bot_id: 'asker' });
    """)
    assert out["queued"]["time"] == "đang bận việc khác"
    assert out["queued"]["text"] == "Asker đang làm việc khác, xong sẽ tới bạn…"
    assert "Chờ bạn" not in out["queued"]["asker"]
    assert "Đang làm việc" in out["queued"]["asker"]
    assert out["accepted"]["time"] == "đang lắng nghe"
    assert out["accepted"]["text"] == "Mình đang đọc lời nhắn của bạn…"


def test_b2_the_page_says_who_waits_until_the_other_bot_starts() -> None:
    out = _page(r"""
        await fire({ type: 'turn.accepted', bot_id: 'asker' });
        await fire({ type: 'llm.started', round: 1, bot_id: 'asker' });
        await step('calling', { type: 'tool.started', name: 'bot_send', call_id: 'c1', bot_id: 'asker' });
        await step('queued', { type: 'turn.queued', bot_id: 'helper', asked_by: 'asker' });
        await step('beside', { type: 'tool.started', name: 'bash', call_id: 'c2', bot_id: 'asker' });
        await fire({ type: 'turn.dequeued', bot_id: 'helper', asked_by: 'asker' });
        await step('accepted', { type: 'turn.accepted', bot_id: 'helper' });
    """)
    assert out["queued"]["time"] == "đang chờ Helper (đang bận)"
    assert out["beside"]["time"] == "đang chờ Helper (đang bận)", "other work beside the wait does not hide it"
    assert out["queued"]["text"] == "Asker đang chờ Helper (đang bận)…"
    assert out["queued"]["roles"] == ["bot", "bot"], "nothing is exchanged yet"
    assert out["queued"]["helper"] == out["calling"]["helper"], "its other work is not this turn's to describe"
    assert out["accepted"]["time"] == "đang làm việc"
    assert out["accepted"]["text"] == out["calling"]["text"]


def test_b2_a_wait_further_down_names_both_bots_and_parallel_waits_end_one_by_one() -> None:
    out = _page(r"""
        await fire({ type: 'turn.accepted', bot_id: 'asker' });
        await fire({ type: 'tool.started', name: 'bot_send', call_id: 'c1', bot_id: 'asker' });
        await fire({ type: 'turn.accepted', bot_id: 'helper' });
        await step('deep', { type: 'turn.queued', bot_id: 'third', asked_by: 'helper' });
        await step('both', { type: 'turn.queued', bot_id: 'helper', asked_by: 'asker' });
        await step('one', { type: 'turn.dequeued', bot_id: 'helper', asked_by: 'asker' });
        await step('none', { type: 'turn.dequeued', bot_id: 'third', asked_by: 'helper' });
    """)
    assert out["deep"]["time"] == "Helper đang chờ Third (đang bận)"
    assert out["both"]["time"] == "đang chờ Helper (đang bận)"
    assert out["one"]["time"] == "Helper đang chờ Third (đang bận)"
    assert out["none"]["time"] == "đang làm việc"


def test_b2_only_the_wait_that_ended_leaves_the_page() -> None:
    out = _page(r"""
        getBot('third').name = '<i>Third</i>';
        await fire({ type: 'turn.accepted', bot_id: 'asker' });
        await fire({ type: 'turn.queued', bot_id: 'third', asked_by: 'asker' });
        await fire({ type: 'turn.queued', bot_id: 'third', asked_by: 'helper' });
        await step('same_bot', { type: 'turn.dequeued', bot_id: 'third', asked_by: 'helper' });
        await fire({ type: 'turn.queued', bot_id: 'helper', asked_by: 'asker' });
        await step('same_asker', { type: 'turn.dequeued', bot_id: 'helper', asked_by: 'asker' });
        out.tags = $$('.running-response i', document).filter(el => el.textContent === 'Third').length;
    """)
    assert out["same_bot"]["time"] == "đang chờ <i>Third</i> (đang bận)"
    assert out["same_asker"]["time"] == "đang chờ <i>Third</i> (đang bận)"
    assert out["same_asker"]["text"] == "Asker đang chờ <i>Third</i> (đang bận)…" and out["tags"] == 0


def test_b2_a_wait_that_ended_without_a_start_leaves_the_page() -> None:
    out = _page(r"""
        await fire({ type: 'turn.accepted', bot_id: 'asker' });
        await fire({ type: 'llm.content', delta: 'Để mình hỏi.', bot_id: 'asker' });
        await fire({ type: 'tool.started', name: 'bot_send', call_id: 'c1', bot_id: 'asker' });
        await step('queued', { type: 'turn.queued', bot_id: 'helper', asked_by: 'asker' });
        out.written = $('.running-response .stream-text').textContent;
        await step('ended', { type: 'turn.dequeued', bot_id: 'helper', asked_by: 'asker' });
        await fire({ type: 'tool.finished', name: 'bot_send', call_id: 'c1', ok: true, bot_id: 'asker' });
        await step('next', { type: 'llm.started', round: 2, bot_id: 'asker' });
        await step('later', { type: 'tool.started', name: 'bash', call_id: 'c2', bot_id: 'asker' });
    """)
    assert out["queued"]["time"] == "đang chờ Helper (đang bận)"
    assert out["written"] == "Để mình hỏi."
    assert out["ended"]["time"] == "đang làm việc"
    assert out["next"]["time"] == "đang suy nghĩ"
    assert out["later"]["time"] == "đang làm việc"


def test_the_page_shows_the_bot_that_really_answers_and_its_name_as_text() -> None:
    out = _page(r"""
        getBot('helper').name = '<i>Helper</i>';
        await step('queued', { type: 'turn.queued', bot_id: 'helper' });
        out.byline = $('.running-response .message-byline span').textContent;
        out.tags = $$('.running-response i', document).filter(el => el.textContent === 'Helper').length;
        await step('accepted', { type: 'turn.accepted', bot_id: 'helper' });
    """)
    assert out["byline"] == "<i>Helper</i>" and out["tags"] == 0
    assert out["queued"]["text"] == "<i>Helper</i> đang làm việc khác, xong sẽ tới bạn…"
    assert out["accepted"]["text"] == "Mình đang đọc lời nhắn của bạn…"

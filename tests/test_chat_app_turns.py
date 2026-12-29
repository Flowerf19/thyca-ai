from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, replace
from io import StringIO
from pathlib import Path

import httpx
import pytest
from seeded_config import seeded_config

from tests.test_cli import FakeLLM
from thyca.app.chat_app import ChatApp
from thyca.app.turns.bot import ConnectFactory
from thyca.app.turns.options import InvalidTurnOption
from thyca.bots.card import BotCard
from thyca.bots.room_context import fingerprint, public_room_messages
from thyca.configs import McpServerCfg, ModelCfg, ProviderEntry, default_config, load, save
from thyca.conversations.runtime import ConversationManager
from thyca.conversations.runtime.wire import is_group_reading
from thyca.core.protocol import Message, ToolCall
from thyca.llms.llm_base import ChatReply, LLMError
from thyca.tools.mcp import StartupDiagnostic
from thyca.tools.registry import ToolSpec
from thyca.vault import VaultService

_LIVE_TAGS = ("today", "today_elsewhere", "open_tasks", "memory_tasks", "recalled", "context_budget")


def _is_user_text(content: str | None, text: str) -> bool:
    return content == text or _only_live_sections(content or "", text)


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


def _app(tmp_path: Path, connect, **more) -> ChatApp:
    path = tmp_path / "config.json"
    if not path.exists():
        save(seeded_config(), path)
    return ChatApp(tmp_path, load(path), connect=connect, **more)


def test_turn_answers_and_persists(tmp_path: Path) -> None:
    llm = FakeLLM(ChatReply(content="pong"))
    app = _app(tmp_path, llm)
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "ping")["reply"] == "pong"
        assert llm.requests[0][0].role == "system"
        assert _only_live_sections(llm.requests[0][-1].content or "", "ping")
    finally:
        app.shutdown()
    manager = ConversationManager(tmp_path / "sessions")
    conversation = manager.continue_last()
    assert [(m.role, m.content) for m in conversation.messages] == [
        ("user", "ping"),
        ("assistant", "pong"),
    ]


def test_dm_is_remembered_after_a_restart(tmp_path: Path) -> None:
    first = FakeLLM(ChatReply(content="one"))
    app = _app(tmp_path, first)
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "first")["reply"] == "one"
    finally:
        app.shutdown()
    second = FakeLLM(ChatReply(content="two"))
    app = _app(tmp_path, second)
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "again")["reply"] == "two"
        roles = [m.role for m in second.requests[0]]
        assert roles == ["system", "user", "assistant", "user"]
        users = [m.content for m in second.requests[0] if m.role == "user"]
        assert len(users) == 2 and users[0] == "first"
        assert _only_live_sections(users[1], "again")
    finally:
        app.shutdown()


def test_turn_registers_and_closes_configured_mcp_tools(tmp_path: Path, monkeypatch) -> None:
    class FakeManager:
        def __init__(self) -> None:
            self.servers = None
            self.closed = False

        async def schedule(self, servers):
            self.servers = servers
            return []

        async def sync(self, servers):
            self.servers = servers
            return [], []

        def tool_specs(self):
            async def ping(_args: dict) -> str:
                return "pong"

            return [
                ToolSpec(
                    name="echo__ping",
                    description="ping",
                    parameters={"type": "object", "properties": {}},
                    handler=ping,
                )
            ]

        def prompt_summary(self) -> str:
            return ""

        async def shutdown(self) -> None:
            self.closed = True

    manager = FakeManager()
    monkeypatch.setattr("thyca.app.chat_app.MCPManager", lambda: manager)
    cfg = replace(
        seeded_config(),
        mcpServers={"echo": McpServerCfg(command="ignored")},
    )
    save(cfg, tmp_path / "config.json")

    @dataclass
    class ToolCallingLLM:
        requests: list[list[Message]] = field(default_factory=list)
        schemas: list[list[dict] | None] = field(default_factory=list)
        replies: list[ChatReply] = field(
            default_factory=lambda: [
                ChatReply(
                    content=None,
                    tool_calls=[ToolCall(id="c1", name="echo__ping")],
                ),
                ChatReply(content="done"),
            ]
        )

        async def chat(self, messages, tools=None):
            self.requests.append(list(messages))
            self.schemas.append(tools)
            return self.replies.pop(0)

    llm = ToolCallingLLM()
    app = _app(tmp_path, llm)
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "ping")["reply"] == "done"
        assert manager.servers == {"echo": cfg.mcpServers["echo"]}
        assert any(item["function"]["name"] == "echo__ping" for item in llm.schemas[0])
    finally:
        app.shutdown()
    assert manager.closed


def test_mcp_diagnostic_includes_server_name(tmp_path: Path, monkeypatch) -> None:
    class FakeManager:
        async def schedule(self, servers):
            return []

        async def sync(self, servers):
            return [StartupDiagnostic("remote", False, "failed to start")], []

        def tool_specs(self):
            return []

        def prompt_summary(self) -> str:
            return ""

        async def shutdown(self) -> None:
            return

    monkeypatch.setattr("thyca.app.chat_app.MCPManager", FakeManager)
    err = StringIO()
    app = _app(tmp_path, FakeLLM(ChatReply(content="ok")), stderr=err)
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "hi")["reply"] == "ok"
    finally:
        app.shutdown()
    assert err.getvalue().strip() == "warning: mcp remote: failed to start"


def test_model_override_does_not_persist(tmp_path: Path) -> None:
    cfg = replace(seeded_config(), models={"override-model": ModelCfg()})
    save(cfg, tmp_path / "config.json")
    before = load(tmp_path / "config.json").provider.model
    app = _app(tmp_path, FakeLLM(ChatReply(content="ok")))
    try:
        dm = app.bot_dm("thyca")["conversation_id"]
        assert app.turn(dm, "hi", model="override-model")["reply"] == "ok"
    finally:
        app.shutdown()
    assert load(tmp_path / "config.json").provider.model == before


def test_unknown_model_override_is_rejected_cleanly(tmp_path: Path) -> None:
    save(seeded_config(), tmp_path / "config.json")
    app = _app(tmp_path, FakeLLM(ChatReply(content="unused")))
    try:
        dm = app.bot_dm("thyca")["conversation_id"]
        with pytest.raises(InvalidTurnOption, match="invalid model"):
            app.turn(dm, "hi", model="unknown-model")
    finally:
        app.shutdown()


def test_provider_error_is_safe(tmp_path: Path) -> None:
    class Boom:
        async def chat(self, messages, tools=None):
            raise LLMError("provider HTTP 401: denied [redacted]")

    app = _app(tmp_path, Boom())
    try:
        with pytest.raises(LLMError) as caught:
            app.turn(app.bot_dm("thyca")["conversation_id"], "hi")
    finally:
        app.shutdown()
    text = str(caught.value)
    assert "401" in text
    raw = json.dumps(default_config().to_dict())
    assert "sk-" not in text
    assert raw not in text


def test_factory_receives_registered_provider(tmp_path: Path, monkeypatch) -> None:
    cfg = replace(
        default_config(),
        providers={
            "default": ProviderEntry(baseUrl="https://a.invalid/v1"),
            "second": ProviderEntry(baseUrl="https://b.invalid/v1"),
        },
        defaultProvider="default",
        defaultModel="model-a",
        models={"model-a": ModelCfg(), "model-b": ModelCfg(provider="second")},
    )
    save(cfg, tmp_path / "config.json")
    captured = []
    llm = FakeLLM(ChatReply(content="stub-ok", model="model-b"))

    def create(api, provider):
        captured.append((api, provider))
        return llm

    monkeypatch.setattr(ConnectFactory, "create", create)
    app = _app(tmp_path, None)
    try:
        dm = app.bot_dm("thyca")["conversation_id"]
        assert app.turn(dm, "hi", model="model-b")["reply"] == "stub-ok"
        assert len(captured) == 1
        api, provider = captured[0]
        assert api == cfg.providers["second"].api
        assert provider.model == "model-b"
        assert provider.baseUrl == "https://b.invalid/v1"
    finally:
        app.shutdown()


def test_model_override_routes_to_its_provider_http_auth(
    tmp_path: Path, monkeypatch
) -> None:
    calls_a: list[dict] = []
    calls_b: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        call = {
            "url": str(request.url),
            "auth": request.headers.get("Authorization"),
            "model": body.get("model"),
        }
        if request.url.host == "a.invalid":
            calls_a.append(call)
            reply_model = "model-a"
        else:
            calls_b.append(call)
            reply_model = "model-b"
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
            json={
                "model": reply_model,
                "choices": [{"message": {"content": "stub-ok"}}],
            },
        )

    original_client = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return original_client(*args, **kwargs)

    monkeypatch.setattr("thyca.llms._http.httpx.AsyncClient", client_factory)
    cfg = replace(
        default_config(),
        providers={
            "default": ProviderEntry(
                baseUrl="https://a.invalid/v1", apiKey="sk-a"
            ),
            "second": ProviderEntry(
                baseUrl="https://b.invalid/v1", apiKey="sk-b"
            ),
        },
        defaultProvider="default",
        defaultModel="model-a",
        models={"model-a": ModelCfg(), "model-b": ModelCfg(provider="second")},
    )
    vault = VaultService(tmp_path)
    vault.unlock("thyca")
    save(cfg, tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, load(tmp_path / "config.json", vault=vault), connect=None, vault=vault)
    try:
        dm = app.bot_dm("thyca")["conversation_id"]
        assert app.turn(dm, "hi", model="model-b")["reply"] == "stub-ok"
        assert calls_a == []
        assert calls_b == [{
            "url": "https://b.invalid/v1/chat/completions",
            "auth": "Bearer sk-b",
            "model": "model-b",
        }]
    finally:
        app.shutdown()


def test_memory_carries_its_conversation(tmp_path: Path) -> None:
    remember = ChatReply(
        content=None,
        tool_calls=[
            ToolCall(
                id="c1",
                name="memory_note",
                arguments={"topic": "t", "summary": "s"},
            )
        ],
    )

    class SeqLLM:
        def __init__(self) -> None:
            self.requests: list[list[Message]] = []

        async def chat(self, messages, tools=None):
            self.requests.append(list(messages))
            return remember if len(self.requests) == 1 else ChatReply(content="done")

    app = _app(tmp_path, SeqLLM())
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "hi")["reply"] == "done"
    finally:
        app.shutdown()
    conversation = ConversationManager(tmp_path / "sessions").continue_last()
    (day_file,) = list((tmp_path / "memory").glob("*.md"))
    assert f'"chat":"{conversation.conversation_id}"' in day_file.read_text(encoding="utf-8")


def test_dm_belongs_to_thyca(tmp_path: Path) -> None:
    app = _app(tmp_path, FakeLLM(ChatReply(content="hi")))
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "hello")["reply"] == "hi"
    finally:
        app.shutdown()
    manager = ConversationManager(tmp_path / "sessions")
    conversation = manager.continue_last()
    assert conversation.dm_bot == "thyca"
    assert conversation.bots == ["thyca"]


def test_dm_stays_the_same_after_a_newer_group(tmp_path: Path) -> None:
    app = _app(tmp_path, FakeLLM(ChatReply(content="hi")))
    try:
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "first")["reply"] == "hi"
        app._bots.create(BotCard(
            bot_id="coder", name="Coder", role="Coder", description="Codes.",
            persona="You code.",
        ))
        app.create(bots=["thyca", "coder"])
        assert app.turn(app.bot_dm("thyca")["conversation_id"], "second")["reply"] == "hi"
        dm = app.bot_dm("thyca")
    finally:
        app.shutdown()
    assert dm["kind"] == "dm" and dm["dm"] == "thyca"
    assert [m["content"] for m in dm["messages"] if m["role"] == "user"] == ["first", "second"]


def test_turn_in_a_group_is_saved_there(tmp_path: Path) -> None:
    app = _app(tmp_path, FakeLLM(ChatReply(content="in-group")))
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="Coder", role="Coder", description="Codes.",
            persona="You code.",
        ))
        group_id = app.create(bots=["thyca", "coder"])["conversation_id"]
        assert app.turn(group_id, "hello")["reply"] == "in-group"
    finally:
        app.shutdown()
    reloaded = ConversationManager(tmp_path / "sessions").load(group_id)
    assert [m.content for m in reloaded.messages][-1] == "in-group"

class _ScriptedLLM:
    def __init__(self) -> None:
        self.replies: list[object] = []
        self.requests: list[list[Message]] = []

    async def chat(self, messages, tools=None):
        self.requests.append(list(messages))
        item = self.replies.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _fail_early_in_runtime(monkeypatch, state: dict) -> None:
    def create(api, provider):
        if state["failures_left"] > 0:
            state["calls_in_attempt"] = state.get("calls_in_attempt", 0) + 1
            if state["calls_in_attempt"] == 1:
                return None
            state["failures_left"] -= 1
            state["calls_in_attempt"] = 0
            raise RuntimeError("vault locked")
        return state["llm"]

    monkeypatch.setattr(ConnectFactory, "create", create)


def _log_rows(app: ChatApp, bot_id: str, room_id: str):
    return app._runtime.internal_conversation(bot_id, room_id).messages


def test_dm_retry_answers_new_question_missing_from_log(tmp_path: Path, monkeypatch) -> None:
    llm = _ScriptedLLM()
    llm.replies.extend([ChatReply(content="answer one"), ChatReply(content="answer two")])
    state = {"failures_left": 0, "llm": llm}
    _fail_early_in_runtime(monkeypatch, state)
    app = _app(tmp_path, None)
    try:
        dm = app.bot_dm("thyca")["conversation_id"]
        assert app.turn(dm, "ping")["reply"] == "answer one"

        time.sleep(1.05)
        state["failures_left"] = 1
        with pytest.raises(RuntimeError, match="vault locked"):
            app.turn(dm, "ping")

        room_users_before = [
            m for m in app._conversations.store.load(dm).messages if m.role == "user"
        ]
        log_before = _log_rows(app, "thyca", dm)
        assert [m.content for m in log_before if m.role == "user"] == ["ping"]
        assert [m.content for m in log_before if m.role == "assistant"] == ["answer one"]
        assert app._runtime.has_question("thyca", dm, room_users_before[-1]) is False

        assert app.turn(dm, retry=True)["reply"] == "answer two"
        prompt = llm.requests[-1]
        users_in_prompt = [m.content for m in prompt if m.role == "user"]
        assert _only_live_sections(users_in_prompt[-1], "ping")
        assert sum(_is_user_text(c, "ping") for c in users_in_prompt) == 2

        room_users = [m for m in app._conversations.store.load(dm).messages if m.role == "user"]
        assert [m.content for m in room_users] == ["ping", "ping"]
        log = _log_rows(app, "thyca", dm)
        assert [m.content for m in log if m.role == "user"] == ["ping", "ping"]
        assert [m.content for m in log if m.role == "assistant"] == ["answer one", "answer two"]
    finally:
        app.shutdown()


def test_dm_retry_fails_early_again_then_succeeds_once(tmp_path: Path, monkeypatch) -> None:
    llm = _ScriptedLLM()
    llm.replies.append(ChatReply(content="final answer"))
    state = {"failures_left": 1, "llm": llm}
    _fail_early_in_runtime(monkeypatch, state)
    app = _app(tmp_path, None)
    try:
        dm = app.bot_dm("thyca")["conversation_id"]
        with pytest.raises(RuntimeError, match="vault locked"):
            app.turn(dm, "only question")

        before_files = sorted(p for p in tmp_path.rglob("*") if p.is_file())
        room_user = [
            m for m in app._conversations.store.load(dm).messages if m.role == "user"
        ][-1]
        assert app._runtime.has_question("thyca", dm, room_user) is False
        after_files = sorted(p for p in tmp_path.rglob("*") if p.is_file())
        assert after_files == before_files

        state["failures_left"] = 1
        with pytest.raises(RuntimeError, match="vault locked"):
            app.turn(dm, retry=True)
        room_users = [m for m in app._conversations.store.load(dm).messages if m.role == "user"]
        assert [m.content for m in room_users] == ["only question"]

        assert app.turn(dm, retry=True)["reply"] == "final answer"
        last_user = [m.content or "" for m in llm.requests[-1] if m.role == "user"][-1]
        assert _only_live_sections(last_user, "only question")
        room_users = [m for m in app._conversations.store.load(dm).messages if m.role == "user"]
        assert [m.content for m in room_users] == ["only question"]
        log = _log_rows(app, "thyca", dm)
        assert [m.content for m in log if m.role == "user"] == ["only question"]
        assert [m.content for m in log if m.role == "assistant"] == ["final answer"]
    finally:
        app.shutdown()


def test_dm_retry_of_answered_or_post_log_failure_unchanged(tmp_path: Path, monkeypatch) -> None:
    llm = _ScriptedLLM()
    llm.replies.extend([
        ChatReply(content="first answer"),
        ChatReply(content="second answer"),
        RuntimeError("provider down"),
        ChatReply(content="recovered"),
    ])
    state = {"failures_left": 0, "llm": llm}
    _fail_early_in_runtime(monkeypatch, state)
    app = _app(tmp_path, None)
    try:
        dm = app.bot_dm("thyca")["conversation_id"]
        app.turn(dm, "question one")
        app.turn(dm, retry=True)
        log = _log_rows(app, "thyca", dm)
        assert [m.content for m in log if m.role == "user"] == ["question one"]
        assert [m.content for m in log if m.role == "assistant"] == ["second answer"]

        with pytest.raises(RuntimeError, match="provider down"):
            app.turn(dm, "question two")
        log_after_fail = _log_rows(app, "thyca", dm)
        assert [m.content for m in log_after_fail if m.role == "user"][-1] == "question two"
        app.turn(dm, retry=True)

        prompt_users = [m.content for m in llm.requests[-1] if m.role == "user"]
        assert _only_live_sections(prompt_users[-1], "question two")
        assert sum(_is_user_text(c, "question two") for c in prompt_users) == 1
        log_final = _log_rows(app, "thyca", dm)
        assert [m.content for m in log_final if m.role == "user"] == [
            "question one", "question two",
        ]
        assert [m.content for m in log_final if m.role == "assistant"] == [
            "second answer", "recovered",
        ]
    finally:
        app.shutdown()


def test_group_retry_without_log_row_delivers_question_once_and_unread_before_it(
    tmp_path: Path, monkeypatch
) -> None:

    llm = _ScriptedLLM()
    llm.replies.extend([
        ChatReply(content="thyca answer"),
        ChatReply(content="coder answer"),
        ChatReply(content="retried answer"),
        ChatReply(content="next answer"),
    ])
    state = {"failures_left": 0, "llm": llm}
    _fail_early_in_runtime(monkeypatch, state)
    app = _app(tmp_path, None)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="Coder", role="Coder", description="Codes.",
            persona="You code.",
        ))
        room_id = app.create(bots=["thyca", "coder"])["conversation_id"]
        app.turn(room_id, "@thyca opening")
        app.turn(room_id, "@coder side task")

        state["failures_left"] = 1
        with pytest.raises(RuntimeError, match="vault locked"):
            app.turn(room_id, "@thyca unique question")

        before_retry = list(app._conversations.store.load(room_id).messages)
        asked = [m for m in before_retry if m.role == "user"][-1]
        asked_index = next(
            i for i in range(len(before_retry) - 1, -1, -1)
            if before_retry[i].role == "user"
        )
        prior_public = public_room_messages(before_retry[:asked_index], "thyca")

        assert app.turn(room_id, retry=True)["reply"] == "retried answer"
        prompt = llm.requests[-1]
        group_rows = [m for m in prompt if is_group_reading(m)]
        plain_users = [
            m.content for m in prompt if m.role == "user" and not is_group_reading(m)
        ]
        joined_new_group = group_rows[-1].content or ""
        assert "side task" in joined_new_group
        assert "coder answer" in joined_new_group
        assert "unique question" not in joined_new_group
        assert _only_live_sections(plain_users[-1], "@thyca unique question")
        assert sum(_is_user_text(c, "@thyca unique question") for c in plain_users) == 1

        expected_cursor = (
            len(prior_public) + 1,
            fingerprint({
                "ts": asked.ts, "speaker": "user", "content": asked.content,
            }),
        )
        assert app._runtime.room_cursor("thyca", room_id) == expected_cursor

        room_users = [
            m.content for m in app._conversations.store.load(room_id).messages
            if m.role == "user"
        ]
        assert room_users == ["@thyca opening", "@coder side task", "@thyca unique question"]
        log = _log_rows(app, "thyca", room_id)
        assert [m.content for m in log if m.role == "user" and not is_group_reading(m)] == [
            "@thyca opening", "@thyca unique question",
        ]

        app.turn(room_id, "@thyca follow-up")
        next_group_rows = [m for m in llm.requests[-1] if is_group_reading(m)]
        assert len(next_group_rows) == len(group_rows)
        assert "unique question" not in "\n".join(m.content or "" for m in next_group_rows)
    finally:
        app.shutdown()


def test_group_retry_by_another_bot_runs_normal_turn_for_it(tmp_path: Path, monkeypatch) -> None:

    llm = _ScriptedLLM()
    llm.replies.extend([
        ChatReply(content="thyca first"),
        ChatReply(content="thyca takes over"),
    ])
    state = {"failures_left": 0, "llm": llm}
    _fail_early_in_runtime(monkeypatch, state)
    app = _app(tmp_path, None)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="Coder", role="Coder", description="Codes.",
            persona="You code.",
        ))
        room_id = app.create(bots=["thyca", "coder"])["conversation_id"]
        app.turn(room_id, "@thyca intro")

        state["failures_left"] = 1
        with pytest.raises(RuntimeError, match="vault locked"):
            app.turn(room_id, "@coder only coder saw this")

        app._bots.set_paused("coder", True)
        assert app.turn(room_id, retry=True)["reply"] == "thyca takes over"

        prompt = llm.requests[-1]
        plain_users = [
            m.content for m in prompt if m.role == "user" and not is_group_reading(m)
        ]
        assert _only_live_sections(plain_users[-1], "@coder only coder saw this")
        assert sum(_is_user_text(c, "@coder only coder saw this") for c in plain_users) == 1
        room_users = [
            m.content for m in app._conversations.store.load(room_id).messages
            if m.role == "user"
        ]
        assert room_users == ["@thyca intro", "@coder only coder saw this"]
        thyca_log = _log_rows(app, "thyca", room_id)
        assert [m.content for m in thyca_log if m.role == "user" and not is_group_reading(m)] == [
            "@thyca intro", "@coder only coder saw this",
        ]
        assert not any(m.role == "assistant" for m in _log_rows(app, "coder", room_id))
    finally:
        app.shutdown()

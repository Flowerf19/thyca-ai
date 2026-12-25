from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from io import StringIO
from pathlib import Path

import httpx
import pytest
from seeded_config import seeded_config

from tests.test_cli import FakeLLM
from thyca.app.chat_app import ChatApp, ConnectFactory
from thyca.app.turn_options import InvalidTurnOption
from thyca.bots.card import BotCard
from thyca.configs import McpServerCfg, ModelCfg, ProviderEntry, default_config, load, save
from thyca.conversations.runtime import ConversationManager
from thyca.core.protocol import Message, ToolCall
from thyca.llms.llm_base import ChatReply, LLMError
from thyca.tools.mcp import StartupDiagnostic
from thyca.tools.registry import ToolSpec
from thyca.vault import VaultService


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
        assert llm.requests[0][-1].content.split("\n<context_budget>\n")[0] == "ping"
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
        users = [m.content.split("\n<context_budget>\n")[0] for m in second.requests[0] if m.role == "user"]
        assert users == ["first", "again"]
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

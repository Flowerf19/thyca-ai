"""Per-bot model settings: settings.json ownership, registry hydration,
dedicated HTTP API, and runtime provider resolution (fake LLMs only)."""
from __future__ import annotations

import asyncio
import json
import threading
from dataclasses import replace
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
import yaml
from filelock import FileLock
from seeded_config import seeded_config

import thyca.bots.registry as registry_mod
from thyca.app.chat_app import ChatApp
from thyca.app.turns.bot import ConnectFactory
from thyca.bots.admin_tools import apply_card_edit
from thyca.bots.bus import new_span_id, new_trace_id
from thyca.bots.card import BotCard, BotLimits, BotModel
from thyca.bots.context import BotTurnContext, BotTurnScope
from thyca.bots.registry import BotRegistry, RegistryError
from thyca.bots.settings import (
    SettingsError,
    read_settings,
    strip_card_model_text,
    validate_model_id,
    validate_thinking,
)
from thyca.bots.settings import write_settings as _write_settings
from thyca.configs import ModelCfg, ProviderEntry, default_config, load, save
from thyca.conversations.runtime import ConversationManager
from thyca.core.protocol import Message
from thyca.llms.llm_base import ChatReply
from thyca.memories.facade import MemoryFacade
from thyca.serve import default_webui, make_server

LEGACY_TWIN = """\
---
name: coder
role: Coder
description: Writes code.
tint: accent
version: 1
model:
  id: legacy-model
  thinking: legacy-effort
custom_note: keep me
bash: ask
memory:
  read: true
  write: true
schedule: null
---

You write code.
Second persona line.
"""


def _registry(root: Path) -> BotRegistry:
    reg = BotRegistry(root)
    reg.ensure_thyca()
    assert (root / "bots" / "thyca" / "settings.json").is_file()
    return reg


def _legacy_bot(root: Path, bot_id: str = "coder") -> BotRegistry:
    reg = _registry(root)
    dest = root / "bots" / bot_id
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "TWIN.md").write_text(LEGACY_TWIN, encoding="utf-8")
    return reg


def test_create_persists_settings_and_strips_twin(tmp_path: Path) -> None:
    reg = _registry(tmp_path)
    created = reg.create(BotCard(
        bot_id="coder", name="coder", role="Coder",
        description="Writes code.", persona="You write code.",
        model=BotModel(id="m1", thinking="high"),
    ))
    assert created.model == BotModel(id="m1", thinking="high")
    payload = json.loads((tmp_path / "bots" / "coder" / "settings.json").read_text())
    assert payload == {"model": {"id": "m1", "thinking": "high"}}
    twin = (tmp_path / "bots" / "coder" / "TWIN.md").read_text()
    assert "model:" not in twin.split("---")[1]
    assert "You write code." in twin


def test_legacy_read_falls_back_with_zero_writes(tmp_path: Path) -> None:
    reg = _legacy_bot(tmp_path)
    before = (tmp_path / "bots" / "coder" / "TWIN.md").read_bytes()
    doc = reg.get("coder")
    assert doc.ok and doc.card is not None
    assert doc.card.model == BotModel(id="legacy-model", thinking="legacy-effort")
    assert not (tmp_path / "bots" / "coder" / "settings.json").exists()
    assert (tmp_path / "bots" / "coder" / "TWIN.md").read_bytes() == before
    assert (tmp_path / "bots" / "coder" / "custom.lock").exists() is False


def test_legacy_save_strips_only_model_preserving_persona(tmp_path: Path) -> None:
    reg = _legacy_bot(tmp_path)
    updated = reg.update_settings("coder", BotModel(id="m2", thinking=None))
    assert updated.model == BotModel(id="m2", thinking=None)
    payload = json.loads((tmp_path / "bots" / "coder" / "settings.json").read_text())
    assert payload == {"model": {"id": "m2", "thinking": None}}
    twin = (tmp_path / "bots" / "coder" / "TWIN.md").read_text()
    assert "custom_note: keep me" in twin
    assert "You write code.\nSecond persona line.\n" in twin
    assert "legacy-model" not in twin
    assert twin.count("---") == 2


def test_settings_precedence_over_conflicting_legacy(tmp_path: Path) -> None:

    reg = _legacy_bot(tmp_path)
    reg.update_settings("coder", BotModel(id="settings-model", thinking="low"))
    twin_path = tmp_path / "bots" / "coder" / "TWIN.md"
    text = twin_path.read_text(encoding="utf-8")
    assert "\nmodel:" not in text.split("---")[1]
    head, body = text.split("---\n", 1)[1].split("\n---", 1)
    front = yaml.safe_load(head) or {}
    assert "model" not in front
    front = {"model": {"id": "legacy-model", "thinking": "high"}, **front}
    twin_path.write_text(
        "---\n" + yaml.safe_dump(front, allow_unicode=True, sort_keys=False)
        + "---" + body,
        encoding="utf-8",
    )
    assert "legacy-model" in twin_path.read_text(encoding="utf-8")
    doc = reg.get("coder")
    assert doc.ok and doc.card is not None
    assert doc.card.model == BotModel(id="settings-model", thinking="low")


def test_missing_settings_falls_back_to_legacy_model(tmp_path: Path) -> None:
    reg = _registry(tmp_path)
    dest = tmp_path / "bots" / "plain"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "TWIN.md").write_text(
        LEGACY_TWIN.replace("legacy-model", "default").replace(
            "  thinking: legacy-effort\n", ""),
        encoding="utf-8",
    )
    doc = reg.get("plain")
    assert doc.ok and doc.card is not None
    assert doc.card.model == BotModel(id="default", thinking=None)
    assert not (dest / "settings.json").exists()


def test_corrupt_settings_marks_invalid_without_fallback(tmp_path: Path) -> None:
    reg = _legacy_bot(tmp_path)
    path = tmp_path / "bots" / "coder" / "settings.json"
    for bad in (
        "{not json",
        "[1, 2]",
        '{"model": {"id": ""}}',
        '{"model": {"id": "x", "thinking": ""}}',
        '{"model": {"id": "x", "extra": 1}}',
        '{"other": 1}',
        '{"model": "x"}',
        '{"model": {"thinking": "low"}}',
    ):
        path.write_text(bad, encoding="utf-8")
        doc = reg.get("coder")
        assert not doc.ok and doc.card is None, bad
        with pytest.raises(RegistryError):
            reg.require("coder")


def test_atomic_failure_retains_original(tmp_path: Path, monkeypatch) -> None:
    reg = _legacy_bot(tmp_path)
    reg.update_settings("coder", BotModel(id="good", thinking=None))
    settings_path = tmp_path / "bots" / "coder" / "settings.json"
    twin_path = tmp_path / "bots" / "coder" / "TWIN.md"
    before_settings = settings_path.read_bytes()
    before_twin = twin_path.read_bytes()

    def _boom(*args, **kwargs):
        raise OSError("disk gone")

    monkeypatch.setattr("thyca.bots.settings.atomic_write_text", _boom)
    with pytest.raises((RegistryError, SettingsError, OSError)):
        reg.update_settings("coder", BotModel(id="bad", thinking=None))
    assert settings_path.read_bytes() == before_settings
    assert twin_path.read_bytes() == before_twin
    assert reg.get("coder").card is not None
    assert reg.get("coder").card.model == BotModel(id="good", thinking=None)


def test_mode_and_traversal_and_symlink_rejection(tmp_path: Path) -> None:
    reg = _legacy_bot(tmp_path)
    reg.update_settings("coder", BotModel(id="m", thinking=None))
    mode = (tmp_path / "bots" / "coder" / "settings.json").stat().st_mode & 0o777
    assert mode == 0o600
    for bad_id in ("../x", "A", "", "x" * 65, "a/b", "."):
        with pytest.raises((RegistryError, SettingsError)):
            reg.update_settings(bad_id, BotModel(id="m"))
        assert not reg.get(bad_id).ok
    real = tmp_path / "realdir"
    real.mkdir()
    link = tmp_path / "bots" / "ghost"
    try:
        link.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unsupported")
    with pytest.raises(SettingsError):
        read_settings(tmp_path, "ghost")
    with pytest.raises((RegistryError, SettingsError)):
        reg.update_settings("ghost", BotModel(id="m"))
    target = tmp_path / "bots" / "coder" / "settings.json"
    target.unlink()
    target.symlink_to(tmp_path / "bots" / "thyca" / "settings.json")
    with pytest.raises(SettingsError):
        read_settings(tmp_path, "coder")


def test_update_card_and_pause_retain_model(tmp_path: Path) -> None:
    reg = _legacy_bot(tmp_path)
    card = reg.require("coder")
    edited = apply_card_edit(card, {"role": "Senior Coder"})
    updated = reg.update_card("coder", edited)
    assert updated.role == "Senior Coder"
    assert updated.model == BotModel(id="legacy-model", thinking="legacy-effort")
    assert "model:" not in (tmp_path / "bots" / "coder" / "TWIN.md").read_text().split("---")[1]
    paused = reg.set_paused("coder", True)
    assert paused.paused is True
    assert paused.model == BotModel(id="legacy-model", thinking="legacy-effort")
    restored = reg.set_paused("coder", False)
    assert restored.paused is False
    assert restored.model == BotModel(id="legacy-model", thinking="legacy-effort")


def test_ensure_thyca_seeds_only_new_system_bot(tmp_path: Path) -> None:
    reg = BotRegistry(tmp_path)
    reg.ensure_thyca()
    assert (tmp_path / "bots" / "thyca" / "settings.json").is_file()
    (tmp_path / "bots" / "thyca" / "settings.json").unlink()
    reg.ensure_thyca()
    assert not (tmp_path / "bots" / "thyca" / "settings.json").exists()
    doc = reg.get("thyca")
    assert doc.ok and doc.card is not None
    assert doc.card.model is None


def test_strip_card_model_text_round_trip() -> None:
    stripped = strip_card_model_text(LEGACY_TWIN)
    assert "custom_note: keep me" in stripped
    assert "You write code.\nSecond persona line.\n" in stripped
    assert "model:" not in stripped.split("---")[1]
    with pytest.raises(SettingsError):
        strip_card_model_text("no frontmatter")


class _RecordingLLM:
    def __init__(self, reply: ChatReply | None = None) -> None:
        self.reply = reply or ChatReply(content="ok", model="test-model")
        self.requests: list = []

    async def chat(self, messages, tools=None):
        self.requests.append(list(messages))
        return self.reply

    async def aclose(self) -> None:
        return None


def _runtime_config() -> object:
    return replace(
        default_config(),
        providers={
            "default": ProviderEntry(baseUrl="https://global.invalid/v1", apiKey="k"),
            "card-provider": ProviderEntry(baseUrl="https://card.invalid/v1", apiKey="k"),
        },
        defaultProvider="default",
        defaultModel="global-model",
        models={
            "global-model": ModelCfg(),
            "card-model": ModelCfg(
                provider="card-provider",
                reasoningEfforts=("low", "custom"),
            ),
        },
    )


def _runtime_app(root: Path, llm: _RecordingLLM, monkeypatch) -> tuple[ChatApp, list]:

    save(_runtime_config(), root / "config.json")
    captured: list = []

    def create(api, provider):
        captured.append(provider)
        return llm

    monkeypatch.setattr(ConnectFactory, "create", create)
    app = ChatApp(root, load(root / "config.json"))
    return app, captured


def test_turn_uses_saved_model_and_effort(tmp_path: Path, monkeypatch) -> None:
    llm = _RecordingLLM()
    app, captured = _runtime_app(tmp_path, llm, monkeypatch)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder",
            description="Writes code.", persona="",
        ))
        app._bots.update_settings(
            "coder", BotModel(id="card-model", thinking="custom")
        )
        app.turn(app.bot_dm("coder")["conversation_id"], "hello coder")
        app.turn(app.bot_dm("thyca")["conversation_id"], "hello thyca")
        assert [p.model for p in captured] == ["card-model", "global-model"]
        assert [p.baseUrl for p in captured] == [
            "https://card.invalid/v1", "https://global.invalid/v1",
        ]
        assert [p.reasoningEffort for p in captured] == ["custom", "high"]
        assert captured[0].reasoningEfforts == ("low", "custom")
    finally:
        app.shutdown()


def test_explicit_override_wins_without_overwriting_settings(
    tmp_path: Path, monkeypatch,
) -> None:
    llm = _RecordingLLM()
    app, captured = _runtime_app(tmp_path, llm, monkeypatch)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder",
            description="Writes code.", persona="",
            model=BotModel(id="card-model", thinking="custom"),
        ))
        room = app.bot_dm("coder")["conversation_id"]
        app.turn(room, "override me", model="global-model", effort="max")
        assert captured[-1].model == "global-model"
        assert captured[-1].reasoningEffort == "max"
        settings = json.loads(
            (tmp_path / "bots" / "coder" / "settings.json").read_text()
        )
        assert settings == {"model": {"id": "card-model", "thinking": "custom"}}
        app.turn(room, "back to saved")
        assert captured[-1].model == "card-model"
        assert captured[-1].reasoningEffort == "custom"
    finally:
        app.shutdown()


def test_operations_and_compact_honor_saved_settings(
    tmp_path: Path, monkeypatch,
) -> None:

    llm = _RecordingLLM(ChatReply(content="summary", model="card-model"))
    app, captured = _runtime_app(tmp_path, llm, monkeypatch)
    compact_models: list = []

    async def compact_stub(summarizer, conversations, **kwargs):
        compact_models.append(kwargs["model"])
        return {"compacted": False, "summary": None}

    monkeypatch.setattr("thyca.app.conversation_admin.service.compact_with_llm", compact_stub)
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder",
            description="Writes code.", persona="",
        ))
        app._bots.update_settings(
            "coder", BotModel(id="card-model", thinking="low")
        )
        group = app.create(bots=["thyca", "coder"])["conversation_id"]
        app.turn(group, "@coder build it")
        ops = app.bot_operations(group, "coder")
        assert ops["model"]["id"] == "card-model"
        assert ops["model"]["provider"] == "card-provider"
        assert ops["model"]["reasoning_effort"] == "low"
        assert captured[-1].model == "card-model"
        assert captured[-1].reasoningEffort == "low"
        room = app._conversations.store.load(group)
        window = app._webui.window_for(room)
        internal = app._runtime.internal_conversation("coder", group)
        store = app._runtime._canonical_store("coder", window, internal.conversation_id)

        manager = ConversationManager(store=store)
        manager.load(internal.conversation_id)
        for index in range(4):
            manager.append(Message(role="user", content=f"old user {index} " + "u" * 1200))
            manager.append(Message(role="assistant", content=f"old assistant {index} " + "a" * 1200))
        app.compact_conversation(group)
        assert "card-model" in compact_models
    finally:
        app.shutdown()


def test_a2a_recipient_uses_own_thinking(tmp_path: Path, monkeypatch) -> None:

    llm = _RecordingLLM()
    app, captured = _runtime_app(tmp_path, llm, monkeypatch)
    app._background_jobs._flush_bot_memory = lambda *a, **k: asyncio.sleep(0, result=None)
    try:
        app._bots.create(BotCard(
            bot_id="sender", name="sender", role="S",
            description="Sends.", persona="",
            model=BotModel(id="card-model", thinking="custom"),
        ))
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder",
            description="Writes code.", persona="",
            model=BotModel(id="card-model", thinking="low"),
        ))
        group = app.create(bots=["sender", "coder"])["conversation_id"]
        envelope = app._runtime.send(
            sender="sender", recipient="coder", kind="delegate",
            conversation_id=group, payload="do the thing",
        )
        scope = BotTurnScope(
            store=app._conversations.store, act=app._act, tools=app._tools,
            memory=app._memory, state=app._state, zone=app._zone,
            injected_connect=None,
        )
        ctx = BotTurnContext(
            sender_id="sender", room_id=group, trace_id=new_trace_id(),
            span_id=new_span_id(), scope=scope,
            turn_cfg=app._current_cfg(),
        )
        asyncio.run(app._deliver_envelope(envelope, ctx))
        assert captured[-1].model == "card-model"
        assert captured[-1].reasoningEffort == "low"
        envelope2 = app._runtime.send(
            sender="sender", recipient="coder", kind="delegate",
            conversation_id=group, payload="do it fast",
        )
        ctx2 = BotTurnContext(
            sender_id="sender", room_id=group, trace_id=new_trace_id(),
            span_id=new_span_id(), scope=scope,
            turn_cfg=app._current_cfg(), effort_override="custom",
        )
        reply2 = asyncio.run(app._deliver_envelope(envelope2, ctx2))
        assert reply2 == "ok", reply2
        assert captured[-1].reasoningEffort == "custom"
    finally:
        app.shutdown()


class _IdleLLM:
    async def chat(self, messages, tools=None):
        return ChatReply(content="unused")


def _chat_app(root: Path) -> ChatApp:
    save(seeded_config(provider_id="default"), root / "config.json")
    app = ChatApp(root, load(root / "config.json"), connect=_IdleLLM())
    app._bots.create(BotCard(
        bot_id="coder", name="coder", role="Coder",
        description="Writes code.", persona="",
    ))
    app._bots.create(BotCard(
        bot_id="designer", name="designer", role="Designer",
        description="Designs.", persona="",
    ))
    return app


def _serve(root: Path, app: ChatApp):
    server = make_server(
        host="127.0.0.1", port=0, webui=default_webui(),
        facade=MemoryFacade(root, timezone_name="Asia/Ho_Chi_Minh"), chat=app,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _request(server, path: str, method: str = "GET", payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = Request(
        f"http://127.0.0.1:{server.server_address[1]}{path}",
        data=data, method=method, headers=headers,
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def _stop(server, thread, app: ChatApp) -> None:
    server.shutdown()
    thread.join(timeout=5)
    server.server_close()
    app.shutdown()


def test_http_get_post_persist_restart_and_isolation(tmp_path: Path) -> None:
    app = _chat_app(tmp_path)
    server, thread = _serve(tmp_path, app)
    try:
        status, body = _request(server, "/api/bots/coder/settings")
        assert status == 200
        assert body["bot_id"] == "coder"
        assert body["model"] == {"id": "default", "thinking": None}
        assert body["effective"]["model"] == "gpt-4o-mini"
        assert body["effective"]["provider"] == "default"

        status, body = _request(
            server, "/api/bots/coder/settings", "POST",
            {"model": {"id": "default", "thinking": "low"}},
        )
        assert status == 200
        assert body["model"] == {"id": "default", "thinking": "low"}
        assert body["effective"]["thinking"] == "low"

        status, body = _request(server, "/api/bots/designer/settings")
        assert status == 200 and body["model"] == {"id": "default", "thinking": None}

        status, body = _request(
            server, "/api/bots/nope/settings", "POST",
            {"model": {"id": "default"}},
        )
        assert status == 404 and body == {"error": "bot not found"}

        patch = Request(
            f"http://127.0.0.1:{server.server_address[1]}/api/bots/coder/settings",
            data=json.dumps({"model": {"id": "default"}}).encode("utf-8"),
            method="PATCH",
            headers={"Content-Type": "application/json"},
        )
        try:
            urlopen(patch, timeout=5)
            raise AssertionError("expected 501 for PATCH")
        except HTTPError as error:
            assert error.code == 501
        status, body = _request(server, "/api/bots/coder/settings", "DELETE")
        assert status == 404 and body == {"error": "bot not found"}
    finally:
        _stop(server, thread, app)
    app2 = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=_IdleLLM())
    try:
        assert app2.bot_settings("coder")["model"] == {"id": "default", "thinking": "low"}
        assert app2.bot_settings("designer")["model"] == {"id": "default", "thinking": None}
    finally:
        app2.shutdown()


def test_http_validation_errors_are_safe(tmp_path: Path) -> None:
    app = _chat_app(tmp_path)
    server, thread = _serve(tmp_path, app)
    try:
        for payload, error in (
            ({"model": {"id": "nope-model"}}, "unknown model"),
            ({"model": {"id": ""}}, "invalid model"),
            ({"model": {"id": "default", "thinking": ""}}, "invalid thinking"),
            ({"model": {"id": "default", "thinking": 3}}, "invalid thinking"),
            ({"model": {"id": "x", "bogus": 1}}, "invalid body"),
            ({"bogus": 1}, "invalid body"),
            ({"model": {"thinking": "low"}}, "invalid body"),
            ({"model": "default"}, "invalid body"),
            ([], "invalid body"),
        ):
            status, body = _request(server, "/api/bots/coder/settings", "POST", payload)
            assert status == 400, payload
            assert body == {"error": error}, (payload, body)
        status, body = _request(
            server, "/api/bots/coder/settings", "POST",
            {"model": {"id": "default", "thinking": "ultra"}},
        )
        assert status == 400 and body == {"error": "invalid thinking"}, body
        status, body = _request(
            server, "/api/bots/coder/settings", "POST",
            {"model": {"id": "m" * 201}},
        )
        assert status == 400 and body == {"error": "invalid model"}
        status, body = _request(server, "/api/bots/ghost/settings")
        assert status == 404 and body == {"error": "bot not found"}
        raw = Request(f"http://127.0.0.1:{server.server_address[1]}/api/bots/../x/settings")
        try:
            with urlopen(raw, timeout=5) as response:
                raw_status = response.status
        except HTTPError as error:
            raw_status = error.code
        assert raw_status == 404, raw_status
    finally:
        _stop(server, thread, app)


def test_http_custom_effort_set_and_corrupt_is_503(tmp_path: Path) -> None:
    cfg = replace(
        default_config(),
        providers={
            "default": ProviderEntry(baseUrl="https://global.invalid/v1", apiKey="k"),
        },
        defaultProvider="default",
        defaultModel="global-model",
        models={
            "custom-model": ModelCfg(
                provider="default", reasoningEfforts=("low", "custom")
            ),
        },
    )
    save(cfg, tmp_path / "config.json")
    app = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=_IdleLLM())
    server, thread = _serve(tmp_path, app)
    try:
        status, body = _request(
            server, "/api/bots/thyca/settings", "POST",
            {"model": {"id": "custom-model", "thinking": "custom"}},
        )
        assert status == 200, body
        assert body["effective"] == {
            "model": "custom-model",
            "provider": "default",
            "thinking": "custom",
            "limits": {
                "loopMax": 200,
                "hotTailKB": 4,
                "contextTokens": 272000,
                "softTimeoutS": 60,
            },
        }
        status, body = _request(
            server, "/api/bots/thyca/settings", "POST",
            {"model": {"id": "custom-model", "thinking": "max"}},
        )
        assert status == 400, body
        (tmp_path / "bots" / "thyca" / "settings.json").write_text("{broken", encoding="utf-8")
        status, body = _request(server, "/api/bots/thyca/settings")
        assert status == 503 and body == {"error": "bot settings unavailable"}, body
        status, body = _request(
            server, "/api/bots/thyca/settings", "POST",
            {"model": {"id": "default"}},
        )
        assert status == 503 and body == {"error": "bot settings unavailable"}, body
    finally:
        _stop(server, thread, app)


def test_http_get_creates_no_files_and_config_untouched(tmp_path: Path) -> None:
    app = _chat_app(tmp_path)
    before_cfg = (tmp_path / "config.json").read_bytes()
    server, thread = _serve(tmp_path, app)
    try:
        settings_path = tmp_path / "bots" / "coder" / "settings.json"
        settings_path.unlink()
        twin_before = (tmp_path / "bots" / "coder" / "TWIN.md").read_bytes()
        status, body = _request(server, "/api/bots/coder/settings")
        assert status == 200
        assert body["model"] == {"id": "default", "thinking": None}
        assert not settings_path.exists()
        assert (tmp_path / "bots" / "coder" / "TWIN.md").read_bytes() == twin_before
        status, body = _request(
            server, "/api/bots/coder/settings", "POST",
            {"model": {"id": "default", "thinking": "high"}},
        )
        assert status == 200
        assert (tmp_path / "config.json").read_bytes() == before_cfg
        auth_path = tmp_path / "auth.json"
        before_auth = auth_path.read_bytes() if auth_path.exists() else None
        status, body = _request(
            server, "/api/bots/designer/settings", "POST",
            {"model": {"id": "default"}},
        )
        assert status == 200
        assert (tmp_path / "config.json").read_bytes() == before_cfg
        if before_auth is None:
            assert not auth_path.exists()
        else:
            assert auth_path.read_bytes() == before_auth
    finally:
        _stop(server, thread, app)


def test_shape_bounds_reject_controls_and_padding(tmp_path: Path) -> None:

    assert validate_model_id("m1") == "m1"
    assert validate_model_id("  m1  ") == "m1"
    assert validate_thinking("low") == "low"
    assert validate_thinking(None) is None
    for bad in ("", "   ", "x" * 201, "m\n1", "m\r1", "m\t1", "\tm1\t",
                "m\x7f1", "m\x001", "m\u00851"):
        with pytest.raises(SettingsError):
            validate_model_id(bad)
    for bad in ("", "   ", "x" * 201, "lo\tw", "high\x7f", 3, ["low"]):
        with pytest.raises(SettingsError):
            validate_thinking(bad)


def test_invalid_utf8_and_directory_mark_invalid_without_raise(tmp_path: Path) -> None:
    reg = _legacy_bot(tmp_path)
    reg.create(BotCard(
        bot_id="okbot", name="okbot", role="R",
        description="Healthy.", persona="",
    ))
    settings = tmp_path / "bots" / "coder" / "settings.json"
    settings.write_bytes(b"{\xff\xfe broken")
    doc = reg.get("coder")
    assert not doc.ok and doc.card is None
    ids = [doc.card.bot_id for doc in reg.list() if doc.ok and doc.card]
    assert "okbot" in ids and "coder" not in ids
    settings.unlink()
    settings.mkdir()
    doc = reg.get("coder")
    assert not doc.ok and doc.card is None
    twin = tmp_path / "bots" / "coder" / "TWIN.md"
    twin.unlink()
    twin.symlink_to(tmp_path / "bots" / "okbot" / "TWIN.md")
    assert not reg.get("coder").ok
    assert reg.require("okbot").bot_id == "okbot"


def test_failed_strip_reports_and_preserves_then_repair_succeeds(
    tmp_path: Path, monkeypatch,
) -> None:

    reg = _legacy_bot(tmp_path)
    twin_path = tmp_path / "bots" / "coder" / "TWIN.md"
    before = twin_path.read_bytes()
    assert b"legacy-model" in before
    real_atomic = registry_mod.atomic_write_text

    def _fail_twin(target, text, *, mode=0o600):
        if target.name == "TWIN.md":
            raise OSError("disk gone")
        return real_atomic(target, text, mode=mode)

    monkeypatch.setattr(registry_mod, "atomic_write_text", _fail_twin)
    with pytest.raises(RegistryError):
        reg.update_settings("coder", BotModel(id="new-model", thinking=None))
    assert twin_path.read_bytes() == before
    payload = json.loads((tmp_path / "bots" / "coder" / "settings.json").read_text())
    assert payload == {"model": {"id": "new-model", "thinking": None}}
    assert reg.get("coder").card.model == BotModel(id="new-model", thinking=None)
    monkeypatch.setattr(registry_mod, "atomic_write_text", real_atomic)
    updated = reg.update_settings("coder", BotModel(id="new-model", thinking=None))
    assert updated.model == BotModel(id="new-model", thinking=None)
    assert "legacy-model" not in twin_path.read_text(encoding="utf-8")


def test_directory_settings_path_is_503(tmp_path: Path) -> None:
    app = _chat_app(tmp_path)
    server, thread = _serve(tmp_path, app)
    try:
        path = tmp_path / "bots" / "coder" / "settings.json"
        path.unlink(missing_ok=True)
        path.mkdir()
        status, body = _request(server, "/api/bots/coder/settings")
        assert status == 503 and body == {"error": "bot settings unavailable"}
        status, body = _request(
            server, "/api/bots/coder/settings", "POST",
            {"model": {"id": "default"}},
        )
        assert status == 503 and body == {"error": "bot settings unavailable"}
    finally:
        _stop(server, thread, app)


def test_pause_serializes_behind_held_lock(tmp_path: Path) -> None:


    reg = _registry(tmp_path)
    reg.create(BotCard(
        bot_id="coder", name="coder", role="Coder",
        description="Writes code.", persona="",
        model=BotModel(id="m1", thinking="low"),
    ))
    other = BotRegistry(tmp_path)
    lock_path = tmp_path / "bots" / "coder.lock"
    held = FileLock(str(lock_path))
    held.acquire()
    started = threading.Event()
    done = threading.Event()
    outcome: dict = {}

    def _pause() -> None:
        started.set()
        try:
            outcome["card"] = other.set_paused("coder", True)
        except Exception as exc:
            outcome["error"] = exc
        finally:
            done.set()

    thread = threading.Thread(target=_pause, daemon=True)
    try:
        thread.start()
        assert started.wait(timeout=10)
        assert not done.is_set()

        _write_settings(tmp_path, "coder", BotModel(id="m2", thinking="high"))
        assert reg.get("coder").card.model == BotModel(id="m2", thinking="high")
    finally:
        held.release()
    assert done.wait(timeout=10)
    assert "error" not in outcome, outcome.get("error")
    assert outcome["card"].paused is True
    assert outcome["card"].model == BotModel(id="m2", thinking="high")
    assert thread is not None
    thread.join(timeout=10)


def test_update_bot_settings_fails_closed_on_unreadable_config(tmp_path: Path) -> None:
    save(_runtime_config(), tmp_path / "config.json")
    app = ChatApp(tmp_path, load(tmp_path / "config.json"))
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder",
            description="Writes code.", persona="",
            model=BotModel(id="card-model", thinking=None),
        ))
        app._bots.create(BotCard(
            bot_id="designer", name="designer", role="Designer",
            description="Designs.", persona="",
        ))
        (tmp_path / "config.json").write_text("{broken", encoding="utf-8")
        with pytest.raises(SettingsError):
            app.update_bot_settings(
                "designer", {"model": {"id": "card-model", "thinking": None}})
        payload = json.loads(
            (tmp_path / "bots" / "designer" / "settings.json").read_text(encoding="utf-8"))
        assert payload == {"model": {"id": "default", "thinking": None}}
    finally:
        app.shutdown()


def test_stale_snapshot_identity_edit_retains_new_model(tmp_path: Path) -> None:
    reg = _legacy_bot(tmp_path)
    stale = reg.require("coder")
    assert stale.model == BotModel(id="legacy-model", thinking="legacy-effort")
    reg.update_settings("coder", BotModel(id="m2", thinking="high"))
    edited = apply_card_edit(
        stale, {"role": "Senior Coder", "persona": "Senior persona."}
    )
    updated = reg.update_card("coder", edited, model_changed=False)
    assert updated.role == "Senior Coder"
    assert updated.model == BotModel(id="m2", thinking="high")
    explicit = apply_card_edit(updated, {"model": "m3"})
    updated2 = reg.update_card("coder", explicit, model_changed=True)
    assert updated2.model == BotModel(id="m3", thinking="high")


def test_concurrent_delete_never_resurrects_and_lock_stable(tmp_path: Path) -> None:

    reg = _legacy_bot(tmp_path)
    reg.update_settings("coder", BotModel(id="m1", thinking=None))
    lock_path = tmp_path / "bots" / "coder.lock"
    assert lock_path.is_file()
    ino_before = lock_path.stat().st_ino
    barrier = threading.Barrier(2)
    errors: list = []

    def _delete() -> None:
        barrier.wait(timeout=10)
        try:
            BotRegistry(tmp_path).delete("coder")
        except Exception as exc:
            errors.append(exc)

    def _save() -> None:
        barrier.wait(timeout=10)
        try:
            BotRegistry(tmp_path).update_settings(
                "coder", BotModel(id="m2", thinking=None)
            )
        except (RegistryError, SettingsError):
            pass

    first, second = threading.Thread(target=_delete), threading.Thread(target=_save)
    first.start()
    second.start()
    first.join(timeout=10)
    second.join(timeout=10)
    assert not first.is_alive() and not second.is_alive()
    assert errors == []
    assert not (tmp_path / "bots" / "coder").exists()
    assert lock_path.stat().st_ino == ino_before


def test_invalid_settings_trigger_no_fallback_provider_call(
    tmp_path: Path, monkeypatch,
) -> None:

    llm = _RecordingLLM()
    captured: list = []

    def create(api, provider):
        captured.append(provider)
        return llm

    monkeypatch.setattr(ConnectFactory, "create", create)
    save(_runtime_config(), tmp_path / "config.json")
    app = ChatApp(tmp_path, load(tmp_path / "config.json"))
    try:
        app._bots.create(BotCard(
            bot_id="coder", name="coder", role="Coder",
            description="Writes code.", persona="",
            model=BotModel(id="card-model", thinking="custom"),
        ))
        group = app.create(bots=["coder"])["conversation_id"]
        (tmp_path / "bots" / "coder" / "settings.json").write_text(
            "{broken", encoding="utf-8"
        )
        with pytest.raises(RegistryError):
            asyncio.run(app._flush_bot_memory("coder", [], app._current_cfg()))
        assert captured == []
        result = app.compact_conversation(group)
        assert result["compaction"]["per_bot"]["coder"] == {
            "compacted": False,
            "skipped": "bot_unavailable",
        }
        assert captured == []
    finally:
        app.shutdown()


def test_bot_limits_persist_validate_reset_and_override_runtime(
    tmp_path: Path, monkeypatch,
) -> None:
    cfg = replace(
        _runtime_config(),
        models={
            "global-model": ModelCfg(contextTokens=200_000, hotTailKB=6, loopMax=90),
            "card-model": ModelCfg(
                provider="card-provider",
                contextTokens=180_000,
                hotTailKB=5,
                loopMax=80,
                reasoningEfforts=("low", "custom"),
            ),
        },
    )
    save(cfg, tmp_path / "config.json")
    llm = _RecordingLLM()
    monkeypatch.setattr(ConnectFactory, "create", lambda api, provider: llm)
    captured_builds: list[dict] = []
    original_build = __import__(
        "thyca.app.toolchain", fromlist=["build_agent_loop"]
    ).build_agent_loop

    def spy_build(**kwargs):
        captured_builds.append({
            "context_tokens": kwargs["context_tokens"],
            "loop_max": kwargs["loop_max"],
            "hot_tail_kb": kwargs["conversations"].limits.hotTailKB,
        })
        return original_build(**kwargs)

    monkeypatch.setattr("thyca.app.toolchain.build_agent_loop", spy_build)
    app = ChatApp(tmp_path, load(tmp_path / "config.json"))
    app._bots.create(BotCard(
        bot_id="coder", name="coder", role="Coder",
        description="Writes code.", persona="",
        model=BotModel(id="card-model", thinking="low"),
    ))
    app._bots.create(BotCard(
        bot_id="designer", name="designer", role="Designer",
        description="Designs.", persona="",
    ))
    server, thread = _serve(tmp_path, app)
    try:
        status, body = _request(server, "/api/bots/coder/settings")
        assert status == 200
        assert body["limits"] == {
            "loopMax": None,
            "hotTailKB": None,
            "contextTokens": None,
            "softTimeoutS": None,
        }
        assert body["effective"]["limits"] == {
            "loopMax": 80,
            "hotTailKB": 5,
            "contextTokens": 180_000,
            "softTimeoutS": 60,
        }

        for bad_limits in (
            {"contextTokens": 31_999},
            {"contextTokens": 1_000_001},
            {"loopMax": 0},
            {"loopMax": 201},
            {"hotTailKB": 65},
            {"softTimeoutS": 301},
            {"contextTokens": True},
            {"contextTokens": 64000.5},
            {"unknown": 1},
            "bad",
        ):
            status, body = _request(
                server,
                "/api/bots/coder/settings",
                "POST",
                {"model": {"id": "card-model", "thinking": "low"}, "limits": bad_limits},
            )
            assert status == 400 and body == {"error": "invalid limits"}, (bad_limits, body)

        status, body = _request(
            server,
            "/api/bots/coder/settings",
            "POST",
            {
                "model": {"id": "card-model", "thinking": "low"},
                "limits": {
                    "loopMax": 45,
                    "hotTailKB": 12,
                    "contextTokens": 128_000,
                    "softTimeoutS": 30,
                },
            },
        )
        assert status == 200, body
        assert body["limits"] == {
            "loopMax": 45,
            "hotTailKB": 12,
            "contextTokens": 128_000,
            "softTimeoutS": 30,
        }
        assert body["effective"]["limits"] == {
            "loopMax": 45,
            "hotTailKB": 12,
            "contextTokens": 128_000,
            "softTimeoutS": 30,
        }

        stored = json.loads((tmp_path / "bots" / "coder" / "settings.json").read_text())
        assert stored["limits"] == {
            "loopMax": 45,
            "hotTailKB": 12,
            "contextTokens": 128_000,
            "softTimeoutS": 30,
        }

        edited = apply_card_edit(app._bots.require("coder"), {"role": "Principal Coder"})
        app._bots.update_card("coder", edited)
        assert app._bots.require("coder").limits == BotLimits(
            loopMax=45, hotTailKB=12, contextTokens=128_000, softTimeoutS=30
        )

        status, body = _request(
            server,
            "/api/bots/coder/settings",
            "POST",
            {"model": {"id": "card-model", "thinking": "custom"}},
        )
        assert status == 200
        assert body["limits"] == {
            "loopMax": 45,
            "hotTailKB": 12,
            "contextTokens": 128_000,
            "softTimeoutS": 30,
        }

        app.turn(app.bot_dm("coder")["conversation_id"], "use my bot limits")
        assert captured_builds[-1] == {
            "context_tokens": 128_000,
            "loop_max": 45,
            "hot_tail_kb": 12,
        }
        assert app._memory.tail_kb == 12
        assert app._gateway._soft_timeout_s == 30

        app.turn(app.bot_dm("designer")["conversation_id"], "use default limits")
        assert captured_builds[-1] == {
            "context_tokens": 200_000,
            "loop_max": 90,
            "hot_tail_kb": 6,
        }

        status, body = _request(
            server,
            "/api/bots/coder/settings",
            "POST",
            {"model": {"id": "card-model", "thinking": "custom"}, "limits": None},
        )
        assert status == 200
        assert body["limits"] == {
            "loopMax": None,
            "hotTailKB": None,
            "contextTokens": None,
            "softTimeoutS": None,
        }
        assert body["effective"]["limits"] == {
            "loopMax": 80,
            "hotTailKB": 5,
            "contextTokens": 180_000,
            "softTimeoutS": 60,
        }
        stored_after_reset = json.loads(
            (tmp_path / "bots" / "coder" / "settings.json").read_text()
        )
        assert "limits" not in stored_after_reset
    finally:
        _stop(server, thread, app)

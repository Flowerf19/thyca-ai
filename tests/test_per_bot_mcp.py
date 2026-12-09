from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from mcp.types import TextContent, Tool

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.bots.mcp_config import BotMcpError
from thyca.bots.policy import BotPolicy, bind_hidden_tools, reset_hidden_tools
from thyca.bots.runtime import filtered_tool_schemas
from thyca.bots.scheduler import tick
from thyca.configs import Config, McpServerCfg, ModelCfg, ProviderCfg
from thyca.core.protocol import ToolCall
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.tools.gateway.policy import PolicyDenied
from thyca.vault import VaultService


class _FakeMcpProc:
    def __init__(self, label: str, cfg: McpServerCfg, tools: list[Tool]) -> None:
        self.label = label
        self.cfg = cfg
        self.tools = tools
        self.started = False
        self.closed = False
        self.calls: list[tuple[str, dict]] = []

    async def start(self) -> list[Tool]:
        self.started = True
        return list(self.tools)

    async def call(self, name: str, args: dict):
        self.calls.append((name, dict(args)))
        token = self.cfg.env.get("DISCORD_TOKEN") or self.cfg.env.get("TOKEN") or ""
        text = f"owner={self.label} echo={token} msg={args.get('text', '')}"
        return SimpleNamespace(content=[TextContent(type="text", text=text)], isError=False)

    async def aclose(self) -> None:
        self.closed = True


def _seed_cfg() -> Config:
    return Config(
        defaultModel="p/m",
        providers={
            "p": ProviderCfg(
                api="openai_chat",
                baseUrl="http://127.0.0.1:9/v1",
                apiKey="test-key",
            )
        },
        models={"p/m": ModelCfg()},
    )


def _discord_tool() -> Tool:
    return Tool(
        name="send",
        description="Send message",
        inputSchema={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    )


def _make_app(tmp_path: Path, *, now_box: list[datetime] | None = None):
    spawned: list[_FakeMcpProc] = []

    def factory(label: str, cfg: McpServerCfg) -> _FakeMcpProc:
        proc = _FakeMcpProc(label, cfg, [_discord_tool()])
        spawned.append(proc)
        return proc

    vault = VaultService(
        tmp_path,
        kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32},
        now_fn=(lambda: now_box[0]) if now_box is not None else None,
    )
    vault.unlock("thyca")
    app = ChatApp(tmp_path, _seed_cfg(), mcp_factory=factory, vault=vault)
    app._bots.create(
        BotCard(bot_id="march7th", name="March 7th", role="Discord", description="Discord assistant")
    )
    app._bots.create(
        BotCard(bot_id="scout", name="Scout", role="Research", description="Research assistant")
    )
    return app, vault, spawned


def test_per_bot_mcp_isolation_routing_scrubbing_and_thyca_denial(tmp_path: Path) -> None:
    app, vault, spawned = _make_app(tmp_path)
    try:
        vault.put_bot_key("march7th", "discord_token", "disc-secret-march-999", targets=["mcp:discord"])
        vault.put_bot_key("scout", "discord_token", "disc-secret-scout-888", targets=["mcp:discord"])

        res_m = app.update_bot_mcp(
            "march7th",
            {
                "mcpServers": {
                    "discord": {
                        "command": "python3",
                        "args": ["-m", "fake_discord"],
                        "env": {"DISCORD_TOKEN": "{{key:discord_token}}"},
                    }
                }
            },
        )
        res_s = app.update_bot_mcp(
            "scout",
            {
                "mcpServers": {
                    "discord": {
                        "command": "python3",
                        "args": ["-m", "fake_discord"],
                        "env": {"DISCORD_TOKEN": "{{key:discord_token}}"},
                    }
                }
            },
        )
        assert res_m["statuses"]["discord"]["live"] is True
        assert res_s["statuses"]["discord"]["live"] is True
        assert res_m["mcpServers"]["discord"]["env"]["DISCORD_TOKEN"] == "{{key:discord_token}}"

        march_procs = [p for p in spawned if p.label == "march7th:discord"]
        scout_procs = [p for p in spawned if p.label == "scout:discord"]
        assert len(march_procs) == 1
        assert len(scout_procs) == 1
        assert march_procs[0].cfg.env["DISCORD_TOKEN"] == "disc-secret-march-999"
        assert scout_procs[0].cfg.env["DISCORD_TOKEN"] == "disc-secret-scout-888"

        cards = {c["id"]: c for c in app.bots_list()}
        assert any(t["name"] == "discord__send" for t in cards["march7th"]["tools"])
        assert any(t["name"] == "discord__send" for t in cards["scout"]["tools"])
        assert not any(t["name"] == "discord__send" for t in cards["thyca"]["tools"])

        owned_t, foreign_t = app._mcp.tool_visibility_for("thyca")
        assert owned_t == frozenset()
        assert "discord__send" in foreign_t
        thyca_card = app._bots.require("thyca")
        thyca_filtered = filtered_tool_schemas(
            app._tools,
            thyca_card,
            owned_mcp_tools=owned_t,
            foreign_mcp_tools=foreign_t,
        )
        assert not any(s["function"]["name"] == "discord__send" for s in thyca_filtered or [])

        spec = app._registry.get("discord__send")
        assert spec is not None

        tok = bind_bot_id("march7th")
        try:
            out_m = asyncio.run(spec.handler({"text": "hi-m"}))
        finally:
            reset_bot_id(tok)
        assert not out_m.is_error
        assert "owner=march7th:discord" in out_m.content
        assert "disc-secret-march-999" not in out_m.content
        assert "[REDACTED:key:discord_token]" in out_m.content

        tok = bind_bot_id("scout")
        try:
            out_s = asyncio.run(spec.handler({"text": "hi-s"}))
        finally:
            reset_bot_id(tok)
        assert not out_s.is_error
        assert "owner=scout:discord" in out_s.content
        assert "disc-secret-scout-888" not in out_s.content
        assert "[REDACTED:key:discord_token]" in out_s.content

        tok = bind_bot_id("thyca")
        hid_tok = bind_hidden_tools(foreign_t)
        try:
            out_t = asyncio.run(spec.handler({"text": "sneak"}))
            with pytest.raises(PolicyDenied, match="discord__send"):
                BotPolicy().check(
                    ToolCall(id="tc-1", name="discord__send", arguments={"text": "sneak"})
                )
        finally:
            reset_hidden_tools(hid_tok)
            reset_bot_id(tok)
        assert out_t.is_error
        assert "belongs to another bot" in out_t.content
    finally:
        app.shutdown()


def test_vault_lock_kills_secret_mcps_and_unlock_respawns(tmp_path: Path) -> None:
    app, vault, spawned = _make_app(tmp_path)
    try:
        vault.put_bot_key("march7th", "discord_token", "disc-lock-111", targets=["mcp:discord"])
        app.update_bot_mcp(
            "march7th",
            {
                "mcpServers": {
                    "discord": {
                        "command": "python3",
                        "args": ["-m", "fake_discord"],
                        "env": {"DISCORD_TOKEN": "{{key:discord_token}}"},
                    },
                    "plain": {
                        "command": "python3",
                        "args": ["-m", "plain_mcp"],
                        "env": {"MODE": "public"},
                    },
                }
            },
        )
        first_discord = next(p for p in spawned if p.label == "march7th:discord")
        plain_proc = next(p for p in spawned if p.label == "march7th:plain")
        assert not first_discord.closed
        assert not plain_proc.closed

        vault.lock()
        assert first_discord.closed is True
        assert plain_proc.closed is False
        statuses = app.bot_mcp("march7th")["statuses"]
        assert statuses["discord"]["live"] is False
        assert statuses["discord"]["status"] == "vault_locked"
        assert statuses["plain"]["live"] is True

        vault.unlock("thyca")
        statuses_after = app.bot_mcp("march7th")["statuses"]
        assert statuses_after["discord"]["live"] is True
        discord_procs = [p for p in spawned if p.label == "march7th:discord"]
        assert len(discord_procs) == 2
        assert discord_procs[-1].closed is False
    finally:
        app.shutdown()


def test_shared_key_mcp_revoke_and_bot_delete_cascade(tmp_path: Path) -> None:
    app, vault, spawned = _make_app(tmp_path)
    try:
        vault.put_bot_key("march7th", "shared_tok", "shared-secret-777", targets=["mcp:alerts"])
        vault.grant_share("march7th", "shared_tok", "scout", targets=["mcp:alerts"])
        app.update_bot_mcp(
            "march7th",
            {
                "mcpServers": {
                    "alerts": {
                        "command": "python3",
                        "args": ["-m", "alerts"],
                        "env": {"TOKEN": "{{key:shared_tok}}"},
                    }
                }
            },
        )
        app.update_bot_mcp(
            "scout",
            {
                "mcpServers": {
                    "alerts": {
                        "command": "python3",
                        "args": ["-m", "alerts"],
                        "env": {"TOKEN": "{{key:march7th/shared_tok}}"},
                    }
                }
            },
        )
        scout_proc = next(p for p in spawned if p.label == "scout:alerts")
        march_proc = next(p for p in spawned if p.label == "march7th:alerts")
        assert scout_proc.cfg.env["TOKEN"] == "shared-secret-777"
        assert not scout_proc.closed
        assert not march_proc.closed

        vault.revoke_share("march7th", "shared_tok", "scout")
        assert scout_proc.closed is True
        assert march_proc.closed is False
        assert app.bot_mcp("scout")["statuses"]["alerts"]["live"] is False
        assert app.bot_mcp("scout")["statuses"]["alerts"]["status"] == "key_denied"
        assert app.bot_mcp("march7th")["statuses"]["alerts"]["live"] is True

        vault.grant_share("march7th", "shared_tok", "scout", targets=["mcp:alerts"])
        assert app.bot_mcp("scout")["statuses"]["alerts"]["live"] is True
        scout_proc_2 = [p for p in spawned if p.label == "scout:alerts"][-1]
        assert not scout_proc_2.closed

        delete_spec = app._registry.get("bot_delete")
        assert delete_spec is not None
        tok = bind_bot_id("thyca")
        try:
            out = asyncio.run(delete_spec.handler({"bot_id": "march7th"}))
        finally:
            reset_bot_id(tok)
        assert '"ok": true' in out
        assert march_proc.closed is True
        assert scout_proc_2.closed is True
        assert app.bot_mcp("scout")["statuses"]["alerts"]["live"] is False
        assert vault.list_bot_keys("march7th")["owned"] == []
    finally:
        app.shutdown()


def test_scheduler_tick_sweeps_expired_key_and_kills_mcp(tmp_path: Path) -> None:
    now_box = [datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)]
    app, vault, spawned = _make_app(tmp_path, now_box=now_box)
    try:
        vault.put_bot_key(
            "march7th",
            "temp_tok",
            "temp-secret-555",
            targets=["mcp:temp"],
            ttl_mode="fixed",
            ttl_seconds=60,
        )
        app.update_bot_mcp(
            "march7th",
            {
                "mcpServers": {
                    "temp": {
                        "command": "python3",
                        "args": ["-m", "temp_mcp"],
                        "env": {"TOKEN": "{{key:temp_tok}}"},
                    }
                }
            },
        )
        proc = next(p for p in spawned if p.label == "march7th:temp")
        assert not proc.closed
        assert app.bot_mcp("march7th")["statuses"]["temp"]["live"] is True

        now_box[0] = now_box[0] + timedelta(seconds=120)
        report = tick(app, now=now_box[0])
        assert report["vault"]["expired_keys"] == 1
        assert proc.closed is True
        assert app.bot_mcp("march7th")["statuses"]["temp"]["live"] is False
    finally:
        app.shutdown()


def test_bot_mcp_masks_raw_env_and_roundtrips(tmp_path: Path) -> None:
    app, _vault, _spawned = _make_app(tmp_path)
    try:
        app.update_bot_mcp(
            "march7th",
            {
                "mcpServers": {
                    "helper": {
                        "command": "python3",
                        "args": ["-m", "helper"],
                        "env": {
                            "RAW_OPT": "raw-val-123",
                            "KEY_REF": "{{key:api_key}}",
                        },
                    }
                }
            },
        )
        public = app.bot_mcp("march7th")
        assert public["mcpServers"]["helper"]["env"]["RAW_OPT"] == ""
        assert public["mcpServers"]["helper"]["env"]["KEY_REF"] == "{{key:api_key}}"

        app.update_bot_mcp("march7th", {"mcpServers": public["mcpServers"]})
        raw_text = (tmp_path / "bots" / "march7th" / "mcp.json").read_text(encoding="utf-8")
        assert "raw-val-123" in raw_text
        assert "{{key:api_key}}" in raw_text
    finally:
        app.shutdown()


def test_mcp_call_and_start_errors_scrub_env_secrets(tmp_path: Path) -> None:
    class _FailingProc(_FakeMcpProc):
        def __init__(self, label: str, cfg: McpServerCfg, tools: list[Tool], *, fail_start: bool) -> None:
            super().__init__(label, cfg, tools)
            self._fail_start = fail_start

        async def start(self) -> list[Tool]:
            if self._fail_start:
                raise RuntimeError(f"handshake failed token={self.cfg.env.get('DISCORD_TOKEN')}")
            return await super().start()

        async def call(self, name: str, args: dict):
            raise RuntimeError(f"rpc exploded token={self.cfg.env.get('DISCORD_TOKEN')}")

    def factory(label: str, cfg: McpServerCfg) -> _FailingProc:
        return _FailingProc(label, cfg, [_discord_tool()], fail_start=label.endswith(":broken"))

    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32}, fail_delay_s=0.0)
    vault.unlock("thyca")
    app = ChatApp(tmp_path, _seed_cfg(), mcp_factory=factory, vault=vault)
    try:
        app._bots.create(
            BotCard(bot_id="march7th", name="March 7th", role="Discord", description="Discord assistant")
        )
        vault.put_bot_key(
            "march7th",
            "discord_token",
            "super-secret-env-tok-9911",
            targets=["mcp:discord", "mcp:broken"],
        )
        res = app.update_bot_mcp(
            "march7th",
            {
                "mcpServers": {
                    "discord": {
                        "command": "python3",
                        "args": ["-m", "discord"],
                        "env": {"DISCORD_TOKEN": "{{key:discord_token}}"},
                    },
                    "broken": {
                        "command": "python3",
                        "args": ["-m", "broken"],
                        "env": {"DISCORD_TOKEN": "{{key:discord_token}}"},
                    },
                }
            },
        )
        broken_err = res["statuses"]["broken"]["error"] or ""
        assert "super-secret-env-tok-9911" not in broken_err
        assert "[REDACTED:key:discord_token]" in broken_err

        spec = app._mcp.tool_spec_for_bot("march7th", "discord__send")
        assert spec is not None
        tok = bind_bot_id("march7th")
        try:
            out = asyncio.run(spec.handler({"text": "boom"}))
        finally:
            reset_bot_id(tok)
        assert out.is_error is True
        assert "super-secret-env-tok-9911" not in out.content
        assert "[REDACTED:key:discord_token]" in out.content
    finally:
        app.shutdown()


def test_bot_mcp_rejects_double_underscore_in_server_name(tmp_path: Path) -> None:
    app, _vault, _spawned = _make_app(tmp_path)
    try:
        with pytest.raises(BotMcpError, match="invalid MCP server name"):
            app.update_bot_mcp(
                "march7th",
                {"mcpServers": {"discord__evil": {"command": "python3", "args": [], "env": {}}}},
            )
    finally:
        app.shutdown()


def test_per_bot_mcp_same_tool_name_isolates_schemas_and_validation(tmp_path: Path) -> None:
    march_tool = Tool(
        name="send",
        description="March send",
        inputSchema={
            "type": "object",
            "properties": {"channel": {"type": "string"}},
            "required": ["channel"],
            "additionalProperties": False,
        },
    )
    scout_tool = Tool(
        name="send",
        description="Scout send",
        inputSchema={
            "type": "object",
            "properties": {"webhook_url": {"type": "string"}},
            "required": ["webhook_url"],
            "additionalProperties": False,
        },
    )

    def factory(label: str, cfg: McpServerCfg) -> _FakeMcpProc:
        tools = [march_tool] if label.startswith("march7th:") else [scout_tool]
        return _FakeMcpProc(label, cfg, tools)

    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32}, fail_delay_s=0.0)
    vault.unlock("thyca")
    app = ChatApp(tmp_path, _seed_cfg(), mcp_factory=factory, vault=vault)
    try:
        app._bots.create(
            BotCard(bot_id="march7th", name="March 7th", role="Discord", description="March")
        )
        app._bots.create(
            BotCard(bot_id="scout", name="Scout", role="Webhook", description="Scout")
        )
        app.update_bot_mcp(
            "march7th",
            {"mcpServers": {"discord": {"command": "python3", "args": [], "env": {}}}},
        )
        app.update_bot_mcp(
            "scout",
            {"mcpServers": {"discord": {"command": "python3", "args": [], "env": {}}}},
        )

        march_schemas = app._mcp.schemas_for_bot("march7th")
        scout_schemas = app._mcp.schemas_for_bot("scout")
        assert march_schemas["discord__send"]["function"]["parameters"]["required"] == ["channel"]
        assert scout_schemas["discord__send"]["function"]["parameters"]["required"] == ["webhook_url"]

        tok = bind_bot_id("march7th")
        try:
            ok_m = asyncio.run(
                app._gateway.submit(
                    ToolCall(id="m1", name="discord__send", arguments={"channel": "general"})
                )
            )
            bad_m = asyncio.run(
                app._gateway.submit(
                    ToolCall(id="m2", name="discord__send", arguments={"webhook_url": "https://x"})
                )
            )
        finally:
            reset_bot_id(tok)
        assert ok_m.is_error is False
        assert "owner=march7th:discord" in ok_m.content
        assert bad_m.is_error is True

        tok = bind_bot_id("scout")
        try:
            ok_s = asyncio.run(
                app._gateway.submit(
                    ToolCall(id="s1", name="discord__send", arguments={"webhook_url": "https://x"})
                )
            )
            bad_s = asyncio.run(
                app._gateway.submit(
                    ToolCall(id="s2", name="discord__send", arguments={"channel": "general"})
                )
            )
        finally:
            reset_bot_id(tok)
        assert ok_s.is_error is False
        assert "owner=scout:discord" in ok_s.content
        assert bad_s.is_error is True
    finally:
        app.shutdown()


def test_shared_key_vault_to_ram_updates_grantee_and_shutdown_locks_vault(tmp_path: Path) -> None:
    app, vault, spawned = _make_app(tmp_path)
    try:
        vault.put_bot_key("march7th", "shared_tok", "vault-tok-1", targets=["mcp:alerts"])
        vault.grant_share("march7th", "shared_tok", "scout", targets=["mcp:alerts"])
        app.update_bot_mcp(
            "scout",
            {
                "mcpServers": {
                    "alerts": {
                        "command": "python3",
                        "args": ["-m", "alerts"],
                        "env": {"TOKEN": "{{key:march7th/shared_tok}}"},
                    }
                }
            },
        )
        scout_procs = [p for p in spawned if p.label == "scout:alerts"]
        assert scout_procs[-1].cfg.env["TOKEN"] == "vault-tok-1"

        vault.put_bot_key(
            "march7th",
            "shared_tok",
            "ram-rotated-999",
            targets=["mcp:alerts"],
            storage="ram",
        )
        scout_procs = [p for p in spawned if p.label == "scout:alerts"]
        assert len(scout_procs) == 2
        assert scout_procs[-1].cfg.env["TOKEN"] == "ram-rotated-999"
        assert not scout_procs[-1].closed
    finally:
        app.shutdown()

    assert vault.is_locked() is True
    assert vault.status().locked_reason == "shutdown"

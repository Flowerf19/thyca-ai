from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, replace
from pathlib import Path

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.bots.context import BotTurnContext, bind_bot_turn_context, reset_bot_turn_context
from thyca.bots.key_tools import GROUP_KEY_WAIT_STATUS, GROUP_SHARE_WAIT_STATUS
from thyca.configs import ProviderEntry, default_config, save
from thyca.core.protocol import ToolCall
from thyca.llms.llm_base import ChatReply
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.vault import DEFAULT_PASSPHRASE, VaultService

_FAST_KDF = {"n": 1024, "r": 8, "p": 1, "dklen": 32}


@dataclass
class _IdleLLM:
    async def chat(self, messages, tools=None):
        return ChatReply(content="ok")


def _seeded_cfg():
    return replace(
        default_config(),
        providers={"default": ProviderEntry(baseUrl="https://a.invalid/v1", apiKey="sk-test")},
        defaultProvider="default",
        defaultModel="test-model",
    )


def test_request_key_list_keys_and_share_key_cards_and_isolation(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    cfg = _seeded_cfg()
    save(cfg, tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, cfg, connect=_IdleLLM(), vault=vault)
    try:
        app._bots.create(
            BotCard(
                bot_id="march7th",
                name="March 7th",
                role="Assistant",
                description="Discord helper",
                persona="Helpful.",
            )
        )
        march_dm = app.bot_dm("march7th")["conversation_id"]
        group = app.create(bots=["thyca", "march7th"])["conversation_id"]

        bt = bind_bot_id("march7th")
        ct = bind_bot_turn_context(
            BotTurnContext(sender_id="march7th", room_id=group, thyca_dir=tmp_path)
        )
        try:
            req_res = asyncio.run(
                app._gateway.submit(
                    ToolCall(
                        id="k1",
                        name="request_key",
                        arguments={
                            "key_id": "discord_token",
                            "label": "Discord Bot Token",
                            "reason": "Connect to Discord",
                            "targets": ["mcp:discord"],
                        },
                    )
                )
            )
            assert req_res.is_error is False
            req_data = json.loads(req_res.content)
            assert req_data["ok"] is True
            assert req_data["waiting_for_user"] is True
            assert req_data["handle"] == "{{key:discord_token}}"

            dm_msgs = app._conversations.store.load(march_dm).messages
            assert any(
                (m.meta or {}).get("kind") == "card"
                and ((m.meta or {}).get("card") or {}).get("type") == "key_box"
                and ((m.meta or {}).get("card") or {}).get("request_id") == req_data["request_id"]
                for m in dm_msgs
            )
            group_msgs = app._conversations.store.load(group).messages
            assert any(m.content == GROUP_KEY_WAIT_STATUS for m in group_msgs)

            vault.fulfill_key_request(
                bot_id="march7th",
                request_id=req_data["request_id"],
                value="secret-disc-value-xyz",
            )
            conv_db_bytes = (tmp_path / "conversations.db").read_bytes()
            assert b"secret-disc-value-xyz" not in conv_db_bytes

            listed = json.loads(
                asyncio.run(
                    app._gateway.submit(ToolCall(id="k2", name="list_keys", arguments={}))
                ).content
            )
            assert len(listed["owned"]) == 1
            assert listed["owned"][0]["handle"] == "{{key:discord_token}}"
            assert "secret-disc-value-xyz" not in json.dumps(listed)

            share_res = asyncio.run(
                app._gateway.submit(
                    ToolCall(
                        id="k3",
                        name="share_key",
                        arguments={
                            "key_id": "discord_token",
                            "grantee_bot_id": "thyca",
                            "targets": ["tool:discord__guild_info"],
                            "reason": "Let Thyca inspect guild info",
                        },
                    )
                )
            )
            share_data = json.loads(share_res.content)
            assert share_data["ok"] is True
            assert share_data["shared_handle"] == "{{key:march7th/discord_token}}"
            dm_msgs2 = app._conversations.store.load(march_dm).messages
            assert any(
                ((m.meta or {}).get("card") or {}).get("type") == "key_share_approval"
                and ((m.meta or {}).get("card") or {}).get("request_id") == share_data["request_id"]
                for m in dm_msgs2
            )
            group_msgs2 = app._conversations.store.load(group).messages
            assert any(m.content == GROUP_SHARE_WAIT_STATUS for m in group_msgs2)
        finally:
            reset_bot_turn_context(ct)
            reset_bot_id(bt)

        vault.approve_share_request(
            owner_bot_id="march7th",
            request_id=share_data["request_id"],
        )

        bt2 = bind_bot_id("thyca")
        ct2 = bind_bot_turn_context(
            BotTurnContext(sender_id="thyca", room_id=group, thyca_dir=tmp_path)
        )
        try:
            thyca_listed = json.loads(
                asyncio.run(
                    app._gateway.submit(ToolCall(id="k4", name="list_keys", arguments={}))
                ).content
            )
            assert thyca_listed["owned"] == []
            assert len(thyca_listed["shared"]) == 1
            assert thyca_listed["shared"][0]["handle"] == "{{key:march7th/discord_token}}"

            reshare = asyncio.run(
                app._gateway.submit(
                    ToolCall(
                        id="k5",
                        name="share_key",
                        arguments={
                            "key_id": "discord_token",
                            "grantee_bot_id": "march7th",
                            "targets": ["tool:discord__guild_info"],
                            "reason": "illegal re-share",
                        },
                    )
                )
            )
            assert "share_key failed" in reshare.content
        finally:
            reset_bot_turn_context(ct2)
            reset_bot_id(bt2)
    finally:
        app.shutdown()


def test_request_key_cli_prompt_fulfills_inline(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    cfg = _seeded_cfg()
    save(cfg, tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, cfg, connect=_IdleLLM(), vault=vault)
    try:
        app._admin_deps.cli_key_prompt = lambda **kwargs: {
            "value": "cli-secret-val-123",
            "storage": "ram",
            "ttl_mode": "fixed",
            "ttl_seconds": 300,
        }
        bt = bind_bot_id("thyca")
        ct = bind_bot_turn_context(
            BotTurnContext(sender_id="thyca", room_id=app.bot_dm("thyca")["conversation_id"], thyca_dir=tmp_path)
        )
        try:
            res = asyncio.run(
                app._gateway.submit(
                    ToolCall(
                        id="cli1",
                        name="request_key",
                        arguments={
                            "key_id": "gh_pat",
                            "reason": "Query PRs",
                            "targets": ["mcp:github"],
                        },
                    )
                )
            )
            data = json.loads(res.content)
            assert data["ok"] is True
            assert data["status"] == "fulfilled"
            assert data["storage"] == "ram"
            assert data["handle"] == "{{key:gh_pat}}"
            assert vault.resolve_bot_key("thyca", owner_bot_id=None, key_id="gh_pat", target="mcp:github") == "cli-secret-val-123"
        finally:
            reset_bot_turn_context(ct)
            reset_bot_id(bt)
    finally:
        app.shutdown()


def test_key_and_share_requests_cancelled_on_card_delivery_failure_and_bad_ttl_rejected(
    tmp_path: Path,
) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF, fail_delay_s=0.0)
    vault.unlock(DEFAULT_PASSPHRASE)
    cfg = _seeded_cfg()
    save(cfg, tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, cfg, connect=_IdleLLM(), vault=vault)
    try:
        app._bots.create(
            BotCard(
                bot_id="march7th",
                name="March 7th",
                role="Assistant",
                description="Helper",
                persona="Helpful.",
            )
        )
        dm = app.bot_dm("march7th")["conversation_id"]
        app._admin_deps.dm_card_post = lambda _bot, _card: {"ok": False, "error": "dm_closed"}
        bt = bind_bot_id("march7th")
        ct = bind_bot_turn_context(BotTurnContext(sender_id="march7th", room_id=dm, thyca_dir=tmp_path))
        try:
            req_res = asyncio.run(
                app._gateway.submit(
                    ToolCall(
                        id="f1",
                        name="request_key",
                        arguments={
                            "key_id": "broken_key",
                            "reason": "Need token",
                            "targets": ["mcp:discord"],
                        },
                    )
                )
            )
            assert "card delivery refused" in req_res.content
            assert vault.list_bot_keys("march7th")["pending_requests"] == []

            vault.put_bot_key("march7th", "owned_k", "val-123", targets=["mcp:discord"])

            def _boom(_bot, _card):
                raise RuntimeError("card write failed")

            app._admin_deps.dm_card_post = _boom
            share_res = asyncio.run(
                app._gateway.submit(
                    ToolCall(
                        id="f2",
                        name="share_key",
                        arguments={
                            "key_id": "owned_k",
                            "grantee_bot_id": "thyca",
                            "targets": ["mcp:discord"],
                            "reason": "Share test",
                        },
                    )
                )
            )
            assert "card delivery error" in share_res.content
            assert vault.list_bot_keys("march7th")["pending_share_requests"] == []

            share_spec = app._registry.get("share_key")
            assert share_spec is not None
            bad_ttl = asyncio.run(
                share_spec.handler(
                    {
                        "key_id": "owned_k",
                        "grantee_bot_id": "thyca",
                        "targets": ["mcp:discord"],
                        "reason": "Bad ttl type",
                        "ttl_seconds": "3600",
                    }
                )
            )
            assert "share_key failed" in bad_ttl
            assert vault.list_bot_keys("march7th")["pending_share_requests"] == []
        finally:
            reset_bot_turn_context(ct)
            reset_bot_id(bt)
    finally:
        app.shutdown()

from __future__ import annotations

import asyncio
from pathlib import Path

from thyca.core.protocol import ToolCall
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.tools.gateway import ToolGateway
from thyca.tools.registry import ToolRegistry, ToolSpec
from thyca.tools.task_store import TaskStore
from thyca.vault import DEFAULT_PASSPHRASE, VaultService

_FAST_KDF = {"n": 1024, "r": 8, "p": 1, "dklen": 32}


def _make_gateway(tmp_path: Path) -> tuple[ToolGateway, VaultService, list[dict]]:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    seen: list[dict] = []
    registry = ToolRegistry()

    async def echo_handler(args: dict) -> str:
        seen.append(dict(args))
        return f"called with token={args.get('token')}"

    async def fail_handler(args: dict) -> str:
        raise RuntimeError(f"upstream failed auth={args.get('token')}")

    async def bash_handler(args: dict) -> str:
        seen.append(dict(args))
        return f"ran {args.get('command')}"

    for name, fn in (
        ("discord__guild_info", echo_handler),
        ("discord__send_message", echo_handler),
        ("discord__boom", fail_handler),
        ("bash", bash_handler),
    ):
        registry.register(
            ToolSpec(
                name=name,
                description=name,
                parameters={"type": "object", "properties": {}, "additionalProperties": True},
                handler=fn,
            )
        )
    gateway = ToolGateway(registry, TaskStore(), vault=vault)
    return gateway, vault, seen


def test_gateway_resolves_for_owner_preserves_call_and_scrubs_output(tmp_path: Path) -> None:
    gateway, vault, seen = _make_gateway(tmp_path)
    vault.put_bot_key(
        "march7th",
        "discord_token",
        "disc-live-secret-999",
        targets=["mcp:discord"],
    )
    call = ToolCall(
        id="c1",
        name="discord__guild_info",
        arguments={"token": "{{key:discord_token}}"},
    )
    tok = bind_bot_id("march7th")
    try:
        res = asyncio.run(gateway.submit(call))
        assert res.is_error is False
        assert seen == [{"token": "disc-live-secret-999"}]
        assert call.arguments == {"token": "{{key:discord_token}}"}
        assert "disc-live-secret-999" not in res.content
        assert "[REDACTED:key:discord_token]" in res.content

        err_res = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="c2",
                    name="discord__boom",
                    arguments={"token": "{{key:discord_token}}"},
                )
            )
        )
        assert err_res.is_error is True
        assert "disc-live-secret-999" not in err_res.content
        assert "[REDACTED:key:discord_token]" in err_res.content
    finally:
        reset_bot_id(tok)


def test_gateway_enforces_owner_share_narrowing_bash_guard_and_vault_lock(tmp_path: Path) -> None:
    gateway, vault, seen = _make_gateway(tmp_path)
    vault.put_bot_key(
        "march7th",
        "discord_token",
        "disc-live-secret-888",
        targets=["mcp:discord"],
    )
    vault.put_bot_key(
        "march7th",
        "wild_key",
        "wild-secret-777",
        targets=["*"],
    )

    tok_m = bind_bot_id("march7th")
    try:
        bash_res = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="c-bash",
                    name="bash",
                    arguments={"command": "echo {{key:wild_key}}"},
                )
            )
        )
        assert bash_res.is_error is True
        assert bash_res.content.startswith("key_target_denied:")
        assert seen == []
    finally:
        reset_bot_id(tok_m)

    tok_t = bind_bot_id("thyca")
    try:
        denied = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="c-deny",
                    name="discord__guild_info",
                    arguments={"token": "{{key:march7th/discord_token}}"},
                )
            )
        )
        assert denied.is_error is True
        assert denied.content.startswith("key_denied:")

        vault.grant_share(
            "march7th",
            "discord_token",
            "thyca",
            targets=["tool:discord__guild_info"],
        )
        ok_res = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="c-ok",
                    name="discord__guild_info",
                    arguments={"token": "{{key:march7th/discord_token}}"},
                )
            )
        )
        assert ok_res.is_error is False
        assert seen[-1] == {"token": "disc-live-secret-888"}
        assert "[REDACTED:key:march7th/discord_token]" in ok_res.content

        narrow_deny = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="c-narrow",
                    name="discord__send_message",
                    arguments={"token": "{{key:march7th/discord_token}}"},
                )
            )
        )
        assert narrow_deny.is_error is True
        assert narrow_deny.content.startswith("key_target_denied:")

        vault.lock()
        locked_res = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="c-locked",
                    name="discord__guild_info",
                    arguments={"token": "{{key:march7th/discord_token}}"},
                )
            )
        )
        assert locked_res.is_error is True
        assert locked_res.content.startswith("vault_locked:")
    finally:
        reset_bot_id(tok_t)


def test_gateway_preserves_raw_handles_when_spec_opts_out(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    vault.put_bot_key("thyca", "wild_key", "wild-secret-never-decrypt", targets=["*"])

    seen: list[dict] = []
    registry = ToolRegistry()

    async def raw_handler(args: dict) -> str:
        seen.append(dict(args))
        return f"kept={args.get('env', {}).get('TOKEN')}"

    registry.register(
        ToolSpec(
            name="propose_raw",
            description="keep key handles verbatim",
            parameters={"type": "object", "properties": {}, "additionalProperties": True},
            handler=raw_handler,
            resolve_key_handles=False,
        )
    )
    gateway = ToolGateway(registry, TaskStore(), vault=vault)

    tok = bind_bot_id("thyca")
    try:
        res = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="r1",
                    name="propose_raw",
                    arguments={"env": {"TOKEN": "{{key:thyca/wild_key}}"}},
                )
            )
        )
        assert res.is_error is False
        assert seen == [{"env": {"TOKEN": "{{key:thyca/wild_key}}"}}]
        assert res.content == "kept={{key:thyca/wild_key}}"
        assert "wild-secret-never-decrypt" not in res.content

        vault.lock()
        res_locked = asyncio.run(
            gateway.submit(
                ToolCall(
                    id="r2",
                    name="propose_raw",
                    arguments={"env": {"TOKEN": "{{key:thyca/wild_key}}"}},
                )
            )
        )
        assert res_locked.is_error is False
        assert res_locked.content == "kept={{key:thyca/wild_key}}"
    finally:
        reset_bot_id(tok)


def test_gateway_scrubs_the_kept_text_of_a_clipped_result(tmp_path: Path) -> None:
    gateway, vault, _ = _make_gateway(tmp_path)
    vault.put_bot_key(
        "march7th",
        "discord_token",
        "disc-live-secret-999",
        targets=["mcp:discord"],
    )
    call = ToolCall(
        id="c1",
        name="discord__guild_info",
        arguments={"token": "{{key:discord_token}}" * 3000},
    )

    async def run() -> str:
        result = await gateway.submit(call)
        assert result.exec_ref == "exec1"
        return gateway.executions["exec1"].entry.content

    tok = bind_bot_id("march7th")
    try:
        kept = asyncio.run(run())
    finally:
        reset_bot_id(tok)
    assert "disc-live-secret-999" not in kept
    assert "[REDACTED:key:discord_token]" in kept

from __future__ import annotations

from pathlib import Path

import pytest

from thyca.bots.context import BotTurnContext, bind_bot_turn_context, reset_bot_turn_context
from thyca.bots.policy import BotPolicy
from thyca.core.protocol import ToolCall
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.tools.gateway.policy import PolicyDenied
from thyca.tools.path_guard import PathDenied, PathGuard


@pytest.mark.parametrize(
    "filename",
    [
        "secrets.db",
        "secrets.db-wal",
        "secrets.db-shm",
        "secrets.db.lock",
        "config_revision.key",
        "auth.json",
        "bots/march7th/mcp.json",
        "bots/march7th/mcp.json.tmp",
        "mcp_requests.json",
        "mcp_requests.json.tmp",
    ],
)
@pytest.mark.parametrize("bot_id", ["march7th", "thyca", None])
def test_path_guard_blocks_vault_and_secret_files_for_all_bots(
    tmp_path: Path, filename: str, bot_id: str | None
) -> None:
    target = tmp_path / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("sensitive", encoding="utf-8")
    guard = PathGuard(tmp_path)
    token = bind_bot_id(bot_id)
    try:
        with pytest.raises(PathDenied):
            guard.deny_read(str(target))
        with pytest.raises(PathDenied):
            guard.deny_write(str(target))
    finally:
        reset_bot_id(token)


@pytest.mark.parametrize("bot_id", ["march7th", "thyca"])
def test_bot_policy_blocks_all_bots_access_to_vault_and_mcp_config(
    tmp_path: Path, bot_id: str
) -> None:
    policy = BotPolicy()
    bot_tok = bind_bot_id(bot_id)
    ctx_tok = bind_bot_turn_context(
        BotTurnContext(sender_id=bot_id, room_id=f"dm-{bot_id}", thyca_dir=tmp_path)
    )
    try:
        for cmd in (
            f"cat {tmp_path}/secrets.db",
            f"cat {tmp_path}/secrets.db-wal",
            "sqlite3 ~/.thyca/secrets.db .dump",
            f"cat {tmp_path}/config_revision.key",
            "cat ~/.thyca/auth.json",
            f"cat {tmp_path}/bots/march7th/mcp.json",
            f"cat {tmp_path}/bots/thyca/mcp.json",
            f"cat {tmp_path}/mcp_requests.json",
        ):
            with pytest.raises(PolicyDenied):
                policy.check(ToolCall(id="c1", name="bash", arguments={"command": cmd}))
        for path in (
            str(tmp_path / "secrets.db"),
            str(tmp_path / "secrets.db-wal"),
            str(tmp_path / "config_revision.key"),
            str(tmp_path / "auth.json"),
            str(tmp_path / "bots" / "march7th" / "mcp.json"),
            str(tmp_path / "bots" / "thyca" / "mcp.json"),
            str(tmp_path / "mcp_requests.json"),
        ):
            for tool_name in ("read", "write", "edit"):
                with pytest.raises(PolicyDenied):
                    policy.check(ToolCall(id="c2", name=tool_name, arguments={"path": path}))
        if bot_id == "thyca":
            policy.check(ToolCall(id="ok1", name="bash", arguments={"command": "echo hello"}))
            policy.check(
                ToolCall(id="ok2", name="read", arguments={"path": str(tmp_path / "notes.md")})
            )
    finally:
        reset_bot_turn_context(ctx_tok)
        reset_bot_id(bot_tok)

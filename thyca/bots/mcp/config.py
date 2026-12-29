"""Per-bot MCP server configuration store (``bots/<bot_id>/mcp.json``, mode 0600).

Each bot may declare its own isolated MCP servers whose ``env`` values reference
opaque Vault key handles (``{{key:<key_id>}}`` or ``{{key:<owner>/<key_id>}}``).
Per-bot MCP processes are strictly scoped to their owning bot and are stopped
whenever the Vault locks, a required key/grant expires or is revoked, or the
bot is deleted.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

from thyca.bots.settings import _check_bot_id, _real_bot_dir
from thyca.configs import (
    ConfigError,
    McpServerCfg,
    atomic_write_text,
    stored_env_moves,
)
from thyca.vault import has_handles

MCP_FILENAME = "mcp.json"
_SERVER_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_ALLOWED_SERVER_KEYS = frozenset({"command", "args", "env"})


class BotMcpError(RuntimeError):
    """Per-bot MCP configuration could not be validated, read, or written."""


class BotMcpSecretMoveError(BotMcpError):
    """Stored plain env values would move to a changed command or args."""


def mcp_path(root: Path, bot_id: str) -> Path:
    _check_bot_id(bot_id)
    return Path(root) / "bots" / bot_id / MCP_FILENAME


def _parse_servers(raw: object) -> dict[str, McpServerCfg]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise BotMcpError("mcpServers must be a JSON object")
    out: dict[str, McpServerCfg] = {}
    for name, value in raw.items():
        if not isinstance(name, str) or not _SERVER_NAME_RE.fullmatch(name) or "__" in name:
            raise BotMcpError(f"invalid MCP server name: {name!r}")
        if not isinstance(value, dict):
            raise BotMcpError(f"mcpServers[{name!r}] must be an object")
        unknown = sorted(set(value) - _ALLOWED_SERVER_KEYS)
        if unknown:
            raise BotMcpError(f"unknown keys in mcpServers[{name!r}]: {', '.join(unknown)}")
        try:
            out[name] = McpServerCfg(
                command=value.get("command", ""),
                args=value.get("args", []),
                env=value.get("env", {}),
            )
        except ConfigError as exc:
            raise BotMcpError(f"mcpServers[{name!r}]: {exc}") from exc
    return out


def read_bot_mcp(root: Path, bot_id: str) -> dict[str, McpServerCfg]:
    """Read ``bots/<bot_id>/mcp.json``; returns {} when missing, raises on corrupt/symlink."""
    try:
        bot_dir = _real_bot_dir(root, bot_id)
    except Exception as exc:
        raise BotMcpError("unknown bot") from exc
    target = bot_dir / MCP_FILENAME
    try:
        if target.is_symlink():
            raise BotMcpError("bot mcp config unavailable")
        if not target.exists():
            return {}
        if not target.is_file():
            raise BotMcpError("bot mcp config unavailable")
        raw_text = target.read_text(encoding="utf-8")
    except BotMcpError:
        raise
    except (OSError, UnicodeDecodeError) as exc:
        raise BotMcpError("bot mcp config unavailable") from exc
    try:
        data = json.loads(raw_text)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise BotMcpError("bot mcp config invalid JSON") from exc
    if not isinstance(data, dict) or not set(data) <= {"mcpServers"}:
        raise BotMcpError("bot mcp config must contain only mcpServers")
    return _parse_servers(data.get("mcpServers"))


def write_bot_mcp(
    root: Path, bot_id: str, servers: dict[str, McpServerCfg]
) -> dict[str, McpServerCfg]:
    """Atomically write ``bots/<bot_id>/mcp.json`` with mode 0600."""
    try:
        bot_dir = _real_bot_dir(root, bot_id)
    except Exception as exc:
        raise BotMcpError("unknown bot") from exc
    validated = _parse_servers({name: asdict(cfg) for name, cfg in servers.items()})
    target = bot_dir / MCP_FILENAME
    try:
        if target.is_symlink():
            raise BotMcpError("bot mcp config unavailable")
    except OSError as exc:
        raise BotMcpError("bot mcp config unavailable") from exc
    payload = {"mcpServers": {name: asdict(cfg) for name, cfg in validated.items()}}
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    try:
        atomic_write_text(target, text, mode=0o600)
    except Exception as exc:
        raise BotMcpError("cannot save bot mcp config") from exc
    return validated


def parse_bot_mcp_payload(
    raw_servers: object,
    existing: dict[str, McpServerCfg],
    *,
    allow_secret_move: bool = False,
) -> dict[str, McpServerCfg]:
    """Parse an API ``mcpServers`` dict while preserving masked non-handle env values."""
    if not isinstance(raw_servers, dict):
        raise BotMcpError("mcpServers must be an object")
    merged: dict[str, dict[str, object]] = {}
    for name, entry in raw_servers.items():
        if not isinstance(entry, dict):
            merged[name] = entry
            continue
        item = dict(entry)
        env = item.get("env")
        prev = existing.get(name)
        if isinstance(env, dict) and prev is not None:
            next_env = dict(env)
            for k, v in env.items():
                if v == "" and k in prev.env and not has_handles(prev.env[k]):
                    next_env[k] = prev.env[k]
            item["env"] = next_env
        merged[name] = item
    parsed = _parse_servers(merged)
    if not allow_secret_move and stored_env_moves(raw_servers, existing):
        raise BotMcpSecretMoveError("stored MCP env values need the vault passphrase")
    return parsed


def bot_mcp_to_public_dict(servers: dict[str, McpServerCfg]) -> dict[str, dict[str, object]]:
    """Serialize per-bot MCP servers for APIs: keeps ``{{key:...}}`` handles, masks raw env values."""
    out: dict[str, dict[str, object]] = {}
    for name, cfg in servers.items():
        masked_env: dict[str, str] = {}
        for k, v in cfg.env.items():
            masked_env[k] = v if (not v or has_handles(v)) else ""
        out[name] = {
            "command": cfg.command,
            "args": list(cfg.args),
            "env": masked_env,
        }
    return out


def list_all_bot_mcp(root: Path, bot_ids: list[str]) -> dict[str, dict[str, McpServerCfg]]:
    """Best-effort load of every live bot's ``mcp.json``."""
    out: dict[str, dict[str, McpServerCfg]] = {}
    for bid in bot_ids:
        try:
            servers = read_bot_mcp(root, bid)
        except BotMcpError:
            continue
        if servers:
            out[bid] = servers
    return out

"""Per-bot MCP inspection and approval-card tools: ``list_mcp``, ``propose_mcp``.

Bots cannot read or write ``bots/<bot_id>/mcp.json`` directly (blocked by
``PathGuard`` and ``BotPolicy`` for every bot including ``thyca``). Instead,
``list_mcp`` returns masked metadata + live status, and ``propose_mcp`` sends
an ``mcp_approval`` card to the user in the proposer's DM (optionally bundling
Vault key-share grants for any owner keys referenced in ``env``) so the user
can review and activate in one click.
"""
from __future__ import annotations

import json
import sys

from thyca.bots.context import current_bot_turn_context
from thyca.bots.mcp_config import BotMcpError
from thyca.bots.registry import RegistryError
from thyca.memories.identity import current_bot_id
from thyca.tools.registry import ToolRegistry, ToolSpec
from thyca.vault import VaultError

GROUP_MCP_WAIT_STATUS = "Đang chờ duyệt cấu hình MCP riêng."


def _sender_and_room() -> tuple[str | None, str]:
    ctx = current_bot_turn_context()
    sender = ctx.sender_id if ctx is not None else current_bot_id()
    room = ctx.room_id if ctx is not None else ""
    return sender, room


def register_mcp_tools(registry: ToolRegistry, deps) -> None:
    """Register ``list_mcp`` and ``propose_mcp`` on the shared registry."""
    for spec in (_list_mcp_spec(deps), _propose_mcp_spec(deps)):
        if registry.get(spec.name) is None:
            registry.register(spec)


def _list_mcp_spec(deps) -> ToolSpec:
    async def handler(args: dict) -> str:
        sender, _ = _sender_and_room()
        if not sender:
            return "denied: list_mcp requires an in-flight bot turn"
        raw_target = args.get("bot_id")
        if raw_target is None or (isinstance(raw_target, str) and not raw_target.strip()):
            target = sender
        elif isinstance(raw_target, str):
            target = raw_target.strip()
        else:
            return "invalid argument: bot_id must be a string"
        if target != sender and sender != "thyca":
            return f"denied: only thyca can inspect MCP servers of another bot ({target})"
        fn = getattr(deps, "bot_mcp_list", None)
        if not callable(fn):
            return "list_mcp failed: per-bot MCP inspection is unavailable here"
        try:
            payload = fn(target)
        except (RegistryError, BotMcpError) as exc:
            return f"list_mcp failed: {exc}"
        return json.dumps(payload, ensure_ascii=False)

    return ToolSpec(
        name="list_mcp",
        description=(
            "List masked per-bot MCP server configs, live statuses, and pending approval "
            "requests. Defaults to your own bot; only thyca may pass bot_id to inspect "
            "another team bot. Never returns raw secret values."
        ),
        parameters={
            "type": "object",
            "properties": {
                "bot_id": {"type": "string"},
            },
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=True,
        # SECURITY: preserve {{key:...}} handles verbatim so list_mcp never decrypts secrets.
        resolve_key_handles=False,
    )


def _propose_mcp_spec(deps) -> ToolSpec:
    async def handler(args: dict) -> str:
        sender, origin = _sender_and_room()
        if not sender:
            return "denied: propose_mcp requires an in-flight bot turn"
        propose_fn = getattr(deps, "propose_bot_mcp", None)
        cancel_fn = getattr(deps, "cancel_bot_mcp_request", None)
        if not callable(propose_fn):
            return "propose_mcp failed: per-bot MCP approval workflow is unavailable here"

        raw_target = args.get("bot_id")
        if raw_target is None or (isinstance(raw_target, str) and not raw_target.strip()):
            target = sender
        elif isinstance(raw_target, str):
            target = raw_target.strip()
        else:
            return "invalid argument: bot_id must be a string"
        if target != sender and sender != "thyca":
            return f"denied: only thyca can propose MCP changes for another bot ({target})"

        server_name = args.get("server_name")
        reason = args.get("reason")
        action = args.get("action") or "upsert"
        command = args.get("command") or ""
        raw_args = args.get("args")
        raw_env = args.get("env")
        share_ttl_seconds = args.get("share_ttl_seconds")

        if not isinstance(server_name, str) or not server_name.strip():
            return "missing argument: server_name"
        if not isinstance(reason, str) or not reason.strip():
            return "missing argument: reason"
        if not isinstance(action, str) or action not in ("upsert", "remove"):
            return "invalid argument: action must be 'upsert' or 'remove'"
        if action == "upsert" and (not isinstance(command, str) or not command.strip()):
            return "missing argument: command (required when action='upsert')"
        if raw_args is None:
            norm_args: list[str] = []
        elif isinstance(raw_args, list) and all(isinstance(x, str) for x in raw_args):
            norm_args = list(raw_args)
        else:
            return "invalid argument: args must be a list of strings"
        if raw_env is None:
            norm_env: dict[str, str] = {}
        elif isinstance(raw_env, dict) and all(
            isinstance(k, str) and isinstance(v, str) for k, v in raw_env.items()
        ):
            norm_env = dict(raw_env)
        else:
            return "invalid argument: env must be an object mapping string keys to string values"

        if deps.dm_resolve is None or deps.dm_card_post is None:
            return "propose_mcp failed: DM approval card delivery is unavailable here"
        dm_id = deps.dm_resolve(sender)
        if not dm_id:
            return "propose_mcp failed: could not resolve own DM"

        try:
            req = propose_fn(
                proposer_bot_id=sender,
                target_bot_id=target,
                action=action,
                server_name=server_name.strip(),
                command=command.strip() if isinstance(command, str) else "",
                args=norm_args,
                env=norm_env,
                reason=reason.strip(),
                origin_window=origin or dm_id,
                dm_window=dm_id,
                share_ttl_seconds=share_ttl_seconds,
            )
        except (RegistryError, BotMcpError, VaultError, ValueError) as exc:
            return f"propose_mcp failed: {exc}"

        card = {
            "type": "mcp_approval",
            "request_id": req.request_id,
            "proposer_bot_id": sender,
            "target_bot_id": req.target_bot_id,
            "action": req.action,
            "server_name": req.server_name,
            "command": req.command,
            "args": list(req.args),
            "env": dict(req.env),
            "bundled_shares": [dict(item) for item in req.bundled_shares],
            "reason": req.reason,
            "title": (
                f"Gỡ MCP riêng {req.server_name} khỏi {req.target_bot_id}?"
                if req.action == "remove"
                else f"Gắn MCP riêng {req.server_name} cho {req.target_bot_id}?"
            ),
        }
        try:
            posted = deps.dm_card_post(sender, card)
        except Exception as exc:
            if callable(cancel_fn):
                cancel_fn(req.request_id)
            return f"propose_mcp failed: card delivery error: {type(exc).__name__}"
        if not isinstance(posted, dict) or posted.get("ok") is not True:
            if callable(cancel_fn):
                cancel_fn(req.request_id)
            return f"propose_mcp failed: card delivery refused: {posted}"
        if origin and origin != dm_id and deps.room_post is not None:
            try:
                deps.room_post(sender, GROUP_MCP_WAIT_STATUS, origin)
            except Exception as exc:
                print(
                    f"warning: propose_mcp group wait notice failed: {type(exc).__name__}",
                    file=sys.stderr,
                )
        return json.dumps(
            {
                "ok": True,
                "request_id": req.request_id,
                "proposer_bot_id": sender,
                "target_bot_id": req.target_bot_id,
                "server_name": req.server_name,
                "action": req.action,
                "bundled_shares": [dict(item) for item in req.bundled_shares],
                "status": "waiting",
                "waiting_for_user": True,
            },
            ensure_ascii=False,
        )

    return ToolSpec(
        name="propose_mcp",
        description=(
            "Propose attaching, updating, or removing a per-bot MCP stdio server via an "
            "approval card in your DM. Never edit bots/<bot_id>/mcp.json directly (blocked "
            "by PathGuard). Defaults to your own bot; only thyca may pass bot_id to configure "
            "another team bot. When env references one of YOUR OWN Vault keys for another bot "
            "using {{key:<your_bot_id>/<key_id>}}, missing share grants for mcp:<server_name> "
            "are bundled automatically into the same 1-click approval card. After calling this "
            "tool, end your turn briefly while waiting for the user to approve."
        ),
        parameters={
            "type": "object",
            "properties": {
                "bot_id": {"type": "string"},
                "server_name": {"type": "string"},
                "action": {"type": "string", "enum": ["upsert", "remove"]},
                "command": {"type": "string"},
                "args": {"type": "array", "items": {"type": "string"}},
                "env": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                },
                "reason": {"type": "string"},
                "share_ttl_seconds": {"type": "integer"},
            },
            "required": ["server_name", "reason"],
            "additionalProperties": False,
        },
        handler=handler,
        # SECURITY: preserve {{key:...}} handles verbatim so secrets never decrypt into cards.
        resolve_key_handles=False,
    )

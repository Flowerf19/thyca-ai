"""HTTP handlers for bot command approvals and stored command rules."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from thyca.bots.command_approval import (
    ApprovalInvalid,
    ApprovalNotFound,
    ApprovalSaveFailed,
    CommandApprovals,
)
from thyca.bots.command_rules import (
    CommandRulesError,
    UnknownBotError,
    read_command_rules,
    remove_command_rule,
)
from thyca.bots.registry import BotRegistry, RegistryError

if TYPE_CHECKING:
    from thyca.app.chat_app import ChatApp


def command_approval_post(
    handler: Any, chat: ChatApp | None, root: Path, bot_id: str
) -> None:
    try:
        payload = handler._read_json()
    except ValueError:
        handler._json(400, {"error": "invalid body"})
        return
    request_id = payload.get("request_id")
    decision = payload.get("decision")
    if not isinstance(request_id, str) or not request_id:
        handler._json(400, {"error": "invalid request_id"})
        return
    if not isinstance(decision, str):
        handler._json(400, {"error": "invalid decision"})
        return
    try:
        BotRegistry(root).require(bot_id)
    except RegistryError:
        handler._json(404, {"error": "bot not found"})
        return
    approvals = _approvals_for(chat)
    if approvals is None:
        handler._json(500, {"error": "approvals unavailable"})
        return
    try:
        outcome = approvals.answer(bot_id, request_id, decision)
    except ApprovalInvalid as exc:
        handler._json(400, {"error": str(exc)})
        return
    except ApprovalNotFound as exc:
        handler._json(404, {"error": str(exc)})
        return
    except ApprovalSaveFailed:
        handler._json(500, {"error": "could not save always rule"})
        return
    handler._json(200, {"ok": True, "request_id": request_id, "outcome": outcome})


def command_rules_get(handler: Any, root: Path, bot_id: str) -> None:
    try:
        BotRegistry(root).require(bot_id)
    except RegistryError:
        handler._json(404, {"error": "bot not found"})
        return
    try:
        rules = read_command_rules(root, bot_id)
    except UnknownBotError:
        handler._json(404, {"error": "bot not found"})
        return
    except CommandRulesError:
        handler._json(500, {"error": "command rules unavailable"})
        return
    handler._json(200, {"rules": rules})


def command_rules_delete(handler: Any, root: Path, bot_id: str) -> None:
    try:
        payload = handler._read_json()
    except ValueError:
        handler._json(400, {"error": "invalid body"})
        return
    command = payload.get("command")
    cwd = payload.get("cwd")
    if not isinstance(command, str) or not isinstance(cwd, str):
        handler._json(400, {"error": "command and cwd must be strings"})
        return
    try:
        BotRegistry(root).require(bot_id)
    except RegistryError:
        handler._json(404, {"error": "bot not found"})
        return
    try:
        rules = remove_command_rule(root, bot_id, command, cwd)
    except UnknownBotError:
        handler._json(404, {"error": "bot not found"})
        return
    except LookupError:
        handler._json(404, {"error": "rule not found"})
        return
    except CommandRulesError:
        handler._json(500, {"error": "command rules unavailable"})
        return
    handler._json(200, {"rules": rules})


def _approvals_for(chat: ChatApp | None) -> CommandApprovals | None:
    value = getattr(chat, "_command_approvals", None) if chat is not None else None
    return value if isinstance(value, CommandApprovals) else None

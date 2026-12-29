"""Gateway policy for bot turns: card enforcement at submit time.

What the Agent Card denies (`hidden_tools`, ``bash: deny``, memory off) wins
over every allowlist (master §2) and holds for every bot, Thyca included: a
denied tool is refused at submit time by name, so it also covers MCP tools
loaded later. When the runtime binds an allowlist, any call outside it is
denied (an empty allowlist therefore means *no* tools at all). For non-system
bots the policy is fail-closed in depth behind the schema filter:

* file tools (``read``/``write``/``edit``) may not target the team-control
  files (``bots/**``, ``config.json``, ``skills-team/**``) — the same rule
  :class:`PathGuard` enforces inside the handlers;
* ``bash`` may not reference those targets by absolute/``~`` path or by
  ``TWIN.md`` name (legacy ``BOT.md`` included) — bash otherwise
  bypasses PathGuard by design.

The denied/allowed sets travel on ContextVars bound by the bot runtime
for the in-flight turn; the default (no bot) allows all — zero behavior
change for existing single-user turns.
"""
from __future__ import annotations

import os as _os
import secrets as _secrets
from contextvars import ContextVar
from pathlib import Path
from pathlib import Path as _Path

from thyca.bots.card import CARD_FILENAMES
from thyca.bots.command_approval import (
    CANNOT_ASK_CHANGE_MESSAGE,
    CANNOT_ASK_MESSAGE,
    DENIED_CHANGE_MESSAGE,
    DENIED_MESSAGE,
    EXPIRED_MESSAGE,
    UNREADABLE_MESSAGE,
    ApprovalRequested,
    CommandGrant,
    raises_command_level,
)
from thyca.bots.command_rules import is_command_allowed
from thyca.bots.context import BotTurnContext, current_bot_turn_context
from thyca.bots.registry import BotRegistry
from thyca.core.protocol import ToolCall
from thyca.memories.identity import current_bot_id
from thyca.skills.sharing import (
    SharingService,
    skill_refs_for,
    skill_refs_match,
)
from thyca.tools.gateway.policy import Policy, PolicyDenied
from thyca.tools.path_guard import absolutize

_hidden_tools: ContextVar[frozenset[str] | None] = ContextVar(
    "thyca_hidden_tools", default=None
)
_allowed_tools: ContextVar[frozenset[str] | None] = ContextVar(
    "thyca_allowed_tools", default=None
)

_FILE_TOOLS = frozenset({"read", "write", "edit"})


def bind_hidden_tools(names: frozenset[str] | None):
    """Pin the hidden-tool deny set for the in-flight turn."""
    return _hidden_tools.set(names)


def reset_hidden_tools(token) -> None:
    _hidden_tools.reset(token)


def bind_allowed_tools(names: frozenset[str] | None):
    """Pin the fail-closed allowlist for a bot turn.

    ``None`` means unbound (user / Thyca without a tool list: no restriction);
    an empty frozenset means the bot may call nothing."""
    return _allowed_tools.set(names)


def reset_allowed_tools(token) -> None:
    _allowed_tools.reset(token)


def _is_system_bot() -> bool:
    bot_id = current_bot_id()
    return bot_id is None or bot_id == "thyca"


_VAULT_SENSITIVE_NAMES = (
    "command_rules.json",
    "secrets.db",
    "config_revision.key",
    "auth.json",
    "mcp.json",
    "mcp_requests.json",
)


def _vault_roots() -> list[Path]:
    ctx = current_bot_turn_context()
    root = ctx.thyca_dir if ctx is not None else None
    if root is None:
        root = Path.home() / ".thyca"
    try:
        root = Path(root).resolve()
    except (OSError, RuntimeError, ValueError):
        root = Path(root)
    return [
        root / "secrets.db",
        root / "config_revision.key",
        root / "auth.json",
        root / "mcp_requests.json",
    ]


def _targets_vault_protected(value: str) -> bool:
    """True when a path/command references vault DB, HMAC key, legacy auth, or per-bot mcp.json."""
    if not isinstance(value, str) or not value:
        return False
    text = value.replace("\\", "/")
    for target in _vault_roots():
        absolute = str(target)
        if absolute in text or absolute.replace(str(Path.home()), "~") in text:
            return True
    lowered = text.lower()
    return any(name in lowered for name in _VAULT_SENSITIVE_NAMES)


def _protected_roots() -> list[Path]:
    ctx = current_bot_turn_context()
    root = ctx.thyca_dir if ctx is not None else None
    if root is None:
        root = Path.home() / ".thyca"
    try:
        root = Path(root).resolve()
    except (OSError, RuntimeError, ValueError):
        root = Path(root)
    return [
        root / "bots",
        root / "config.json",
        root / "skills-team",
        *_vault_roots(),
    ]


def _targets_protected(value: str) -> bool:
    """True when a path/command string references a team-control or vault target."""
    if _targets_vault_protected(value):
        return True
    if not isinstance(value, str) or not value:
        return False
    text = value.replace("\\", "/")
    for target in _protected_roots():
        absolute = str(target)
        if absolute in text or absolute.replace(str(Path.home()), "~") in text:
            return True
    lowered = text.lower()
    if "/.thyca/bots" in lowered or "/.thyca/skills-team" in lowered:
        return True
    return lowered.rstrip("/").endswith("/.thyca/config.json") or "~/.thyca/config.json" in lowered


async def _ask_user(
    ctx: BotTurnContext,
    event: ApprovalRequested,
    *,
    key: tuple,
    denied: set[tuple],
    denied_text: str,
    nobody_text: str,
) -> None:
    """Return when the user agrees; every other outcome raises ``PolicyDenied``."""
    if key in denied:
        raise PolicyDenied(denied_text)
    if not ctx.can_ask_approval:
        raise PolicyDenied(nobody_text)
    outcome = await ctx.scope.command_approvals.ask(
        event,
        event_sink=ctx.event_sink,
        root=_Path(ctx.thyca_dir),
        status_tracker=ctx.approval_status_tracker,
        span_id=ctx.span_id,
    )
    if outcome in ("once", "always"):
        return
    if outcome == "denied":
        denied.add(key)
        raise PolicyDenied(denied_text)
    raise PolicyDenied(EXPIRED_MESSAGE if outcome == "expired" else nobody_text)


class BotPolicy(Policy):
    """Default allow-all plus the in-flight bot's card enforcement."""

    async def approve(self, call: ToolCall) -> CommandGrant | None:
        """Ask the user before bash runs or a bot's command level is raised."""
        ctx = current_bot_turn_context()
        if ctx is None:
            return None
        if call.name == "bash":
            await self._approve_command(ctx, call.arguments["command"])
        elif call.name in ("bot_create", "bot_edit_card") and _is_system_bot():
            return await self._approve_level(ctx, call)
        return None

    async def _approve_command(self, ctx: BotTurnContext, command: str) -> None:
        if ctx.bash_level == "allow" or not command.strip():
            return
        if ctx.bash_level != "ask":
            raise PolicyDenied(CANNOT_ASK_MESSAGE)
        try:
            command.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise PolicyDenied(UNREADABLE_MESSAGE) from exc
        cwd = _os.getcwd()
        if is_command_allowed(_Path(ctx.thyca_dir), ctx.sender_id, command, cwd):
            return
        await _ask_user(
            ctx,
            ApprovalRequested(
                request_id=f"cmd-{_secrets.token_hex(6)}",
                bot_id=ctx.sender_id,
                kind="command",
                command=command,
                cwd=cwd,
                choices=("once", "always", "deny"),
            ),
            key=(command, cwd),
            denied=ctx.denied_commands,
            denied_text=DENIED_MESSAGE,
            nobody_text=CANNOT_ASK_MESSAGE,
        )

    async def _approve_level(self, ctx: BotTurnContext, call: ToolCall) -> CommandGrant:
        from thyca.bots.admin_tools.lifecycle import compute_call_levels  # noqa: PLC0415 -- reason: avoid import cycle at module load

        try:
            target, before, after = compute_call_levels(
                BotRegistry(_Path(ctx.thyca_dir)), call.name, call.arguments
            )
        except Exception:
            return CommandGrant()
        if not raises_command_level(before, after, new_bot=call.name == "bot_create"):
            return CommandGrant()
        await _ask_user(
            ctx,
            ApprovalRequested(
                request_id=f"cmd-{_secrets.token_hex(6)}",
                bot_id=ctx.sender_id,
                kind="command_level",
                tool=call.name,
                target_bot_id=target,
                from_level=before,
                to_level=after,
                choices=("once", "deny"),
            ),
            key=(call.name, target, before, after),
            denied=ctx.denied_changes,
            denied_text=DENIED_CHANGE_MESSAGE,
            nobody_text=CANNOT_ASK_CHANGE_MESSAGE,
        )
        return CommandGrant(agreed=(before, after))

    def check(self, call: ToolCall) -> None:
        hidden = _hidden_tools.get()
        if hidden and call.name in hidden:
            raise PolicyDenied(f"tool hidden by bot card: {call.name}")
        # SECURITY: enforce vault & per-bot mcp.json protection for every bot including thyca.
        if current_bot_id() is not None:
            if call.name in _FILE_TOOLS:
                vault_path = call.arguments.get("path") if isinstance(call.arguments, dict) else None
                if isinstance(vault_path, str) and _targets_vault_protected(vault_path):
                    raise PolicyDenied(f"bot may not access vault or per-bot mcp file: {vault_path}")
            if call.name == "bash":
                vault_cmd = call.arguments.get("command") if isinstance(call.arguments, dict) else None
                if isinstance(vault_cmd, str) and _targets_vault_protected(vault_cmd):
                    raise PolicyDenied("bot may not access vault or per-bot mcp files via bash")
        allowed = _allowed_tools.get()
        if allowed is not None and call.name not in allowed:
            raise PolicyDenied(
                f"tool not in bot card allowlist: {call.name}"
            )
        if _is_system_bot():
            return
        if call.name in _FILE_TOOLS:
            path = call.arguments.get("path") if isinstance(call.arguments, dict) else None
            if isinstance(path, str) and path.strip():
                try:


                    ctx = current_bot_turn_context()
                    root = ctx.thyca_dir if ctx is not None else None
                    if root is None:
                        root = _Path.home() / ".thyca"
                    try:
                        root = _Path(root).resolve()
                    except (OSError, RuntimeError, ValueError):
                        root = _Path(root)
                    raw = absolutize(path)
                    if not raw.is_absolute():
                        raw = _Path.cwd() / raw
                    lexical = _Path(_os.path.normpath(str(raw)))
                    try:
                        resolved = lexical.resolve()
                    except (OSError, RuntimeError, ValueError):
                        resolved = lexical
                    ref_lex, ref_res = skill_refs_for(root, lexical, resolved)
                    if not skill_refs_match(ref_lex, ref_res):
                        raise PolicyDenied(f"bot may not access team-control file: {path}")
                    ref = ref_lex if ref_lex is not None else ref_res
                except PolicyDenied:
                    raise
                except (OSError, ValueError, TypeError):
                    ref = None
                if ref is not None:
                    try:
                        svc = SharingService(root)
                        bot = current_bot_id()
                        ok = (
                            svc.can_read_skill(bot, ref)
                            if call.name == "read"
                            else svc.can_write_skill(bot, ref)
                        )
                    except (OSError, ValueError):
                        ok = False
                    if not ok:
                        raise PolicyDenied(f"bot may not access team-control file: {path}")
                elif _targets_protected(path):
                    raise PolicyDenied(f"bot may not access team-control file: {path}")
        if call.name == "bash":
            command = call.arguments.get("command") if isinstance(call.arguments, dict) else None
            if isinstance(command, str) and (
                _targets_protected(command)
                or any(name in command for name in CARD_FILENAMES)
            ):
                raise PolicyDenied("bot may not access team-control files via bash")

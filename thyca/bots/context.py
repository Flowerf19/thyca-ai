"""In-flight bot turn context (leaf: stdlib only, no thyca imports).

Bound by BotRuntime for the duration of every AgentLoop turn. A2A send
tools read the sender identity, room,
trace, and span from here — never from tool arguments — and the gateway
policy reads the thyca root for its protected-path checks.
"""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable
    from zoneinfo import ZoneInfo

    from thyca.agents.act import Act
    from thyca.agents.think import LLMPort
    from thyca.bots.command_approval import CommandGrant
    from thyca.conversations.runtime.store import ConversationStore
    from thyca.memories.active import ActiveMemory, ActiveState


@dataclass
class BotTurnScope:
    """Minimal shared app references required by every workspace turn."""

    store: ConversationStore
    act: Act
    tools: list[dict] | None
    memory: ActiveMemory
    state: ActiveState
    zone: ZoneInfo
    injected_connect: LLMPort | None = None
    mcp_status: str = ""
    mcp_visibility: Callable[[str], tuple[frozenset[str], frozenset[str]]] | None = None
    mcp_schemas: Callable[[str], dict[str, dict]] | None = None
    command_approvals: Any = None


@dataclass
class BotTurnContext:
    sender_id: str
    room_id: str
    trace_id: str | None = None
    span_id: str | None = None
    parent_span_id: str | None = None
    scope: BotTurnScope | None = None
    turn_cfg: Any = None
    model_override: str | None = None
    effort_override: str | None = None
    event_sink: Any = None
    thyca_dir: Any = None
    window: Any = None
    pending_private_id: str | None = None
    compact: Callable[..., Awaitable[dict]] | None = None
    can_ask_approval: bool = False
    bash_level: str | None = None
    approval_status_tracker: Any = None
    denied_commands: set[tuple[str, str]] = field(default_factory=set)
    denied_changes: set[tuple] = field(default_factory=set)


_turn_context: ContextVar[BotTurnContext | None] = ContextVar(
    "thyca_bot_turn_context", default=None
)


def bind_bot_turn_context(ctx: BotTurnContext | None):
    return _turn_context.set(ctx)


def reset_bot_turn_context(token) -> None:
    _turn_context.reset(token)


def current_bot_turn_context() -> BotTurnContext | None:
    return _turn_context.get()


_command_grant: ContextVar[CommandGrant | None] = ContextVar(
    "thyca_command_grant", default=None
)


def bind_command_grant(grant: CommandGrant):
    return _command_grant.set(grant)


def reset_command_grant(token) -> None:
    _command_grant.reset(token)


def current_command_grant() -> CommandGrant | None:
    return _command_grant.get()

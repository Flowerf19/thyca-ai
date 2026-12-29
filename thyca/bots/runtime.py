"""Bot runtime: one shared AgentLoop architecture, configured per card.

Every bot turn is an instance of the existing ``build_agent_loop`` wiring
(master §1: no new loop engine), with model/tools/snapshot taken from the
bot's Agent Card. Each bot keeps one internal conversation per room (plan B);
continuity lives in the bot's memory/skills, not in a lifelong transcript.
"""
from __future__ import annotations

import asyncio
import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass as _dataclass
from dataclasses import replace as _replace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from zoneinfo import ZoneInfo

from thyca.agents.compacting import compact_with_llm
from thyca.agents.context_budget import checkpoint_state, is_checkpoint_call
from thyca.agents.events import EventSink, wire_retry_events
from thyca.agents.shrink import estimate_wire_tokens
from thyca.bots.bus import MAX_REF_CHARS, MAX_REFS, Bus, Envelope, new_span_id
from thyca.bots.card import BASELINE_BOT_TOOLS, BotCard
from thyca.bots.command_approval import BASH_APPROVAL_NOTE, command_level_of
from thyca.bots.context import (
    BotTurnContext,
    BotTurnScope,
    bind_bot_turn_context,
    current_bot_turn_context,
    reset_bot_turn_context,
)
from thyca.bots.policy import (
    bind_allowed_tools,
    bind_hidden_tools,
    reset_allowed_tools,
    reset_hidden_tools,
)
from thyca.bots.private_followups import PrivateFollowupStore
from thyca.bots.registry import BotRegistry, RegistryError
from thyca.bots.status import AgentStatusTracker
from thyca.bots.tasks import derive_open_tasks
from thyca.bots.timeline import CanonicalConversationStore, WorkspaceTimeline
from thyca.bots.usage import is_countable_number, is_stop_status
from thyca.bots.workspace import WorkspaceRegistry, WorkspaceTurnConflict
from thyca.bots.workspace_context import (
    WorkspaceContextBuilder,
    build_workspace_hot,
    overhead_tokens,
)
from thyca.configs import DEFAULT_TIMELINE_TIMEZONE, Config, KeyAddressError
from thyca.conversations.runtime import ConversationManager, calibration_factor
from thyca.conversations.runtime.errors import ConversationNotFound
from thyca.conversations.runtime.store import ConversationStore
from thyca.conversations.runtime.summary import SUMMARY_MAX_CHARS
from thyca.conversations.runtime.wire import group_reading_row, is_group_reading
from thyca.core.channel import WORK_REF_RE, ChannelEvent, WindowRef
from thyca.core.channel import WindowRef as _PrivateWindow
from thyca.core.context import BACKSTOP_RATIO
from thyca.core.protocol import Message as _Msg
from thyca.core.protocol import parse_ts
from thyca.llms.llm_base import LLMError
from thyca.llms.llm_factory import ConnectFactory
from thyca.llms.prompt_manager import PromptManager
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.memories.visibility import (
    MemoryView,
    bound_memory_view,
    current_memory_view,
)
from thyca.tools.gateway.execution import bind_private_span, reset_private_span
from thyca.tools.memory_tools import bind_chat_conversation, reset_chat_conversation

if TYPE_CHECKING:
    from thyca.bots.timeline import CanonicalConversationStore
    from thyca.conversations.runtime import ConversationRuntime

ADMIN_TOOL_PREFIX = "bot_"

MEMORY_READ_TOOLS = frozenset({"memory_search", "memory_get"})
MEMORY_WRITE_TOOLS = frozenset({"memory_note", "memory_task", "memory_forget"})

PEER_TOOL_NAMES = frozenset({"bot_send", "bot_fetch", "task_open", "message_user", "ask_user", "report_error"})


def denied_tools(card: BotCard) -> frozenset[str]:
    """Every tool that the card forbids by name, whoever the bot is."""
    denied = set(card.hidden_tools)
    if not card.memory.read:
        denied |= MEMORY_READ_TOOLS
    if not card.memory.write:
        denied |= MEMORY_WRITE_TOOLS
    if card.bash == "deny":
        denied.add("bash")
    return frozenset(denied)


def filtered_tool_schemas(
    schemas: list[dict] | None,
    card: BotCard,
    *,
    owned_mcp_tools: frozenset[str] = frozenset(),
    foreign_mcp_tools: frozenset[str] = frozenset(),
    bot_mcp_schemas: dict[str, dict] | None = None,
) -> list[dict] | None:
    """Apply the card's allowlist + hidden_tools + per-bot MCP isolation.

    Rules (master §2): ``hidden_tools`` wins over ``tools``; per-bot MCP
    tools belonging exclusively to other bots (``foreign_mcp_tools``) are
    hidden from every bot including Thyca; child bots never see ``bot_*``
    admin tools (``bot_send`` is the one exception); ``memory{read,write}``
    and ``bash: deny`` drop their tool families.
    """
    if schemas is None:
        return None
    names = {schema.get("function", {}).get("name") for schema in schemas}
    keep: set[str] = set(names) - denied_tools(card) - set(foreign_mcp_tools)
    if not card.system:
        keep = {
            name
            for name in keep
            if name in PEER_TOOL_NAMES or not str(name).startswith(ADMIN_TOOL_PREFIX)
        }
        keep &= set(card.tools) | set(BASELINE_BOT_TOOLS) | set(owned_mcp_tools)
    elif card.tools:
        keep &= set(card.tools) | {"tool_read", "tool_kill"} | set(owned_mcp_tools)
    overrides = bot_mcp_schemas or {}
    out: list[dict] = []
    for schema in schemas:
        name = schema.get("function", {}).get("name")
        if name not in keep:
            continue
        if name == "bash" and command_level_of(card) == "ask":
            function = dict(schema.get("function") or {})
            desc = function.get("description", "")
            function["description"] = f"{desc}\n\n{BASH_APPROVAL_NOTE}" if desc else BASH_APPROVAL_NOTE
            out.append({**schema, "function": function})
        else:
            out.append(overrides.get(name, schema))
    return out


def _force_compact(
    connect, conversations, model: str, turn_cfg, *, drop_prior: bool = False
) -> dict:
    """Agent-invoked compaction of the current conversation (TURN-CURATE).

    ``LlmSummarizer`` lives under ``thyca.app`` which imports this module,
    so it is imported lazily at call time (mid-turn, all modules loaded).
    """

    from thyca.app.summarizing import LlmSummarizer  # noqa: PLC0415 -- reason: break circular import with app.summarizing

    return compact_with_llm(
        LlmSummarizer(connect),
        conversations,
        model=model,
        pricing=turn_cfg.effective_pricing() or None,
        force=True,
        drop_prior=drop_prior,
    )


def _segment_checkpointed(
    messages,
    context_tokens: int,
    *,
    current_ratio: float = BACKSTOP_RATIO,
) -> bool:
    """True when the agent recorded a fresh checkpoint for the current band.

    A checkpoint written in an earlier lower context band (``stale``) must
    not suppress the pre-compaction memory flush, otherwise post-checkpoint
    work would be lost at compaction. Legacy/unmetered checkpoints without
    token metadata count as fresh only when no later user/assistant turn
    followed them."""
    if context_tokens <= 0:
        return False
    state = checkpoint_state(
        messages,
        context_tokens=context_tokens,
        current_ratio=current_ratio,
    )
    if state == "recorded":
        return True
    if state == "none":
        return False
    start = 0
    for index, message in enumerate(messages):
        if message.role == "system" and (message.content or "").startswith(
            "[compaction: "
        ):
            start = index + 1
    segment = messages[start:]
    latest_has_telemetry = False
    latest_tool_index = -1
    qualifying: dict[str, bool] = {}
    for message in segment:
        if message.role != "assistant" or not message.tool_calls:
            continue
        meta = message.meta or {}
        usage = meta.get("usage")
        has_usage = (
            isinstance(usage, dict)
            and isinstance(usage.get("prompt_tokens"), int)
            and not isinstance(usage.get("prompt_tokens"), bool)
            and usage["prompt_tokens"] > 0
        )
        has_est = (
            isinstance(meta.get("estimate_tokens"), int)
            and not isinstance(meta.get("estimate_tokens"), bool)
            and meta["estimate_tokens"] > 0
        )
        has_telemetry = has_usage or has_est
        for call in message.tool_calls:
            if is_checkpoint_call(call):
                qualifying[call.id] = has_telemetry
    for index, message in enumerate(segment):
        if message.role != "tool":
            continue
        call_id = message.tool_call_id or ""
        if call_id not in qualifying or (message.meta or {}).get("is_error"):
            continue
        latest_has_telemetry = qualifying[call_id]
        latest_tool_index = index
    if latest_tool_index < 0 or latest_has_telemetry:
        return False
    return not any(
        msg.role in ("user", "assistant") for msg in segment[latest_tool_index + 1 :]
    )


@_dataclass
class BotTurnResult:
    """One bot turn's reply plus its aggregated assistant-meta totals.

    The app layer stamps these onto the room transcript row so serve
    trace ``by_bot`` and the FE cost grouping see the internal turn's
    real model/usage/cost/latency instead of an unattributed shell."""

    reply: str
    bot_id: str
    span_id: str
    bot_name: str | None = None
    bot_tint: str | None = None
    model: str | None = None
    usage: dict | None = None
    cost_usd: float | None = None
    latency_ms: int | None = None
    requests: int = 0
    rounds: int = 0
    status: str | None = None
    tool_calls: int = 0
    channel: str | None = None
    window_id: str | None = None
    work_id: str | None = None

    def room_meta(self, *, kind: str, trace_id: str | None,
                  parent_span_id: str | None) -> dict:
        meta: dict = {
            "bot_id": self.bot_id,
            "kind": kind,
            "trace_id": trace_id,
            "span_id": self.span_id,
            "parent_span_id": parent_span_id,
        }
        if self.bot_name:
            meta["bot_name"] = self.bot_name
        if self.bot_tint:
            meta["bot_tint"] = self.bot_tint
        if self.model is not None:
            meta["model"] = self.model
        if self.usage is not None:
            meta["usage"] = self.usage
        if self.cost_usd is not None:
            meta["cost_usd"] = self.cost_usd
        if isinstance(self.requests, int) and self.requests >= 0:
            meta["requests"] = self.requests
        if isinstance(self.tool_calls, int) and self.tool_calls >= 0:
            meta["tool_call_count"] = self.tool_calls
        if isinstance(self.rounds, int) and self.rounds >= 0:
            meta["rounds"] = self.rounds
        if self.status is not None:
            meta["status"] = self.status
        if self.latency_ms is not None:
            meta["latency_ms"] = self.latency_ms
        if self.channel:
            meta["channel"] = self.channel
        if self.window_id:
            meta["window_id"] = self.window_id
        if self.work_id:
            meta["work_id"] = self.work_id
        return meta


def _compaction_markers(messages: list) -> int:
    return sum(
        1
        for message in messages
        if getattr(message, "role", None) == "system"
        and str(getattr(message, "content", None) or "").startswith("[compaction: ")
    )


def _aggregate_turn_meta(messages: list) -> tuple[str | None, dict | None, float | None, int | None, int, int]:
    """Sum model/usage/cost/latency over one turn's assistant rows.

    Also counts real model calls and real tool calls: same row set, minus
    context-stop markers (which made no provider call)."""
    model: str | None = None
    usage: dict | None = None
    cost: float | None = None
    latency: int | None = None
    requests = 0
    tool_calls = 0
    for message in messages:
        if getattr(message, "role", None) != "assistant":
            continue
        meta = getattr(message, "meta", None) or {}
        if is_stop_status(meta):
            continue
        if isinstance(meta.get("model"), str) and meta["model"].strip():
            model = meta["model"].strip()
        raw_usage = meta.get("usage")
        if isinstance(raw_usage, dict):
            if usage is None:
                usage = {}
            for key, value in raw_usage.items():
                if is_countable_number(value):
                    usage[key] = usage.get(key, 0) + value
        if isinstance(meta.get("cost_usd"), (int, float)):
            cost = (cost or 0.0) + float(meta["cost_usd"])
        if isinstance(meta.get("latency_ms"), int) and meta["latency_ms"] >= 0:
            latency = (latency or 0) + meta["latency_ms"]
        requests += 1
        calls = getattr(message, "tool_calls", None) or []
        tool_calls += len(calls)
    return model, usage, cost, latency, requests, tool_calls


def _user_is_present(event: ChannelEvent | None, window: WindowRef | None) -> bool:
    """True for a turn that answers the user in their private chat with one bot."""
    return (
        event is not None
        and event.actor.kind == "user"
        and window is not None
        and window.kind == "dm"
        and event.window_id == window.window_id
    )


def _written_tasks(messages: list) -> set[str]:
    """Ids of the tasks that ``memory_task`` calls among ``messages`` have written."""
    calls = {
        call.id
        for message in messages
        for call in message.tool_calls or []
        if call.name == "memory_task"
    }
    written = set()
    for message in messages:
        if message.role != "tool" or message.tool_call_id not in calls:
            continue
        try:
            written.add(json.loads(message.content or "")["task_id"])
        except (ValueError, TypeError, KeyError):
            continue
    return written


def _aggregate_turn_rounds(messages: list) -> int:
    return sum(
        1
        for message in messages
        if getattr(message, "role", None) == "assistant"
        and (getattr(message, "meta", None) or {}).get("kind") == "llm"
        and not is_stop_status(getattr(message, "meta", None) or {})
    )


class BotRuntime:
    """Per-bot loop factory + internal (bot x room) conversations + bus send."""

    deliverer: Any = None
    memory_flush: Any = None
    memory_searcher: Any = None
    memory_task_catalog: Any = None
    task_mentions: Any = None

    def __init__(
        self,
        thyca_dir: Path,
        registry: BotRegistry,
        bus: Bus,
        status_tracker: AgentStatusTracker | None = None,
    ) -> None:
        self._dir = Path(thyca_dir)
        self._registry = registry
        self._bus = bus
        self._status = status_tracker or AgentStatusTracker()
        self._workspaces = WorkspaceRegistry(self._dir)
        self._reinject_pending: set[tuple[str, str]] = set()

    @property
    def status_tracker(self) -> AgentStatusTracker:
        return self._status

    @property
    def workspaces(self) -> WorkspaceRegistry:
        """Authoritative workspace registry (WS-1): window bindings."""
        return self._workspaces

    def _canonical_store(
        self, bot_id: str, window: WindowRef, conversation_id: str,
        priv_span: str | None = None,
    ) -> CanonicalConversationStore:
        """Canonical journal store for one ``(bot, window)`` turn.

        A private execution keeps the real group window and selects only
        its own span; the visible DM-like window is never journaled."""

        return CanonicalConversationStore(
            self._dir / "bots" / bot_id / "sessions",
            timeline=WorkspaceTimeline(self._dir, bot_id),
            window=window,
            conversation_id=conversation_id,
            priv_span=priv_span,
        )

    def internal_conversation(self, bot_id: str, room_id: str) -> ConversationRuntime:
        """The bot's canonical conversation for one room (created on first use).

        The registry carries the stable conversation id addressing the bot's
        timeline stream; the transcript itself lives in the journal (no
        conversation file is created). Real window metadata binds when the room
        resolves to one. Synthetic rooms receive a private bot view.
        """
        WorkspaceTimeline(self._dir, bot_id)
        binding = self._workspaces.store.ensure_conversation(bot_id, room_id)
        window = self._window_for_room(room_id)
        if window is None:
            window = WindowRef(
                window_id=room_id, channel_id="webui", kind="dm",
                participants=(bot_id,),
            )
        if binding.window != window:
            binding = self._workspaces.store.bind_window(bot_id, window)
        return self._canonical_store(
            bot_id, window, binding.internal_conversation_id).load(
                binding.internal_conversation_id)

    def has_question(self, bot_id: str, room_id: str, asked: _Msg) -> bool:
        """Whether the bot's log of this room holds ``asked`` as its last user row.

        Read-only: a bot without a binding or timeline for this room returns
        False without creating files or bindings."""

        binding = self._workspaces.store.get_binding(bot_id, room_id)
        if binding is None or binding.internal_conversation_id is None:
            return False
        timeline_path = (
            self._dir / "bots" / bot_id / "workspace" / "timeline.jsonl"
        )
        if not timeline_path.is_file():
            return False
        window = self._window_for_room(room_id)
        if window is None:
            window = WindowRef(
                window_id=room_id, channel_id="webui", kind="dm",
                participants=(bot_id,),
            )
        store = self._canonical_store(
            bot_id, window, binding.internal_conversation_id
        )
        messages = store.load(binding.internal_conversation_id).messages
        last_user = next(
            (
                row for row in reversed(messages)
                if row.role == "user" and not is_group_reading(row)
            ),
            None,
        )
        if last_user is None or last_user.content != asked.content:
            return False
        if not last_user.ts or not asked.ts:
            return True
        return parse_ts(last_user.ts) >= parse_ts(asked.ts)

    async def run_bot_turn_detailed(
        self,
        *,
        scope: BotTurnScope,
        card: BotCard,
        room_id: str,
        text: str,
        turn_cfg: Config,
        event_sink: EventSink | None = None,
        trace_id: str | None = None,
        parent_span_id: str | None = None,
        span_id: str | None = None,
        room_text: str = "",
        room_cursor_after: tuple[int, str] | None = None,
        workspace_claimed: bool = False,
        retry: bool = False,
        model_override: str | None = None,
        effort: str | None = None,
        diagnostic_sink=None,
        private_invocation: bool = False,
    ) -> BotTurnResult:
        """Lease-gated entry: one active turn per bot (WS-2).

        ``workspace_claimed=True`` is an internal contract from callers
        that already hold this bot's lease for the current task — it is
        validated against the registry, never trusted blindly."""
        if workspace_claimed:
            if not self._workspaces.holds(card.bot_id):
                raise WorkspaceTurnConflict(
                    f"workspace_claimed without lease: {card.bot_id}"
                )
            self._registry.require(card.bot_id)
        from thyca.app.turn_options import (  # noqa: PLC0415 -- reason: break circular import with app.turn_options
            overlay_turn_cfg,
            resolve_bot_cfg,
        )

        operation_cfg = turn_cfg
        turn_cfg = resolve_bot_cfg(
            operation_cfg, card, model_override=model_override
        )
        turn_cfg = overlay_turn_cfg(turn_cfg, None, effort)

        current = current_memory_view()
        if private_invocation:
            inherited: frozenset[str] = (
                current.denied_origins
                if current is not None
                and isinstance(getattr(current, "denied_origins", None), frozenset)
                else frozenset()
            )
            view = MemoryView(
                window=None,
                bot_id=card.bot_id,
                thyca_dir=self._dir,
                denied_origins=inherited | {room_id},
            )
        elif (
            current is not None
            and current.bot_id == card.bot_id
            and current.window is not None
            and current.window.window_id == room_id
        ):
            view = current
        else:
            view = MemoryView(
                window=self._window_for_room(room_id),
                bot_id=card.bot_id,
                thyca_dir=self._dir,
            )
        if workspace_claimed:
            with bound_memory_view(view):
                return await self._run_bot_turn_detailed(
                    scope=scope, card=card, room_id=room_id, text=text,
                    turn_cfg=turn_cfg, context_cfg=operation_cfg,
                    event_sink=event_sink, trace_id=trace_id,
                    parent_span_id=parent_span_id, span_id=span_id,
                    room_text=room_text,
                    room_cursor_after=room_cursor_after,
                    retry=retry,
                    model_override=model_override,
                    effort=effort,
                    diagnostic_sink=diagnostic_sink,
                    private_invocation=private_invocation,
                )
        async with self._workspaces.lease(card.bot_id):
            self._registry.require(card.bot_id)
            with bound_memory_view(view):
                return await self._run_bot_turn_detailed(
                    scope=scope, card=card, room_id=room_id, text=text,
                    turn_cfg=turn_cfg, context_cfg=operation_cfg,
                    event_sink=event_sink, trace_id=trace_id,
                    parent_span_id=parent_span_id, span_id=span_id,
                    room_text=room_text,
                    room_cursor_after=room_cursor_after,
                    retry=retry,
                    model_override=model_override,
                    effort=effort,
                    diagnostic_sink=diagnostic_sink,
                    private_invocation=private_invocation,
                )

    def _window_for_room(self, room_id: str):
        """WindowRef for a real room conversation; None for synthetic rooms.

        Only a genuinely missing conversation means "synthetic room -> private
        fallback"; corrupt/permission failures propagate rather than
        silently downgrade."""

        try:
            conversation = ConversationStore(self._dir / "sessions").load(room_id)
        except (ConversationNotFound, FileNotFoundError):
            return None
        return WindowRef(
            window_id=conversation.conversation_id,
            channel_id="webui",
            kind="dm" if conversation.dm_bot is not None else "group",
            participants=tuple(conversation.bots) if conversation.bots else ("thyca",),
        )

    async def _run_bot_turn_detailed(
        self,
        *,
        scope: BotTurnScope,
        card: BotCard,
        room_id: str,
        text: str,
        turn_cfg: Config,
        context_cfg: Config,
        event_sink: EventSink | None = None,
        trace_id: str | None = None,
        parent_span_id: str | None = None,
        span_id: str | None = None,
        room_text: str = "",
        room_cursor_after: tuple[int, str] | None = None,
        retry: bool = False,
        model_override: str | None = None,
        effort: str | None = None,
        diagnostic_sink=None,
        private_invocation: bool = False,
    ) -> BotTurnResult:
        """Run one turn of ``card`` in its canonical conversation for ``room_id``.

        ``scope`` is the app's :class:`BotTurnScope` (act/memory/state/zone +
        connect); the conversation store, tool snapshot, hot prompt, model, and
        attribution context are the bot's own. Returns the reply plus the
        internal turn's aggregated assistant meta for room attribution.

        ``room_text`` is the unread public room delta for this turn: it is
        saved as a row of the bot's log, before the message it answers, and
        the registry cursor moves past it as soon as both are saved.
        """
        from thyca.app.toolchain import build_agent_loop  # noqa: PLC0415 -- reason: break circular import with app.toolchain
        from thyca.app.turn_event import current_channel_event  # noqa: PLC0415 -- reason: break circular import with app.turn_event
        from thyca.app.turn_options import (  # noqa: PLC0415 -- reason: break circular import with app.turn_options
            InvalidTurnOption,
            resolve_bot_provider,
        )
        if card.paused:
            raise RegistryError(f"bot is paused: {card.bot_id}")
        own_span = span_id or new_span_id()
        self._status.begin_turn(
            card.bot_id, room_id, trace_id=trace_id, span_id=own_span
        )
        raw_sink = None if private_invocation else event_sink

        def tracked_sink(event, _sink=raw_sink) -> None:
            self._status.observe_event(card.bot_id, own_span, event)
            if _sink is not None:
                _sink(event)

        parent_ctx = current_bot_turn_context()
        if parent_ctx is not None and event_sink is parent_ctx.event_sink:
            has_receiver = parent_ctx.can_ask_approval
        else:
            has_receiver = raw_sink is not None
        _ev_now = current_channel_event()
        can_ask_approval = (
            not private_invocation
            and has_receiver
            and _ev_now is not None
            and _ev_now.actor.kind == "user"
            and (parent_ctx.can_ask_approval if parent_ctx is not None else True)
        )
        try:

            if private_invocation:

                _view0 = current_memory_view()
                _store_window = None
                if (
                    _view0 is not None
                    and _view0.window is not None
                    and _view0.window.window_id == room_id
                    and _view0.window.kind == "group"
                ):
                    _store_window = _view0.window
                else:
                    _store_window = self._window_for_room(room_id)
                if (
                    _store_window is None
                    or _store_window.window_id != room_id
                    or _store_window.kind != "group"
                ):
                    raise WorkspaceTurnConflict(
                        f"private invocation without a group window: {room_id}"
                    )
                WorkspaceTimeline(self._dir, card.bot_id)
                binding = self._workspaces.store.ensure_conversation(
                    card.bot_id, room_id)
                if binding.window is None:
                    self._workspaces.store.bind_window(
                        card.bot_id, _store_window)
                elif (
                    binding.window.window_id != _store_window.window_id
                    or binding.window.kind != _store_window.kind
                    or binding.window.channel_id != _store_window.channel_id
                ):
                    raise WorkspaceTurnConflict(
                        f"ambiguous workspace binding for private turn: {room_id}"
                    )
                conversation_id = binding.internal_conversation_id
                store = self._canonical_store(
                    card.bot_id, _store_window, conversation_id,
                    priv_span=own_span)
                _visible_window = _PrivateWindow(
                    window_id=room_id, channel_id="webui", kind="dm",
                    participants=(card.bot_id,),
                )
                _window = _visible_window
            else:
                _window = None
                _view = current_memory_view()
                if _view is not None:
                    _window = _view.window
                if _window is None:
                    _window = self._window_for_room(room_id)
                if _window is None:

                    _window = WindowRef(
                        window_id=room_id, channel_id="webui", kind="dm",
                        participants=(card.bot_id,),
                    )
                internal = self.internal_conversation(card.bot_id, room_id)
                conversation_id = internal.conversation_id
                store = self._canonical_store(
                    card.bot_id, _window, conversation_id)
                _visible_window = _window
            conversations = ConversationManager(
                limits=turn_cfg.effective_limits(),
                timezone_name=turn_cfg.timeline.timezone,
                store=store,
            )
            conversations.load(conversation_id)
            if private_invocation:
                if room_text or room_cursor_after is not None:
                    raise WorkspaceTurnConflict(
                        "private invocation with group context"
                    )
                if len(conversations.current.messages) != 0:
                    raise WorkspaceTurnConflict(
                        "private projection is not isolated"
                    )
            group_row = group_reading_row(room_text) if room_text else None

            def save_cursor() -> None:
                if room_cursor_after is not None:
                    self.set_room_cursor(card.bot_id, room_id, room_cursor_after)

            if retry:
                if not conversations.truncate_to_last_user(before=group_row):
                    raise InvalidTurnOption("no user")
                save_cursor()
        except asyncio.CancelledError:
            self._status.finish_turn(card.bot_id, own_span, "cancelled")
            raise
        except Exception as exc:
            self._status.finish_turn(
                card.bot_id, own_span, "error", code=type(exc).__name__
            )
            raise


        provider = resolve_bot_provider(turn_cfg, card, effort_override=effort)
        model = turn_cfg.provider.model

        try:
            connect = scope.injected_connect or ConnectFactory.create(provider.api, provider)
            wire_retry_events(connect, tracked_sink, bot_id=card.bot_id)
        except asyncio.CancelledError:
            self._status.finish_turn(card.bot_id, own_span, "cancelled")
            raise
        except Exception as exc:
            self._status.finish_turn(
                card.bot_id, own_span, "error", code=type(exc).__name__
            )
            raise
        owns = scope.injected_connect is None
        mentions = None
        try:
            owned_mcp: frozenset[str] = frozenset()
            foreign_mcp: frozenset[str] = frozenset()
            if scope.mcp_visibility is not None:
                owned_mcp, foreign_mcp = scope.mcp_visibility(card.bot_id)
            bot_schemas = (
                scope.mcp_schemas(card.bot_id)
                if scope.mcp_schemas is not None
                else None
            )
            filtered = filtered_tool_schemas(
                scope.tools,
                card,
                owned_mcp_tools=owned_mcp,
                foreign_mcp_tools=foreign_mcp,
                bot_mcp_schemas=bot_schemas,
            )
            loop = build_agent_loop(
                conversations=conversations,
                connect=connect,
                act=scope.act,
                tools=filtered,
                loop_max=turn_cfg.effective_limits().loopMax,
                model=model,
                pricing=turn_cfg.effective_pricing() or None,
                context_tokens=turn_cfg.effective_limits().contextTokens,
                thyca_dir=self._dir,
            )
            limits = turn_cfg.effective_limits()
            hot = scope.memory.refresh(
                scope.state,
                datetime.now(scope.zone),
                conversation_id=room_id,
                reader=None if card.system or card.bot_id == "thyca" else card.bot_id,
                tail_kb=limits.hotTailKB,
                timezone_name=turn_cfg.timeline.timezone,
                skip_skills=True,
            )
            bot_user_text = (
                self._registry.bot_user_text(card.bot_id)
                if card.memory.read
                else ""
            )

            open_tasks = (
                ()
                if private_invocation
                else derive_open_tasks(
                    list(conversations.current.messages),
                    [e for e in self._pending_relevant(card.bot_id)
                     if not self._bus.is_held(e.span_id)],
                    bot_id=card.bot_id,
                )
            )
            catalog_rows: tuple = ()
            if card.memory.read and not private_invocation:
                try:
                    if self.memory_task_catalog is not None:
                        rows = self.memory_task_catalog(card.bot_id)
                        if inspect.isawaitable(rows):
                            rows = await rows
                        catalog_rows = tuple(rows or ())
                except Exception:
                    catalog_rows = ()
            if (
                self.task_mentions is not None
                and parent_span_id is None
                and not private_invocation
                and _user_is_present(current_channel_event(), _window)
            ):
                mentions = self.task_mentions.take(list(catalog_rows))
                catalog_rows = tuple(mentions.rows)
            reinject_key = (card.bot_id, room_id)
            recall_armed = (
                reinject_key in self._reinject_pending
                and not private_invocation
            )
            bounded: list[str] = []
            if recall_armed and self.memory_searcher is not None and card.memory.read:
                try:
                    lines = self.memory_searcher(text, card.bot_id)
                    if inspect.isawaitable(lines):
                        lines = await lines
                    bounded = [str(line)[:200] for line in list(lines)[:5]]
                except Exception:
                    bounded = []

            _view = current_memory_view()
            if private_invocation:
                _window = _visible_window
            else:
                _window = _view.window if _view is not None else None
            _pf_store = PrivateFollowupStore(self._dir)
            try:
                _active_pf = _pf_store.active(card.bot_id)
            except Exception:
                _active_pf = None
            hot = build_workspace_hot(
                hot,
                thyca_dir=self._dir,
                bot_id=card.bot_id,
                window=_window,
                card=card,
                runtime_tasks=tuple(open_tasks[:20]),
                memory_catalog=catalog_rows,
                memory_task_text="",
                recalled=bounded,
                bot_user=bot_user_text,
                skills=self._registry.skill_index_text(card.bot_id),
                team=self._registry.team_index_text(),
                pending_followup=_active_pf,
                mcp_status=scope.mcp_status,
            )
            hot = _replace(
                hot,
                tool_names=(
                    frozenset(
                        schema.get("function", {}).get("name") for schema in filtered
                    )
                    if filtered is not None
                    else None
                ),
            )
            if private_invocation:
                wire_text = text
            else:
                wire_text = text if retry else self._prepend_mailbox(card.bot_id, room_id, text)
            markers_before = _compaction_markers(conversations.current.messages)
            will_compact = False
            if self.memory_flush is not None:
                try:

                    history = list(conversations.current.messages)
                    context_tokens = turn_cfg.effective_limits().contextTokens
                    pending_rows = [_Msg(role="user", content=wire_text)]
                    if group_row is not None and not retry:
                        pending_rows.append(group_row)
                    pending = estimate_wire_tokens(pending_rows)
                    calibration = calibration_factor(history, model=model)
                    _, _tools_tokens = overhead_tokens(tool_schemas=filtered)
                    _hot_tokens, _ = overhead_tokens(
                        WorkspaceContextBuilder.with_context_budget(
                            hot,
                            messages=history,
                            context_tokens=context_tokens,
                            pending_tokens=pending,
                            calibration=calibration,
                            tools_tokens=_tools_tokens,
                            tool_names=None if filtered is None else {
                                schema.get("function", {}).get("name") for schema in filtered
                            },
                            prompts=PromptManager(self._dir),
                        ),
                        thyca_dir=self._dir,
                    )
                    plan = conversations.compactor.plan(
                        history,
                        context_tokens,
                        hot_tokens=_hot_tokens,
                        tools_tokens=_tools_tokens,
                        pending_user_tokens=pending,
                        calibration=calibration,
                        body_chars=SUMMARY_MAX_CHARS,
                    )
                    will_compact = plan is not None
                except Exception:
                    will_compact = False
                if will_compact and not _segment_checkpointed(
                    list(conversations.current.messages),
                    turn_cfg.effective_limits().contextTokens,
                ):
                    try:
                        flush_kwargs = {}
                        try:
                            params = inspect.signature(
                                self.memory_flush).parameters
                            if "room_id" in params or any(
                                p.kind is inspect.Parameter.VAR_KEYWORD
                                for p in params.values()
                            ):
                                flush_kwargs["room_id"] = room_id
                        except (TypeError, ValueError):
                            pass
                        flushed = self.memory_flush(
                            card.bot_id, list(conversations.current.messages),
                            turn_cfg, **flush_kwargs
                        )
                        if inspect.isawaitable(flushed):
                            await flushed
                    except Exception:
                        pass
            allowed = None
            if not card.system or card.tools:
                allowed = frozenset(
                    schema.get("function", {}).get("name")
                    for schema in (filtered or [])
                )
            bot_token = bind_bot_id(card.bot_id)
            chat_token = bind_chat_conversation(room_id)
            private_token = bind_private_span(own_span if private_invocation else None)
            hidden_token = bind_hidden_tools(denied_tools(card) | foreign_mcp)
            allowed_token = bind_allowed_tools(allowed)
            ctx_token = bind_bot_turn_context(
                BotTurnContext(
                    sender_id=card.bot_id,
                    room_id=room_id,
                    trace_id=trace_id,
                    span_id=own_span,
                    parent_span_id=parent_span_id,
                    scope=scope,
                    turn_cfg=context_cfg,
                    model_override=model_override,
                    effort_override=effort,
                    event_sink=tracked_sink,
                    thyca_dir=self._dir,
                    window=_window,
                    pending_private_id=(
                        _active_pf.pending_id if _active_pf is not None else None
                    ),
                    compact=lambda *, drop_prior=False: _force_compact(
                        connect, conversations, model, turn_cfg, drop_prior=drop_prior
                    ),
                    can_ask_approval=can_ask_approval,
                    bash_level=command_level_of(card),
                    approval_status_tracker=self._status,
                )
            )
            try:
                _ev = None
                try:
                    _ev = current_channel_event()
                except Exception:
                    pass
                _bot_ctx = {
                    "bot_id": card.bot_id,
                    "trace_id": trace_id,
                    "parent_span_id": parent_span_id,
                    "span_id": own_span,
                }
                if _window is not None:
                    _bot_ctx["channel"] = getattr(
                        _window, "channel_id", None) or "webui"
                    _bot_ctx["window_id"] = getattr(
                        _window, "window_id", None) or room_id
                    if (
                        _ev is not None
                        and getattr(_ev, "window_id", None)
                        == _bot_ctx["window_id"]
                    ):
                        _wr = getattr(_ev, "work_ref", None)
                        if isinstance(_wr, str) and WORK_REF_RE.fullmatch(
                            _wr
                        ):
                            _bot_ctx["work_id"] = _wr
                on_hot_ready = None
                if diagnostic_sink is not None:

                    def on_hot_ready(final_hot) -> None:
                        diagnostic_sink({
                            "conversation_id": room_id,
                            "model": model,
                            "provider": turn_cfg.provider_id_for(model),
                            "base_url": turn_cfg.effective_provider_for(model).baseUrl,
                            "system": PromptManager(self._dir).build(final_hot),
                            "live": PromptManager(self._dir).live_section(final_hot),
                            "tools": list(filtered or []),
                        })

                reply = await loop.run(
                    wire_text,
                    hot=hot,
                    event_sink=tracked_sink,
                    bot_ctx=_bot_ctx,
                    persisted_user_msg=text,
                    persist_user=not retry,
                    on_hot_ready=on_hot_ready,
                    group_row=None if retry else group_row,
                    on_saved=save_cursor,
                )
                new_messages = [
                    message
                    for message in conversations.current.messages
                    if (getattr(message, "meta", None) or {}).get("span_id") == own_span
                ]
                if recall_armed:
                    self._reinject_pending.discard(reinject_key)
                if (will_compact or _compaction_markers(
                    conversations.current.messages
                ) > markers_before) and not private_invocation:
                    self._reinject_pending.add(reinject_key)
                agg_model, agg_usage, agg_cost, agg_latency, agg_requests, agg_tool_calls = _aggregate_turn_meta(new_messages)
                agg_rounds = _aggregate_turn_rounds(new_messages)
                agg_status = next(
                    (
                        status
                        for status in ("context_limit", "loop_limit")
                        if any(
                            (getattr(message, "meta", None) or {}).get("status") == status
                            for message in new_messages
                        )
                    ),
                    None,
                )
                if mentions is not None:
                    if agg_status is None and reply:
                        mentions.answered(_written_tasks(new_messages))
                    else:
                        mentions.failed()
                self._status.finish_turn(card.bot_id, own_span, "done")
                _res_channel = getattr(
                    _window, "channel_id", None) or "webui" if _window else None
                _res_window = getattr(
                    _window, "window_id", None) if _window else None
                _res_work = None
                if (
                    _ev is not None
                    and getattr(_ev, "window_id", None) == _res_window
                ):
                    _wr = getattr(_ev, "work_ref", None)
                    if isinstance(_wr, str) and WORK_REF_RE.fullmatch(_wr):
                        _res_work = _wr
                return BotTurnResult(
                    reply=reply,
                    bot_id=card.bot_id,
                    span_id=own_span,
                    bot_name=card.name,
                    bot_tint=card.tint,
                    model=agg_model,
                    usage=agg_usage,
                    cost_usd=agg_cost,
                    latency_ms=agg_latency,
                    requests=agg_requests,
                    tool_calls=agg_tool_calls,
                    rounds=agg_rounds,
                    status=agg_status,
                    channel=_res_channel,
                    window_id=_res_window,
                    work_id=_res_work,
                )
            except asyncio.CancelledError:
                self._status.finish_turn(card.bot_id, own_span, "cancelled")
                raise
            except Exception as exc:
                try:
                    if isinstance(exc, KeyAddressError):
                        error_args = ("key_address_changed", str(exc))
                    elif isinstance(exc, LLMError):
                        error_args = ("llm_error", str(exc))
                    else:
                        error_args = ("chat_unavailable", "chat unavailable")
                    conversations.mark_turn_error(*error_args)
                except Exception:
                    pass
                self._status.finish_turn(
                    card.bot_id, own_span, "error", code=type(exc).__name__
                )
                raise
            finally:
                if scope.command_approvals is not None:
                    scope.command_approvals.cancel_for_span(own_span)
                reset_bot_turn_context(ctx_token)
                reset_allowed_tools(allowed_token)
                reset_hidden_tools(hidden_token)
                reset_private_span(private_token)
                reset_chat_conversation(chat_token)
                reset_bot_id(bot_token)
        except asyncio.CancelledError:
            self._status.finish_turn(card.bot_id, own_span, "cancelled")
            if mentions is not None:
                mentions.failed()
            raise
        except Exception as exc:
            self._status.finish_turn(
                card.bot_id, own_span, "error", code=type(exc).__name__
            )
            if mentions is not None:
                mentions.failed()
            raise
        finally:
            if owns:
                close = getattr(connect, "aclose", None)
                if close is not None:
                    await close()

    def send(
        self,
        *,
        sender: str,
        recipient: str,
        kind: str,
        conversation_id: str,
        payload: str,
        trace_id: str | None = None,
        parent_span_id: str | None = None,
        refs: tuple[str, ...] | list[str] = (),
        private_chain: bool = False,
    ):
        """Send one A2A envelope (hop-limited by the bus)."""
        self._bus.register(recipient)
        return self._bus.send(
            sender=sender,
            recipient=recipient,
            kind=kind,
            conversation_id=conversation_id,
            payload=payload,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            refs=refs,
            private_chain=private_chain,
        )

    def fetch_artifact(self, span_id: str, caller: str | None = None) -> str | None:
        """Full body of an excerpted envelope, or None (CBE-3).

        With a ``caller`` (the bot_fetch path), the body is returned
        only when the caller is the envelope's sender or recipient;
        without one this is the raw internal lookup."""
        if caller is None:
            return self._bus.artifacts.get(span_id)
        return self._bus.artifacts.get_for(span_id, caller)

    def artifact_parties(self, span_id: str) -> tuple[str | None, str | None] | None:
        """(sender, recipient) recorded for an artifact, or None."""
        return self._bus.artifacts.parties(span_id)

    async def deliver(
        self, envelope: Envelope, on_start: Callable[[], None] | None = None
    ) -> str | None:
        """Run the recipient's turn for a just-sent envelope, if wired.

        ChatApp installs ``deliverer``; it runs the recipient bot's own
        AgentLoop turn (bounded by the bus hop limit already applied at
        send), records its attributed rows in the room transcript, and
        returns the reply for the sender's tool result. ``on_start`` runs
        once the recipient's lease is taken. Without a deliverer (direct
        unit-level calls) the envelope stays queued and this returns
        None."""
        if self.deliverer is None:
            return None
        ctx = current_bot_turn_context()
        if ctx is None:
            return None
        return await self.deliverer(envelope, ctx, on_start=on_start)

    def _prepend_mailbox(self, bot_id: str, room_id: str, text: str) -> str:
        """Prepend drained A2A envelopes so delegation is never a dead letter.

        A bot's turn starts by reading its mailbox; queued ``delegate`` /
        ``message`` envelopes arrive as context above the user's text."""

        view = current_memory_view()
        if view is None:
            pending = self._bus.drain(bot_id)
        else:
            pending = self._bus.drain_matching(
                bot_id,
                lambda env: (
                    not getattr(env, "private_chain", False)
                    and view.can_read_origin(env.conversation_id)
                ),
            )
        return self._mailbox_text(pending, room_id, text)

    @staticmethod
    def _mailbox_text(pending: list[Envelope], room_id: str, text: str) -> str:
        """Render queued envelopes above the turn text (pure).

        Shared by delivery (drained envelopes) and the flush pre-check
        (a pending snapshot), so the size the runtime predicts is the
        size the loop actually assembles. Refs are clipped here too —
        at most ``MAX_REFS`` entries of ``MAX_REF_CHARS`` chars, aligned
        with the room transcript row's cap — so a hand-built envelope
        that bypassed ``Bus.send`` cannot flood the prompt either."""
        if not pending:
            return text
        lines = [f"[A2A mailbox: {len(pending)} queued message(s)]"]
        for envelope in pending:
            if envelope.conversation_id != room_id:
                lines.append(
                    f"- ({envelope.kind} from {envelope.sender}, "
                    f"another room {envelope.conversation_id}, trace {envelope.trace_id}):"
                )
            else:
                lines.append(
                    f"- ({envelope.kind} from {envelope.sender}, "
                    f"trace {envelope.trace_id}):"
                )
            lines.append(envelope.payload)
            if envelope.refs:
                clipped = ", ".join(
                    ref[:MAX_REF_CHARS] for ref in envelope.refs[:MAX_REFS]
                )
                lines.append(f"  refs: {clipped}")
            if envelope.truncated:
                lines.append(
                    f"  [truncated: full body via bot_fetch "
                    f"span_id={envelope.span_id}]"
                )
        return "\n".join(lines) + "\n\n" + text

    def _pending_relevant(self, bot_id: str) -> list[Envelope]:
        """Queued envelopes to or from ``bot_id`` (task-view input)."""

        view = current_memory_view()

        def readable(envelope) -> bool:
            if getattr(envelope, "private_chain", False):
                return False
            return view is None or view.can_read_origin(envelope.conversation_id)

        relevant = [
            e for e in self._bus.pending_for(bot_id) if readable(e)]
        for doc in self._registry.list():
            if not doc.ok or doc.card is None or doc.card.bot_id == bot_id:
                continue
            relevant.extend(
                envelope
                for envelope in self._bus.pending_for(doc.card.bot_id)
                if envelope.sender == bot_id and readable(envelope)
            )
        return relevant

    def room_cursor(self, bot_id: str, room_id: str) -> tuple[int, str] | None:
        """This bot's room-context cursor from the registry binding.

        Read-only: never creates a binding just to read a cursor."""
        try:
            binding = self._workspaces.store.get_binding(bot_id, room_id)
        except Exception:
            return None
        return binding.cursor if binding is not None else None

    def set_room_cursor(self, bot_id: str, room_id: str,
                        cursor: tuple[int, str] | None) -> None:
        """Persist a room-context cursor on the registry binding.

        A None cursor writes nothing; an unknown window writes nothing
        (callers only persist after the binding exists)."""
        try:
            self._workspaces.store.set_cursor(bot_id, room_id, cursor)
        except Exception:
            pass

    def zone(self) -> ZoneInfo:

        try:
            return ZoneInfo(DEFAULT_TIMELINE_TIMEZONE)
        except Exception:
            return ZoneInfo("UTC")

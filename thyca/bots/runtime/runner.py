"""Bot runtime: one shared AgentLoop architecture, configured per card.

Every bot turn is an instance of the existing ``build_agent_loop`` wiring
(master §1: no new loop engine), with model/tools/snapshot taken from the
bot's Agent Card. Each bot keeps one internal conversation per room (plan B);
continuity lives in the bot's memory/skills, not in a lifelong transcript.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any
from zoneinfo import ZoneInfo

from thyca.agents.events import EventSink, wire_retry_events
from thyca.bots.bus import MAX_REF_CHARS, MAX_REFS, Bus, Envelope, new_span_id
from thyca.bots.card import BotCard
from thyca.bots.command_approval import command_level_of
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
from thyca.bots.registry import BotRegistry, RegistryError
from thyca.bots.status import AgentStatusTracker
from thyca.bots.timeline import CanonicalConversationStore, WorkspaceTimeline
from thyca.bots.workspace import WorkspaceRegistry, WorkspaceTurnConflict
from thyca.configs import DEFAULT_TIMELINE_TIMEZONE, Config, ProviderKeyError
from thyca.conversations.runtime.errors import ConversationNotFound
from thyca.conversations.runtime.store import ConversationStore
from thyca.conversations.runtime.wire import is_group_reading
from thyca.core.channel import WORK_REF_RE, WindowRef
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

from .conversation import open_turn_conversation
from .flush import _force_compact, maybe_memory_flush
from .prompt import build_turn_prompt
from .result import (
    BotTurnResult,
    _aggregate_turn_meta,
    _aggregate_turn_rounds,
    _compaction_markers,
    _written_tasks,
)
from .tools import denied_tools, filtered_tool_schemas

if TYPE_CHECKING:
    from thyca.bots.timeline import CanonicalConversationStore
    from thyca.conversations.runtime import ConversationRuntime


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
        from thyca.app.turns.options import (  # noqa: PLC0415 -- reason: break circular import with app.turns.options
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
        from thyca.app.turns.event import current_channel_event  # noqa: PLC0415 -- reason: break circular import with app.turns.event
        from thyca.app.turns.options import (  # noqa: PLC0415 -- reason: break circular import with app.turns.options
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
        turn_event = current_channel_event()
        can_ask_approval = (
            raw_sink is not None
            and scope.command_approvals is not None
            and turn_event is not None
            and turn_event.actor.kind == "user"
            and (parent_ctx is None or parent_ctx.can_ask_approval)
        )
        try:
            conversations, group_row, save_cursor, _window, _visible_window = (
                open_turn_conversation(
                    self,
                    card=card,
                    room_id=room_id,
                    turn_cfg=turn_cfg,
                    own_span=own_span,
                    room_text=room_text,
                    room_cursor_after=room_cursor_after,
                    retry=retry,
                    private_invocation=private_invocation,
                )
            )
        except asyncio.CancelledError:
            self._status.finish_turn(card.bot_id, own_span, "cancelled")
            raise
        except Exception as exc:
            self._status.finish_turn(
                card.bot_id, own_span, "error", code=type(exc).__name__
            )
            raise

        model = turn_cfg.provider.model
        try:
            provider = resolve_bot_provider(turn_cfg, card, effort_override=effort)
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

        def set_mentions(value) -> None:
            nonlocal mentions
            mentions = value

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
            hot, _window, _active_pf, recall_armed, reinject_key = await build_turn_prompt(
                self,
                scope=scope,
                card=card,
                room_id=room_id,
                text=text,
                turn_cfg=turn_cfg,
                conversations=conversations,
                filtered=filtered,
                parent_span_id=parent_span_id,
                private_invocation=private_invocation,
                _window=_window,
                _visible_window=_visible_window,
                set_mentions=set_mentions,
            )
            if private_invocation:
                wire_text = text
            else:
                wire_text = text if retry else self._prepend_mailbox(card.bot_id, room_id, text)
            markers_before = _compaction_markers(conversations.current.messages)
            will_compact = await maybe_memory_flush(
                self,
                conversations=conversations,
                turn_cfg=turn_cfg,
                card=card,
                room_id=room_id,
                wire_text=wire_text,
                group_row=group_row,
                retry=retry,
                model=model,
                filtered=filtered,
                hot=hot,
            )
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
                    if isinstance(exc, ProviderKeyError):
                        error_args = (exc.code, str(exc))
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

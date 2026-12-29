"""One bot turn in a room: unread room context, user row, reply, and cleanup."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from thyca.agents.events import EventSink
from thyca.app.turns.event import current_channel_event
from thyca.app.turns.options import (
    InvalidTurnOption,
    note_turn_route,
    resolve_bot_cfg,
    resolve_bot_provider,
)
from thyca.bots.bus import new_span_id, new_trace_id
from thyca.bots.context import BotTurnScope
from thyca.bots.room_context import fingerprint as _fp
from thyca.bots.room_context import public_room_messages as _prm
from thyca.bots.room_context import room_delta
from thyca.bots.runtime import BotRuntime
from thyca.configs import Config, ProviderKeyError
from thyca.conversations.runtime import ConversationManager
from thyca.core.channel import WORK_REF_RE
from thyca.core.protocol import Message
from thyca.llms.llm_base import LLMError
from thyca.llms.llm_factory import ConnectFactory


@dataclass
class BotTurnDeps:
    """Concrete collaborators for :class:`BotTurnService`."""

    bots: Any
    runtime: BotRuntime
    conversations: Any
    injected_connect: Any
    room_dm_owner: Callable[[str], str | None]
    act: Any
    tools_fn: Callable[[], Any]
    state: Any
    memory: Any
    zone_fn: Callable[[], Any]
    mcp_status_fn: Callable[[], Any]
    mcp_visibility: Callable[[str], tuple[frozenset[str], frozenset[str]]]
    mcp_schemas: Callable[[str], dict[str, dict]]
    command_approvals: Any
    consume_dm_pending: Callable[..., None]
    record_bus_events: Callable[[ConversationManager, str], None]
    detail: Callable[..., dict]


class BotTurnService:
    """Runs one bot turn and records it into the room transcript."""

    def __init__(self, deps: BotTurnDeps) -> None:
        self._deps = deps

    def room_cursor(self, bot_id: str, room_id: str) -> tuple[int, str] | None:
        """This bot's room-context cursor (truth lives in the registry)."""
        try:
            return self._deps.runtime.room_cursor(bot_id, room_id)
        except Exception:
            return None

    def room_delta_for(self, bot_id: str, room_id: str,
                       room_messages: list) -> tuple[str, tuple[int, str] | None]:
        """Unread public room text + next cursor for one bot (phase 2A)."""

        return room_delta(room_messages, bot_id, self.room_cursor(bot_id, room_id))

    async def run_bot_turn(
        self,
        conversation_id: str,
        text: str,
        event_sink: EventSink | None = None,
        *,
        turn_cfg: Config,
        effort: str | None,
        retry: bool,
        bot_id: str,
        model_override: str | None = None,
        diagnostic_sink: Callable[[dict], None] | None = None,
    ) -> dict:
        """Run one bot turn and record it into the room transcript.

        The bot thinks in its private (bot x room) conversation; the room only
        ever gains rows written here by the app layer (user row + the
        bot's reply + fresh bus events), each stamped with
        ``bot_id/kind/trace_id`` (contract §6/BE-6)."""
        deps = self._deps
        card = deps.bots.require(bot_id)
        operation_cfg = turn_cfg
        turn_cfg = resolve_bot_cfg(
            operation_cfg, card, model_override=model_override
        )
        conversations = ConversationManager(
            limits=turn_cfg.effective_limits(),
            timezone_name=turn_cfg.timeline.timezone,
            store=deps.conversations.store,
        )
        conversations.load(conversation_id)
        room_row_exists = retry and conversations.truncate_to_last_user(actor=bot_id)
        if retry and not room_row_exists:
            raise InvalidTurnOption("no user")
        prior = list(conversations.current.messages)
        asked = None
        asked_index = None
        log_has_question = False
        if retry:
            asked_index = next(
                (
                    index for index in range(len(prior) - 1, -1, -1)
                    if prior[index].role == "user"
                ),
                None,
            )
            if asked_index is not None:
                asked = prior[asked_index]
                log_has_question = deps.runtime.has_question(
                    bot_id, conversation_id, asked
                )
        new_turn = not retry or (
            room_row_exists and asked is not None and not log_has_question
        )
        runtime_text = (
            asked.content
            if (retry and new_turn and asked is not None)
            else text
        )
        provider = resolve_bot_provider(turn_cfg, card, effort_override=effort)
        connect = deps.injected_connect or ConnectFactory.create(
            provider.api, provider
        )
        owns = deps.injected_connect is None
        room_context, room_cursor, room_after = "", None, None
        current_msg = None
        is_dm = deps.room_dm_owner(conversation_id) is not None
        if new_turn and not room_row_exists:

            _ev = current_channel_event()
            _row_meta = None
            if _ev is not None:
                _row_meta = {
                    "event_id": _ev.event_id,
                    "channel_id": _ev.channel_id,
                    "window_id": _ev.window_id,
                    "actor_kind": _ev.actor.kind,
                }
                _wr = getattr(_ev, "work_ref", None)
                if isinstance(_wr, str) and WORK_REF_RE.fullmatch(_wr):
                    _row_meta["work_id"] = _wr
            current_msg = Message(
                role="user", content=text,
                meta=_row_meta or None)
        if not is_dm:
            try:

                if new_turn and retry and asked_index is not None:
                    delta_prior = prior[:asked_index]
                    current_row = asked
                else:
                    delta_prior = prior
                    current_row = current_msg
                room_context, room_cursor = self.room_delta_for(
                    bot_id, conversation_id, delta_prior)
                if (
                    current_row is not None
                    and current_row.content
                    and current_row.content.strip()
                ):
                    room_after = (
                        len(_prm(delta_prior, bot_id)) + 1,
                        _fp({"ts": current_row.ts, "speaker": "user",
                             "content": current_row.content}),
                    )
                else:
                    room_after = room_cursor
            except Exception:
                room_context, room_cursor, room_after = "", None, None
        try:
            scope = BotTurnScope(
                store=deps.conversations.store,
                act=deps.act,
                tools=deps.tools_fn(),
                memory=deps.memory,
                state=deps.state,
                zone=deps.zone_fn(),
                injected_connect=connect,
                mcp_status=deps.mcp_status_fn(),
                mcp_visibility=deps.mcp_visibility,
                mcp_schemas=deps.mcp_schemas,
                command_approvals=deps.command_approvals,
            )
            trace_id = new_trace_id()
            span_id = new_span_id()
            if new_turn and not room_row_exists:
                early_room = ConversationManager(
                    limits=turn_cfg.effective_limits(),
                    timezone_name=turn_cfg.timeline.timezone,
                    store=deps.conversations.store,
                )
                early_room.load(conversation_id)
                early_room.append(
                    current_msg
                    if current_msg is not None
                    else Message(role="user", content=text),
                    actor=bot_id,
                )
                deps.consume_dm_pending(
                    bot_id, conversation_id, room=early_room)
            try:
                result = await deps.runtime.run_bot_turn_detailed(
                    scope=scope,
                    card=card,
                    room_id=conversation_id,
                    text=runtime_text,
                    turn_cfg=operation_cfg,
                    event_sink=event_sink,
                    trace_id=trace_id,
                    span_id=span_id,
                    room_text=room_context,
                    room_cursor_after=room_after,
                    workspace_claimed=True,
                    retry=retry and not new_turn,
                    model_override=model_override,
                    effort=effort,
                    diagnostic_sink=diagnostic_sink,
                )
                reply = result.reply
            except asyncio.CancelledError:
                raise
            except ProviderKeyError as exc:
                note_turn_route(exc, turn_cfg)
                try:
                    conversations.load(conversation_id)
                    conversations.mark_turn_error(exc.code, str(exc), actor=bot_id)
                except Exception:
                    pass
                raise
            except LLMError as exc:
                note_turn_route(exc, turn_cfg)
                try:
                    conversations.load(conversation_id)
                    conversations.mark_turn_error("llm_error", str(exc), actor=bot_id)
                except Exception:
                    pass
                raise
            except Exception as exc:
                note_turn_route(exc, turn_cfg)
                try:
                    conversations.load(conversation_id)
                    conversations.mark_turn_error("chat_unavailable", "chat unavailable", actor=bot_id)
                except Exception:
                    pass
                raise
            room = ConversationManager(
                limits=turn_cfg.effective_limits(),
                timezone_name=turn_cfg.timeline.timezone,
                store=deps.conversations.store,
            )
            room.load(conversation_id)
            deps.record_bus_events(room, conversation_id)
            room.append(
                Message(
                    role="assistant",
                    content=reply,
                    meta=result.room_meta(
                        kind="message", trace_id=trace_id, parent_span_id=None
                    ),
                ),
                actor=bot_id,
            )
            landed = deps.detail(room.current, turn_cfg, running=False)
            return {**landed, "reply": reply}
        finally:
            if owns:
                close = getattr(connect, "aclose", None)
                if close is not None:
                    await close()

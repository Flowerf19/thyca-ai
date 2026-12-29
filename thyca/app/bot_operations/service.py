"""Bot read-model/operations service: canonical-workspace reads + metering.

The queries behind the operations/trace surfaces — execution-row reads,
per-participant operations payloads, canonical projections, hot/tool
overhead estimates, context composition, and the conversation detail payload.
Pure orchestration over injected collaborators; owns no turns, conversations,
or bus writes. ChatApp keeps thin delegating wrappers with identical
signatures so serve/ and internal callers are untouched.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from zoneinfo import ZoneInfo

from thyca.app.turns.options import (
    overlay_turn_cfg,
    resolve_bot_cfg,
    resolve_bot_provider,
)
from thyca.bots.private_followups import PrivateFollowupStore
from thyca.bots.registry import RegistryError
from thyca.bots.runtime import filtered_tool_schemas
from thyca.bots.scheduler import CronError, next_run
from thyca.bots.tasks import OpenTask, derive_open_tasks
from thyca.bots.timeline import CanonicalConversationStore, TraceExecutionError, WorkspaceTimeline
from thyca.bots.usage import usage_for_window
from thyca.bots.work_items import WorkItem, project_work_items
from thyca.bots.workspace_context import build_workspace_hot, overhead_tokens
from thyca.conversations.runtime import (
    ConversationNotFound,
    ConversationRuntime,
    calibration_factor,
    context_usage,
)
from thyca.conversations.runtime.wire import conversation_detail, turn_slices
from thyca.core.protocol import Message
from thyca.llms.pricing import pricing_for
from thyca.memories.visibility import MemoryView, bound_memory_view

if TYPE_CHECKING:
    from thyca.app.webui_channel import WindowRef
    from thyca.bots.card import BotCard
    from thyca.bots.registry import BotRegistry
    from thyca.configs import Config
    from thyca.conversations.runtime import ConversationManager
    from thyca.memories.active import ActiveMemory, ActiveState
    from thyca.serve.turn_state import TurnState

WORK_SAVED_LIMIT = 50
WORK_CLOSED_LIMIT = 10


@dataclass
class BotOperationsDeps:
    """Concrete collaborators for :class:`BotOperationsService`.

    Values are captured once (ChatApp never rebinds them) except
    ``tools_fn``, which must read the live tool schema snapshot:
    ChatApp rebuilds ``self._tools`` on MCP hot-reload.
    """

    root: Path
    conversations: ConversationManager
    window_for: Callable[[ConversationRuntime], WindowRef]
    bots: BotRegistry
    memory: ActiveMemory
    state: ActiveState
    tools_fn: Callable[[], list]
    workspaces_store: Any
    current_cfg: Callable[[], Config]
    memory_task_rows: Callable[[str], list]
    owned_tasks: Callable[[str, str, int], list]
    resolve_responder: Callable[..., str]
    pending_relevant: Callable[[str], list]
    turns: TurnState
    agent_status: Any
    skills_root: Path
    mcp_visibility: Callable[[str], tuple[frozenset[str], frozenset[str]]] | None = None


def _is_closed(item: WorkItem) -> bool:
    """Only a saved task can be closed; the status of a live unit is free text."""
    return item.memory_row is not None and item.status != "open"


def _work_row(item: WorkItem) -> dict:
    saved = item.memory_row or {}
    return {
        "memory_id": item.latest_memory_id,
        "title": item.title or "",
        "summary": saved.get("summary", ""),
        "status": item.status,
        "last_day": saved.get("last_day"),
        "due": saved.get("due"),
        "remind_at": saved.get("remind_at"),
        "waiting_on": item.waiting_on,
        "live": item.runtime_task is not None and not _is_closed(item),
    }


def _schedule_row(card: BotCard) -> dict | None:
    if card.schedule is None:
        return None
    try:
        moment = None if card.paused else next_run(
            card.schedule,
            datetime.now(),  # noqa: DTZ005 -- reason: cron fields are local wall-clock time
        )
    except CronError:
        moment = None
    return {
        "cron": card.schedule,
        "next_run": (
            None if moment is None
            else moment.astimezone().isoformat(timespec="minutes")
        ),
    }


class BotOperationsService:
    """Read-model queries over canonical bot workspaces (see module doc)."""

    def __init__(self, deps: BotOperationsDeps) -> None:
        self._deps = deps

    def room_tasks(self, conversation_id: str, bot_id: str) -> dict:
        """Open/waiting runtime tasks plus live calls for one participant.

        ``tasks`` are the runtime units from
        :func:`thyca.bots.tasks.derive_open_tasks` over the bot's CURRENT
        projected view of this exact window (its canonical journal
        projection, which survives room compaction and carries in-flight
        rows): task_open/delegate opens, pending envelopes owed in this
        window, minus completion records. Completed work and the
        saved-memory task catalog never appear here. When the bot never
        ran in this window there is genuinely nothing to project, so only
        queued envelopes can owe it work; an unreadable journal for a
        bound bot is unavailable, never empty. Room rows are the shared
        aggregate read model (all senders/recipients) and are never
        used, so another bot's work or private rows cannot leak in.
        ``calls`` are the ephemeral in-memory tool/skill invocations for
        the collapsed preview/+N list only — merely starting a tool never
        creates a task row. Read-only: no bindings created, no migration.
        Membership and room existence follow the operations route
        conventions (RegistryError/ConversationNotFound)."""
        room = self._deps.conversations.store.load(conversation_id)
        window = self._deps.window_for(room)
        if bot_id not in window.participants:
            raise RegistryError("bot is not a participant in this room")
        self._deps.bots.require(bot_id)
        payload = self._deps.agent_status.room_tasks(bot_id, conversation_id)
        payload["tasks"] = [
            {"title": unit.task, "status": unit.status,
             "waiting_on": unit.waiting_on}
            for unit in self._room_task_units(window, room, bot_id)
        ]
        return payload

    def bot_work(self, bot_id: str) -> dict:
        """One bot's open work, schedule, and latest closed tasks.

        Open work: live units, then saved tasks with the nearest due date or
        reminder, then the rest by last day.

        Saved tasks are those the bot itself owns, not all it may read;
        live units are those of its own private chat, none before that
        chat exists. A live unit linked to a closed saved task counts as
        that closed task. Read-only: no chat, binding, or timeline is
        created."""
        card = self._deps.bots.require(bot_id)
        try:
            room = self._deps.conversations.store.load(bot_id)
        except ConversationNotFound:
            units: list[OpenTask] = []
        else:
            units = self._room_task_units(self._deps.window_for(room), room, bot_id)
        saved = [
            row for status in ("open", "done", "cancelled")
            for row in self._deps.owned_tasks(bot_id, status, WORK_SAVED_LIMIT)
        ]
        items = project_work_items(units, saved, owner_bot=bot_id)
        open_items = [item for item in items if not _is_closed(item)]
        open_items.sort(key=lambda item: item.runtime_task is None)
        closed_items = [item for item in items if _is_closed(item)]
        closed_items.sort(key=lambda item: item.memory_row["last_day"], reverse=True)
        return {
            "bot_id": bot_id,
            "schedule": _schedule_row(card),
            "open": [_work_row(item) for item in open_items],
            "closed": [_work_row(item) for item in closed_items[:WORK_CLOSED_LIMIT]],
        }

    def _room_task_units(self, window, room, bot_id: str) -> list[OpenTask]:
        """Open tasks for exactly one bot+window."""

        binding = self._deps.workspaces_store.get_binding(bot_id, room.conversation_id)
        if binding is None or binding.internal_conversation_id is None:
            messages: list = []
        else:
            timeline = WorkspaceTimeline(self._deps.root, bot_id, create=False)
            store = CanonicalConversationStore(
                self._deps.root / "bots" / bot_id / "sessions",
                timeline=timeline, window=window,
                conversation_id=binding.internal_conversation_id)
            messages = list(store.load(binding.internal_conversation_id).messages)
        pending = [
            envelope for envelope in self._deps.pending_relevant(bot_id)
            if getattr(envelope, "conversation_id", None) == room.conversation_id
        ]
        return derive_open_tasks(messages, pending, bot_id=bot_id)

    def trace_execution_messages(
        self, conversation_id: str, bot_id: str, span_id: str
    ) -> list[Message]:
        """Read canonical execution rows for a trusted room/bot/span tuple."""

        room = self._deps.conversations.store.load(conversation_id)
        window = self._deps.window_for(room)
        if bot_id not in window.participants:
            raise TraceExecutionError(
                "execution bot is not a participant in the referenced room"
            )
        binding = self._deps.workspaces_store.get_binding(bot_id, conversation_id)
        if binding is None or binding.internal_conversation_id is None:
            raise TraceExecutionError(
                "canonical execution binding is missing for this room and bot"
            )
        if (
            binding.window is None
            or binding.window.window_id != window.window_id
        ):
            raise TraceExecutionError(
                "canonical execution binding does not match the referenced room"
            )
        timeline_path = (
            self._deps.root / "bots" / bot_id / "workspace" / "timeline.jsonl"
        )
        if not timeline_path.is_file():
            raise TraceExecutionError(
                "canonical execution timeline is missing for this room and bot"
            )
        try:
            timeline = WorkspaceTimeline(self._deps.root, bot_id, create=False)
        except FileNotFoundError as exc:
            raise TraceExecutionError(
                "canonical execution timeline disappeared while reading"
            ) from exc
        messages = timeline.messages_for_span(window, span_id)
        if not messages:
            raise TraceExecutionError(
                "canonical execution span is missing from the room timeline"
            )
        return messages

    def bot_operations(
        self, conversation_id: str, bot_id: str, *,
        model: str | None = None, effort: str | None = None,
    ) -> dict:
        """Read operational data for exactly one room participant.

        Model/context describe the selected next-turn configuration, not a
        guess at an in-flight provider request. Actual historical usage and
        costs come from original canonical events, including retries.
        """

        room = self._deps.conversations.store.load(conversation_id)
        window = self._deps.window_for(room)
        if bot_id not in window.participants:
            raise RegistryError("bot is not a participant in this room")
        card = self._deps.bots.require(bot_id)
        base = self._deps.current_cfg()
        if model is not None:
            base = overlay_turn_cfg(base, model, None)
        cfg = resolve_bot_cfg(base, card, model_override=model)
        provider = resolve_bot_provider(cfg, card, effort_override=effort)
        effective_effort = provider.reasoningEffort
        canonical = self._workspace_conversation(room, bot_id, cfg)
        messages = list(canonical.messages) if canonical is not None else []
        history = []
        if canonical is not None:
            timeline = WorkspaceTimeline(self._deps.root, bot_id, create=False)
            history = timeline.messages_for_window(window)
        usage = usage_for_window(history)
        latest = usage["last_turn"]
        trace = None
        if latest is not None:
            for index, rows in enumerate(turn_slices(room.messages)):
                if any(
                    (message.meta or {}).get("bot_id") == bot_id
                    and (message.meta or {}).get("span_id") == latest["span_id"]
                    for message in rows
                ):
                    trace = {"conversation_id": conversation_id, "turn_index": index}
                    break
        hot_tokens, tools_tokens = self._overhead_tokens(
            conversation_id, turn_cfg=cfg, bot_id=bot_id, strict=True,
        )
        context = context_usage(
            messages, cfg.effective_limits().contextTokens,
            hot_tokens=hot_tokens, tools_tokens=tools_tokens,
            calibration=calibration_factor(messages, model=cfg.defaultModel),
        )
        rates = pricing_for(cfg.defaultModel, cfg.effective_pricing() or None)
        return {
            "bot_id": bot_id,
            "conversation_id": conversation_id,
            "model": {
                "id": cfg.defaultModel,
                "provider": cfg.provider_id_for(cfg.defaultModel),
                "reasoning_effort": effective_effort,
                "scope": "next_turn_configuration",
            },
            "context": {**context, "estimated": True},
            **usage,
            "rates": None if rates is None else {
                "currency": "USD", "per_tokens": 1_000_000,
                "input": rates.input, "output": rates.output, "cache": rates.cache,
            },
            "trace": trace,
        }

    def _workspace_conversation(self, room: ConversationRuntime, bot_id: str, cfg: Config) -> ConversationRuntime | None:
        """Read an existing canonical context without creating its binding."""
        binding = self._deps.workspaces_store.get_binding(bot_id, room.conversation_id)
        if binding is None or binding.internal_conversation_id is None:
            return None
        window = binding.window or self._deps.window_for(room)

        timeline = WorkspaceTimeline(self._deps.root, bot_id, create=False)
        return timeline.project(window, conversation_id=binding.internal_conversation_id)

    def _overhead_tokens(
        self, conversation_id: str, *, turn_cfg: Config, bot_id: str,
        strict: bool = False,
    ) -> tuple[int, int]:
        """Estimate shared hot/tool overhead, excluding query-only inputs.

        The meter cannot know the next user text, mailbox batch, or
        query-specific post-compaction recall; those are omitted rather than
        fabricated. Runtime and meter use the same prepared-input composer.
        """
        tools_tokens = 0
        try:

            room = self._deps.conversations.store.load(conversation_id)
            window = self._deps.window_for(room)
            doc = self._deps.bots.get(bot_id)
            card = doc.card if doc.ok else None
            owned_mcp, foreign_mcp = (
                self._deps.mcp_visibility(bot_id)
                if self._deps.mcp_visibility is not None
                else (frozenset(), frozenset())
            )
            filtered = (
                filtered_tool_schemas(
                    self._deps.tools_fn(),
                    card,
                    owned_mcp_tools=owned_mcp,
                    foreign_mcp_tools=foreign_mcp,
                )
                if card
                else self._deps.tools_fn()
            )
            _, tools_tokens = overhead_tokens(tool_schemas=filtered)
            canonical = self._workspace_conversation(room, bot_id, turn_cfg)
            messages = list(canonical.messages) if canonical is not None else []
            limits = turn_cfg.effective_limits()
            zone = ZoneInfo(turn_cfg.timeline.timezone)
            pending = PrivateFollowupStore(self._deps.root).active(bot_id)
            with bound_memory_view(
                MemoryView(window=window, bot_id=bot_id, thyca_dir=self._deps.root)
            ):
                hot = self._deps.memory.peek(
                    self._deps.state,
                    datetime.now(zone),
                    conversation_id=conversation_id,
                    reader=None if card is None or card.system or bot_id == "thyca" else bot_id,
                    tail_kb=limits.hotTailKB,
                    timezone_name=turn_cfg.timeline.timezone,
                    skip_skills=True,
                )
                bot_tasks = derive_open_tasks(
                    messages,
                    self._deps.pending_relevant(bot_id),
                    bot_id=bot_id,
                )
                memory_read = card is None or card.memory.read
                hot = build_workspace_hot(
                    hot,
                    thyca_dir=self._deps.root,
                    bot_id=bot_id,
                    window=window,
                    card=card,
                    runtime_tasks=tuple(bot_tasks[:20]),
                    memory_catalog=(
                        tuple(self._deps.memory_task_rows(bot_id)) if memory_read else ()
                    ),
                    bot_user=(
                        self._deps.bots.bot_user_text(bot_id) if memory_read else ""
                    ),
                    skills=self._deps.bots.skill_index_text(bot_id),
                    team=self._deps.bots.team_index_text(),
                    pending_followup=pending,
                )
                hot = replace(
                    hot,
                    tool_names=(
                        frozenset(
                            schema.get("function", {}).get("name") for schema in filtered
                        )
                        if filtered is not None
                        else None
                    ),
                )
            hot_tokens, _ = overhead_tokens(hot=hot, thyca_dir=self._deps.root)
        except Exception:
            if strict:
                raise
            hot_tokens = 0
        return hot_tokens, tools_tokens

    def _context_usage(self, conversation: ConversationRuntime, cfg: Config) -> dict:
        roster = list(conversation.bots or ["thyca"])
        if conversation.dm_bot is not None and conversation.dm_bot not in roster:
            roster = [conversation.dm_bot, *roster]
        unavailable: set[str] = set()
        for bot_id in roster:
            doc = self._deps.bots.get(bot_id)
            if not doc.ok or doc.card is None or doc.card.paused:
                unavailable.add(bot_id)
        if conversation.dm_bot is not None:
            if conversation.dm_bot in unavailable:
                return context_usage(
                    list(conversation.messages),
                    cfg.effective_limits().contextTokens,
                    calibration=calibration_factor(
                        list(conversation.messages), model=cfg.defaultModel
                    ),
                )
            responder = conversation.dm_bot
        else:
            candidate = self._deps.resolve_responder(roster, "", paused=unavailable)
            if candidate in unavailable:
                return context_usage(
                    list(conversation.messages),
                    cfg.effective_limits().contextTokens,
                    calibration=calibration_factor(
                        list(conversation.messages), model=cfg.defaultModel
                    ),
                )
            responder = candidate
        card = self._deps.bots.require(responder)
        context_cfg = resolve_bot_cfg(cfg, card)
        canonical = self._workspace_conversation(conversation, responder, context_cfg)
        messages = list(canonical.messages) if canonical is not None else []
        model = context_cfg.defaultModel
        hot_tokens, tools_tokens = self._overhead_tokens(
            conversation.conversation_id, turn_cfg=context_cfg, bot_id=responder
        )
        return context_usage(
            messages,
            context_cfg.effective_limits().contextTokens,
            hot_tokens=hot_tokens,
            tools_tokens=tools_tokens,
            calibration=calibration_factor(messages, model=model),
        )

    def _detail(
        self, conversation: ConversationRuntime, cfg: Config, *, running: bool | None = None
    ) -> dict:
        """ConversationRuntime payload with this app's in-flight answer filled in."""
        started_at = None if running is not None else self._deps.turns.started_at(conversation.conversation_id)
        return conversation_detail(
            conversation,
            cfg,
            skills_root=self._deps.skills_root,
            running=running,
            started_at=started_at,
            context=self._context_usage(conversation, cfg),
        )

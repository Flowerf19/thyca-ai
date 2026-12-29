"""Hot prompt assembly for one bot turn."""
from __future__ import annotations

import inspect
from dataclasses import replace as _replace
from datetime import datetime

from thyca.bots.private_followups import PrivateFollowupStore
from thyca.bots.tasks import derive_open_tasks
from thyca.bots.workspace_context import build_workspace_hot
from thyca.core.channel import ChannelEvent, WindowRef
from thyca.memories.visibility import current_memory_view


def _user_is_present(event: ChannelEvent | None, window: WindowRef | None) -> bool:
    """True for a turn that answers the user in their private chat with one bot."""
    return (
        event is not None
        and event.actor.kind == "user"
        and window is not None
        and window.kind == "dm"
        and event.window_id == window.window_id
    )


async def build_turn_prompt(
    runtime,
    *,
    scope,
    card,
    room_id: str,
    text: str,
    turn_cfg,
    conversations,
    filtered,
    parent_span_id: str | None,
    private_invocation: bool,
    _window,
    _visible_window,
    set_mentions,
):
    """Build the workspace hot prompt and per-turn prompt state."""
    from thyca.app.turns.event import current_channel_event  # noqa: PLC0415 -- reason: break circular import with app.turns.event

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
        runtime._registry.bot_user_text(card.bot_id)
        if card.memory.read
        else ""
    )

    open_tasks = (
        ()
        if private_invocation
        else derive_open_tasks(
            list(conversations.current.messages),
            [e for e in runtime._pending_relevant(card.bot_id)
             if not runtime._bus.is_held(e.span_id)],
            bot_id=card.bot_id,
        )
    )
    catalog_rows: tuple = ()
    if card.memory.read and not private_invocation:
        try:
            if runtime.memory_task_catalog is not None:
                rows = runtime.memory_task_catalog(card.bot_id)
                if inspect.isawaitable(rows):
                    rows = await rows
                catalog_rows = tuple(rows or ())
        except Exception:
            catalog_rows = ()
    if (
        runtime.task_mentions is not None
        and parent_span_id is None
        and not private_invocation
        and _user_is_present(current_channel_event(), _window)
    ):
        mentions = runtime.task_mentions.take(list(catalog_rows))
        set_mentions(mentions)
        catalog_rows = tuple(mentions.rows)
    reinject_key = (card.bot_id, room_id)
    recall_armed = (
        reinject_key in runtime._reinject_pending
        and not private_invocation
    )
    bounded: list[str] = []
    if recall_armed and runtime.memory_searcher is not None and card.memory.read:
        try:
            lines = runtime.memory_searcher(text, card.bot_id)
            if inspect.isawaitable(lines):
                lines = await lines
            bounded = [str(line)[:200] for line in list(lines)[:5]]
        except Exception:
            bounded = []

    _view = current_memory_view()
    present = _view.window if _view is not None else None
    _window = _visible_window if private_invocation else present
    _pf_store = PrivateFollowupStore(runtime._dir)
    try:
        _active_pf = _pf_store.active(card.bot_id)
    except Exception:
        _active_pf = None
    hot = build_workspace_hot(
        hot,
        thyca_dir=runtime._dir,
        bot_id=card.bot_id,
        window=_window,
        card=card,
        runtime_tasks=tuple(open_tasks[:20]),
        memory_catalog=catalog_rows,
        memory_task_text="",
        recalled=bounded,
        bot_user=bot_user_text,
        skills=runtime._registry.skill_index_text(card.bot_id),
        team=runtime._registry.team_index_text(),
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
    return hot, _window, _active_pf, recall_armed, reinject_key


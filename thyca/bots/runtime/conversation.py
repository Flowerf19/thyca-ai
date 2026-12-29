"""Conversation and window selection for one bot turn."""
from __future__ import annotations

from thyca.bots.timeline import WorkspaceTimeline
from thyca.bots.workspace import WorkspaceTurnConflict
from thyca.conversations.runtime import ConversationManager
from thyca.conversations.runtime.wire import group_reading_row
from thyca.core.channel import WindowRef
from thyca.core.channel import WindowRef as _PrivateWindow
from thyca.memories.visibility import current_memory_view


def open_turn_conversation(
    runtime,
    *,
    card,
    room_id: str,
    turn_cfg,
    own_span: str,
    room_text: str,
    room_cursor_after: tuple[int, str] | None,
    retry: bool,
    private_invocation: bool,
):
    """Open or validate the internal conversation and cursor hook for the turn."""
    from thyca.app.turns.options import InvalidTurnOption  # noqa: PLC0415 -- reason: break circular import with app.turns.options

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
            _store_window = runtime._window_for_room(room_id)
        if (
            _store_window is None
            or _store_window.window_id != room_id
            or _store_window.kind != "group"
        ):
            raise WorkspaceTurnConflict(
                f"private invocation without a group window: {room_id}"
            )
        WorkspaceTimeline(runtime._dir, card.bot_id)
        binding = runtime._workspaces.store.ensure_conversation(
            card.bot_id, room_id)
        if binding.window is None:
            runtime._workspaces.store.bind_window(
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
        store = runtime._canonical_store(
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
            _window = runtime._window_for_room(room_id)
        if _window is None:

            _window = WindowRef(
                window_id=room_id, channel_id="webui", kind="dm",
                participants=(card.bot_id,),
            )
        internal = runtime.internal_conversation(card.bot_id, room_id)
        conversation_id = internal.conversation_id
        store = runtime._canonical_store(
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
            runtime.set_room_cursor(card.bot_id, room_id, room_cursor_after)

    if retry:
        if not conversations.truncate_to_last_user(before=group_row):
            raise InvalidTurnOption("no user")
        save_cursor()
    return conversations, group_row, save_cursor, _window, _visible_window


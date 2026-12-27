from __future__ import annotations

import json
import re
from contextvars import ContextVar
from dataclasses import asdict

from thyca.memories.archived import DATE_RE
from thyca.memories.chunk import Chunker
from thyca.memories.facade import MemoryFacade
from thyca.memories.habits import (
    match_known_habits,
    sweep_bot_habits,
    visible_habit_catalog,
)
from thyca.memories.heading import (
    DEFAULT_IMPORTANCE,
    IMPORTANT_IMPORTANCE,
    TASK_ID_RE,
    TASK_STATUSES,
)
from thyca.memories.identity import current_bot_id
from thyca.memories.ledger_common import DuplicateCandidateError
from thyca.memories.search import list_day_entries
from thyca.memories.task_dates import clock_text
from thyca.memories.task_ledger import match_open_tasks
from thyca.tools.registry import ToolRegistry, ToolSpec

_chat_conversation_id: ContextVar[str | None] = ContextVar("thyca_memory_chat", default=None)
_SEARCH_SCOPES = ("notes", "tasks")
_TASK_QUERY_TOKEN_RE = re.compile(r"[^\w]+", re.UNICODE)


def bind_chat_conversation(conversation_id: str | None):
    """Pin the in-flight chat conversation id for memory writes to inject."""
    return _chat_conversation_id.set(conversation_id)


def reset_chat_conversation(token) -> None:
    _chat_conversation_id.reset(token)


def current_chat_conversation() -> str | None:
    return _chat_conversation_id.get()


def _limit(args: dict, *, default: int = 5) -> int:
    """Graceful limit: absent/None -> default, explicit values pass through.

    An explicit ``0`` (or negative) reaches the facade, which clamps it
    with a warning so the public clamp warning survives the gateway.
    """
    if "limit" not in args or args.get("limit") is None:
        return default
    try:
        return int(args["limit"])
    except (TypeError, ValueError):
        return default


def _daily_key(_args: dict) -> str:
    """Shared resource key: every daily mutation serializes on one lock."""
    return "memory:daily"


def _sweep_explicit_habit(facade: MemoryFacade) -> None:
    bot_id = current_bot_id()
    if not bot_id:
        return
    bot_dir = facade.thyca_dir / "bots" / bot_id
    if not bot_dir.is_dir():
        return
    try:
        sweep_bot_habits(facade, bot_id, bot_dir / "USER.md")
    except Exception:
        pass


def _is_chunk_id(identifier: str) -> bool:
    parts = identifier.split("#")
    return len(parts) == 3 and parts[2].isdigit()


def _filter_tasks_by_query(tasks: list[dict], query: str) -> list[dict]:
    query_norm = Chunker.normalize(query)
    tokens = [tok for tok in _TASK_QUERY_TOKEN_RE.split(query_norm) if len(tok) >= 2]
    if not query_norm:
        return tasks
    strict_matches: list[dict] = []
    partial_matches: list[dict] = []
    for entry in tasks:
        hay = Chunker.normalize(
            f"{entry.get('title', '')} {entry.get('summary', '')} {entry.get('task_id', '')}"
        )
        if query_norm in hay or (tokens and all(tok in hay for tok in tokens)):
            strict_matches.append(entry)
        elif tokens and any(tok in hay for tok in tokens):
            partial_matches.append(entry)
    return strict_matches or partial_matches


def register_memory_tools(
    registry: ToolRegistry,
    facade: MemoryFacade,
) -> None:
    registry.register(_search_spec(facade))
    registry.register(_get_spec(facade))
    registry.register(_note_spec(facade))
    registry.register(_task_spec(facade))
    registry.register(_forget_spec(facade))


def sidecar_memory_tools(facade: MemoryFacade) -> ToolRegistry:
    """Minimal write-only registry (memory_note + memory_task) for sidecar extraction."""
    registry = ToolRegistry()
    registry.register(_note_spec(facade))
    registry.register(_task_spec(facade))
    return registry


def _search_spec(facade: MemoryFacade) -> ToolSpec:
    async def handler(args: dict) -> str:
        raw_scope = args.get("scope")
        if raw_scope is not None and raw_scope not in _SEARCH_SCOPES:
            raise ValueError(f"scope must be one of {list(_SEARCH_SCOPES)}, got {raw_scope!r}")
        day = args.get("day")
        if day is not None and (not isinstance(day, str) or DATE_RE.fullmatch(day) is None):
            raise ValueError(f"day must be YYYY-MM-DD (today or past day), got {day!r}")
        task = args.get("task")
        if task is not None and (not isinstance(task, str) or TASK_ID_RE.fullmatch(task) is None):
            raise ValueError(
                f"task must match task-<8 hex> (use scope='tasks' to list ids), got {task!r}"
            )
        status = args.get("status")
        if status is not None and status not in TASK_STATUSES:
            raise ValueError(f"status must be one of {list(TASK_STATUSES)}, got {status!r}")

        raw_query = args.get("query")
        query_text = raw_query.strip() if isinstance(raw_query, str) else ""
        scope = raw_scope or ("tasks" if not query_text and status is not None else "notes")
        if scope == "tasks":
            requested_limit = _limit(args, default=20)
            fetch_limit = max(requested_limit, 50) if query_text else requested_limit
            catalog = facade.tasks(
                status=status,
                date_from=day,
                limit=fetch_limit,
                allow_own_cross_window=True,
            )
            if query_text:
                filtered = _filter_tasks_by_query(catalog.get("tasks", []), query_text)
                cap = max(1, min(requested_limit, 50))
                catalog = {**catalog, "tasks": filtered[:cap]}
            tasks = [
                {key: value for key, value in task.items() if key != "said"}
                for task in catalog["tasks"]
            ]
            now = clock_text(None, facade.archive.zone())
            return json.dumps({**catalog, "tasks": tasks, "now": now}, ensure_ascii=False)
        if not query_text:
            if day is not None:
                listed = list_day_entries(
                    facade.archive,
                    day,
                    limit=_limit(args, default=5),
                    reader=current_bot_id(),
                    task=task,
                    status=status,
                    allow_own_cross_window=True,
                )
                return json.dumps(asdict(listed), ensure_ascii=False)
            raise ValueError(
                "query must not be blank when scope='notes' without day; pass 2-6 specific "
                "keywords, pass day='YYYY-MM-DD' to list a day, or set scope='tasks'"
            )
        result = facade.search(
            raw_query,
            limit=_limit(args, default=5),
            timeline_day=day,
            task=task,
            status=status,
            allow_own_cross_window=True,
        )
        return json.dumps(asdict(result), ensure_ascii=False)

    return ToolSpec(
        name="memory_search",
        description=(
            "Search archived days, today's daily file, and profile files (scope='notes', default), "
            "list one day's entries by passing day='YYYY-MM-DD' without query, or list/filter the "
            "task catalog including dormant >7d and done/cancelled tasks (scope='tasks'). Skip if "
            "the answer is already in <today> or <memory_tasks>. For keyword search, pass 2-6 "
            "specific keywords (never generic words like 'note' or 'memory'); if empty, retry at "
            "most once with alternate keywords then admit miss. For older/closed tasks, call "
            "scope='tasks' first (optional query filters titles/summaries); its answer also gives "
            "now, the user's present date and time. Only call memory_get "
            "on 1-3 relevant hits where has_more=true or snippet is truncated; use snippet "
            "directly when has_more=false."
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "2-6 specific keywords (for scope='notes', omit only when listing a "
                        "specific day; optional title/summary filter for scope='tasks')."
                    ),
                },
                "scope": {
                    "type": "string",
                    "enum": list(_SEARCH_SCOPES),
                    "description": "'notes' (default) searches text; 'tasks' lists/filters tasks.",
                },
                "status": {
                    "type": "string",
                    "enum": list(TASK_STATUSES),
                    "description": "Filter by task status (open/done/cancelled).",
                },
                "task": {
                    "type": "string",
                    "description": "Filter notes by task-<8 hex>.",
                },
                "day": {
                    "type": "string",
                    "description": "YYYY-MM-DD (exact day for scope='notes'; active >= day for tasks).",
                },
                "limit": {
                    "type": "integer",
                    "description": "Max results (notes: default 5, max 10; tasks: default 20).",
                },
            },
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=True,
    )


def _get_spec(facade: MemoryFacade) -> ToolSpec:
    async def handler(args: dict) -> str:
        raw_id = args.get("id")
        if not isinstance(raw_id, str) or not raw_id.strip():
            raise ValueError("id must be a non-empty memory_id or chunk_id")
        clean = raw_id.strip()
        if _is_chunk_id(clean):
            return facade.get(chunk_id=clean, allow_own_cross_window=True)
        return facade.get(memory_id=clean, allow_own_cross_window=True)

    return ToolSpec(
        name="memory_get",
        description=(
            "Read a full memory entry (memory_id) or one leaf (chunk_id) by id. "
            "Use selectively (1-3 promising ids) when a search hit has has_more=true or a "
            "truncated snippet, or to inspect a <today_elsewhere> or task id. Do not call for "
            "notes already complete in <today>, when has_more=false, or to re-verify a write "
            "that just succeeded."
        ),
        parameters={
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "memory_id (e.g. 2026-11-26#abcd1234, canonical#user) or chunk_id.",
                },
            },
            "required": ["id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=True,
    )


def _flag(args: dict, name: str) -> bool | None:
    """An optional boolean argument; None when it was left out."""
    value = args.get(name)
    if value is not None and not isinstance(value, bool):
        raise ValueError(f"{name} must be true or false, got {value!r}")
    return value


def _text(args: dict, name: str) -> str | None:
    """An optional text argument, trimmed; None when it was left out."""
    value = args.get(name)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{name} must be a string, got {value!r}")
    return value.strip() if value is not None else None


def _task_answer(facade: MemoryFacade, payload: dict[str, object]) -> str:
    """Answer of a task write: the ids, the dates the task now has, and the clock."""
    meta = facade.entry_meta(str(payload["memory_id"]))
    for name in ("due", "remind_at"):
        value = getattr(meta, name)
        if value:
            payload[name] = value
    payload["now"] = clock_text(None, facade.archive.zone())
    return json.dumps(payload, ensure_ascii=False)


def _note_spec(facade: MemoryFacade) -> ToolSpec:
    async def handler(args: dict) -> str:
        memory_id = args.get("memory_id")
        topic = args.get("topic")
        summary = args.get("summary")
        content = args.get("content")
        habit = args.get("habit")
        explicit = args.get("explicit") is True
        importance = IMPORTANT_IMPORTANCE if _flag(args, "important") else None
        about_user = _flag(args, "about_user")
        if habit is not None and (not isinstance(habit, str) or not habit.strip()):
            raise ValueError("habit must be a non-empty string")
        clean_habit = habit.strip() if isinstance(habit, str) else None
        if explicit and clean_habit is None and not memory_id:
            raise ValueError("explicit=true requires habit")

        if memory_id is not None:
            if not isinstance(memory_id, str) or not memory_id.strip():
                raise ValueError("memory_id must be a non-empty string")
            facade.update(
                memory_id.strip(),
                topic=topic.strip() if isinstance(topic, str) else None,
                summary=summary.strip() if isinstance(summary, str) else None,
                content=content,
                kind="habit" if clean_habit is not None else None,
                habit=clean_habit,
                habit_explicit=explicit,
                importance=importance,
                about_user=about_user,
            )
            if explicit and clean_habit is not None:
                _sweep_explicit_habit(facade)
            return json.dumps({"memory_id": memory_id.strip(), "updated": True}, ensure_ascii=False)

        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("topic is required when creating a new note")
        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("summary is required when creating a new note")
        chat = _chat_conversation_id.get()
        body = content or ""
        force_new = args.get("force_new") is True
        if clean_habit is not None:
            bot_id = current_bot_id()
            bot_user_path = (
                facade.thyca_dir / "bots" / bot_id / "USER.md"
                if bot_id and (facade.thyca_dir / "bots" / bot_id).is_dir()
                else None
            )
            habit_catalog = visible_habit_catalog(facade, bot_id, bot_user_path)
            exact_habits, similar_habits = match_known_habits(clean_habit, habit_catalog)
            if not force_new and not exact_habits and similar_habits:
                top = similar_habits[:3]
                lines = [
                    f"- habit={c['habit']!r}"
                    + (
                        f" (memory_id={c['memory_id']})"
                        if c.get("memory_id")
                        else " (in USER.md)"
                    )
                    for c in top
                ]
                raise DuplicateCandidateError(
                    "Possible duplicate of existing habit(s):\n"
                    + "\n".join(lines)
                    + "\nReuse the exact existing habit label to reinforce it, "
                    "or retry with force_new=true if this is a distinct habit.",
                    kind="habit",
                    candidates=top,
                )
            sid = facade.record_habit_entry(
                topic.strip(),
                summary.strip(),
                content=body,
                habit=clean_habit,
                habit_explicit=explicit,
                importance=importance,
                about_user=about_user,
                chat=chat,
            )
            if explicit:
                _sweep_explicit_habit(facade)
            payload: dict[str, object] = {"memory_id": sid}
            if exact_habits:
                payload["matched_existing"] = True
                payload["habit"] = exact_habits[0]["habit"]
            return json.dumps(payload, ensure_ascii=False)
        else:
            sid = facade.append_other_journal(
                topic.strip(),
                summary.strip(),
                content=body,
                importance=importance or DEFAULT_IMPORTANCE,
                about_user=bool(about_user),
                chat=chat,
            )
        return json.dumps({"memory_id": sid}, ensure_ascii=False)

    return ToolSpec(
        name="memory_note",
        description=(
            "Save or edit a concise daily L2 fact or recurring habit in the conversation's "
            "primary language (not multi-step tasks, static bot persona/team lore, volatile "
            "web-search/news/ranking dumps, secrets, speculation, or chitchat). Omit memory_id "
            "to create/dedupe; pass memory_id to fix an error or revise a same-day draft/workflow "
            "in-place (when facts change over days, create a new note to preserve history). "
            "summary is the main one-line bullet — omit content unless adding brief extra bullets "
            "(never repeat summary or paste long articles). Set habit (and explicit=true when "
            "user stated it directly) for recurring preferences, formatting rules, or workflow "
            "conventions. Set important=true for what would hurt or harm the user if it were "
            "forgotten, or what the user asked you to keep. Set about_user=true for a lasting fact "
            "about the user (name, language, health, family, home, work): it goes into the profile "
            "that every bot reads. Not for moods, one-time events or secrets, and not when the user "
            "wants only you to know: then set about_user=false on a habit, which keeps it yours."
        ),
        parameters={
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Short heading title (required when creating; omit on edit unless renaming).",
                },
                "summary": {
                    "type": "string",
                    "description": "Concise one-line fact written as the main bullet (required when creating or with content).",
                },
                "content": {
                    "type": "string",
                    "description": "Optional extra details beyond summary; never duplicate summary here (pass '' with summary to clear old details).",
                },
                "habit": {
                    "type": "string",
                    "description": "Short habit label (2-6 words) to record/reinforce a recurring preference.",
                },
                "explicit": {
                    "type": "boolean",
                    "description": "True only when explicitly stated by the user (requires habit).",
                },
                "important": {
                    "type": "boolean",
                    "description": "True: keep for 180 days. On edit, omit to leave the importance as it is.",
                },
                "about_user": {
                    "type": "boolean",
                    "description": "True: share this fact with every bot in the user's profile, one fact per note. On edit, omit to leave it as it is; false takes the fact out of the profile.",
                },
                "memory_id": {
                    "type": "string",
                    "description": "Existing memory_id to edit in-place; omit to create.",
                },
                "force_new": {
                    "type": "boolean",
                    "description": "Set true only after a duplicate-habit warning to confirm creating a distinct habit label.",
                },
            },
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
        resource_key=_daily_key,
    )


def _task_spec(facade: MemoryFacade) -> ToolSpec:
    async def handler(args: dict) -> str:
        task = args.get("task")
        if task is not None and (not isinstance(task, str) or TASK_ID_RE.fullmatch(task) is None):
            raise ValueError(
                f"task must match task-<8 hex> (use memory_search(scope='tasks') for ids), got {task!r}"
            )
        status = args.get("status")
        if status is not None and status not in TASK_STATUSES:
            raise ValueError(f"status must be one of {list(TASK_STATUSES)}, got {status!r}")
        summary = args.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("summary must be a non-empty string")
        topic = args.get("topic")
        content = args.get("content") or ""
        target_id = args.get("memory_id")
        if target_id is not None and (not isinstance(target_id, str) or not target_id.strip()):
            raise ValueError("memory_id must be a non-empty string")
        dates = {name: _text(args, name) for name in ("due", "remind_at")}
        chat = _chat_conversation_id.get()
        force_new = args.get("force_new") is True

        if task is None:
            if not isinstance(topic, str) or not topic.strip():
                raise ValueError("topic is required when opening a new task")
            if target_id is not None:
                raise ValueError("memory_id requires task; omit memory_id when opening a new task")
            clean_topic = topic.strip()
            if not force_new:
                open_tasks = facade.tasks(
                    status="open",
                    limit=50,
                    allow_own_cross_window=False,
                ).get("tasks", [])
                exact, similar = match_open_tasks(clean_topic, open_tasks)
                if len(exact) == 1:
                    matched = exact[0]
                    matched_tid = str(matched["task_id"])
                    sid = facade.upsert_task_card(
                        clean_topic,
                        summary.strip(),
                        content=content,
                        task=matched_tid,
                        status=status,
                        chat=chat,
                        target_memory_id=matched.get("latest_memory_id"),
                        **dates,
                    )
                    return _task_answer(
                        facade,
                        {
                            "memory_id": sid,
                            "task_id": matched_tid,
                            "created": False,
                            "matched_existing": True,
                            "note": (
                                f"Matched existing open task {matched_tid} "
                                f"({matched.get('title', clean_topic)!r}) and updated it. "
                                f"Pass task={matched_tid!r} next time."
                            ),
                        },
                    )
                candidates = exact if len(exact) > 1 else similar
                if candidates:
                    top = candidates[:3]
                    lines = [
                        f"- {c['task_id']}: {c.get('title', '')} "
                        f"(last_day={c.get('last_day', '?')})"
                        + (
                            f" — {str(c.get('summary') or '')[:120]}"
                            if c.get("summary")
                            else ""
                        )
                        for c in top
                    ]
                    raise DuplicateCandidateError(
                        "Possible duplicate of open task(s):\n"
                        + "\n".join(lines)
                        + "\nPass task='<task_id>' to update an existing task, "
                        "or retry with force_new=true if this is a distinct new task.",
                        kind="task",
                        candidates=top,
                    )
            new_tid = facade.new_task_id()
            sid = facade.remember(
                clean_topic,
                summary.strip(),
                content=content,
                chat=chat,
                task=new_tid,
                kind="checkpoint",
                status=status or "open",
                **dates,
            )
            return _task_answer(
                facade, {"memory_id": sid, "task_id": new_tid, "created": True}
            )

        effective_topic = topic.strip() if isinstance(topic, str) and topic.strip() else "Update"
        sid = facade.upsert_task_card(
            effective_topic,
            summary.strip(),
            content=content,
            task=task,
            status=status,
            chat=chat,
            target_memory_id=target_id.strip() if isinstance(target_id, str) else None,
            **dates,
        )
        return _task_answer(facade, {"memory_id": sid, "task_id": task, "created": False})

    return ToolSpec(
        name="memory_task",
        description=(
            "Open, update, close, cancel, or reopen an L2 task card: a multi-step goal, or anything "
            "the user has to do later or asks to be reminded of (not for one-turn Q&A or "
            "hypothetical ideas). Check <memory_tasks> first; only call "
            "memory_search(scope='tasks') if the user references an older/closed task missing "
            "from <memory_tasks>. Omit task to open a new task; pass task=<task_id> to update "
            "in-place or change status (open/done/cancelled). Use content for structured delta "
            "(- done / - processing / - next / - decisions) without repeating summary. Close as "
            "done on completion (including natural acks) or cancelled when abandoned; never close "
            "merely on a topic switch. Only opener/coordinator/user may close a task. Set due when "
            "the user gives a deadline and remind_at only when the user wants a message at a "
            "certain time: Thyca then sends it by itself, once. Both are on the user's clock; the "
            "answer gives now, and so does memory_search(scope='tasks'): work out the date from it, "
            "never guess, and tell the user the date you saved. To postpone, change the dates on the "
            "same task."
        ),
        parameters={
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Short task title (required when opening a new task; omit on update unless renaming).",
                },
                "summary": {
                    "type": "string",
                    "description": "Concise current state or outcome written as the main bullet.",
                },
                "content": {
                    "type": "string",
                    "description": "Structured delta (- done / - processing / - next / - decisions); do not duplicate summary.",
                },
                "task": {
                    "type": "string",
                    "description": "Existing task-<8 hex> to update/close/reopen; omit to open a new task.",
                },
                "status": {
                    "type": "string",
                    "enum": list(TASK_STATUSES),
                    "description": "open (default on new), done when finished, cancelled when abandoned.",
                },
                "due": {
                    "type": "string",
                    "description": "Deadline: 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM'. '' clears it; omit to keep it.",
                },
                "remind_at": {
                    "type": "string",
                    "description": "When Thyca shall write to the user: 'YYYY-MM-DDTHH:MM', not in the past. '' clears it; omit to keep it.",
                },
                "memory_id": {
                    "type": "string",
                    "description": "Optional target card memory_id when updating a specific card of task.",
                },
                "force_new": {
                    "type": "boolean",
                    "description": "Set true only after a duplicate-task warning to confirm opening a distinct new task.",
                },
            },
            "required": ["summary"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
        resource_key=_daily_key,
    )


def _forget_spec(facade: MemoryFacade) -> ToolSpec:
    async def handler(args: dict) -> str:
        memory_id, habit = _text(args, "memory_id"), _text(args, "habit")
        if bool(memory_id) == bool(habit):
            raise ValueError("give either memory_id or habit")
        if habit:
            facade.forget_habit(habit)
            return "forgotten"
        result = facade.forget(memory_id)
        answer = (
            f"forgotten; the task still has other cards: {', '.join(result.cards)}"
            if result.cards
            else "forgotten"
        )
        if result.profile_lines:
            answer += (
                "\na line that came from this note is no longer in the shared profile word for word: "
                "it was reworded or taken out. Check whether one of these still says it:"
            )
            answer += "".join(f"\n- {line}" for line in result.profile_lines)
            answer += (
                "\nIf so, take it out with profile_update."
                if current_bot_id() == "thyca"
                else "\nIf so, tell the user; only Thyca can take it out."
            )
        return answer

    return ToolSpec(
        name="memory_forget",
        description=(
            "Permanently delete one L2 memory entry by memory_id. Irreversible: require explicit "
            "user confirmation naming the target before calling. Never call for vague bulk-delete "
            "requests (ask the user to confirm specific targets first), and do not use to edit "
            "USER.md profile entries. A task can have several cards: to forget a whole task, "
            "forget every card that the answer names. Forgetting a note marked about_user also takes "
            "its fact out of the shared profile, and forgetting a habit its line in your own notes. "
            "For a habit line whose entries have expired, pass its label as habit."
        ),
        parameters={
            "type": "object",
            "properties": {
                "memory_id": {"type": "string"},
                "habit": {
                    "type": "string",
                    "description": "Label of a habit that has no entry any more, as it stands in USER.md; instead of memory_id.",
                },
            },
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
        resource_key=_daily_key,
    )

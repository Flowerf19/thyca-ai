"""Task ledger operations: catalog building, in-place upserts, ownership, prompt formatting."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from thyca.memories.active import belongs_to, visible_to
from thyca.memories.archive_store import DATE_RE, ArchiveError, decode_bots, encode_bots
from thyca.memories.heading import (
    CLOSED_STATUSES,
    TASK_DEFAULT_IMPORTANCE,
    TASK_STATUSES,
    format_body,
    format_ts,
    is_visible,
    iter_session_blocks,
    memory_id,
    read_text_file,
    utc_now,
    validate_task_meta,
)
from thyca.memories.identity import current_bot_id
from thyca.memories.ledger_common import (
    TASK_UPDATED_DAY_RE,
    extract_task_updated_day,
    first_summary_line,
    is_strict_label_overlap,
    label_key,
    locate_visible_block,
    today_blocks,
    validate_entry_fields,
)
from thyca.memories.search import _absolute_proj
from thyca.memories.task_dates import (
    NEAR_DAYS,
    check_due,
    check_remind_at,
    days_left,
    is_overdue,
    last_minute,
    local_minute,
    nearest,
)
from thyca.memories.task_state import newest_card, read_task_cards, task_status

_GENERIC_TASK_TOPICS = frozenset(
    {"update", "progress", "checkpoint", "status", "task", "task update"}
)
_TASK_DECISION_LINE_RE = re.compile(r"^\s*-\s*decisions?\s*:", re.IGNORECASE)
HOT_TASK_MAX_AGE_DAYS = 7
HOT_TASK_PROMPT_LIMIT = 8


def build_task_catalog(
    facade,
    *,
    status: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int | None = 20,
    now: datetime | None = None,
    allow_own_cross_window: bool = False,
    owner: str | None = None,
) -> dict:
    """Group visible task entries into a task catalog (phase 1A).

    Returns ``{"tasks": [...], "warnings": [...]}``. A child bot
    only sees entries it may read, so a task made solely of another
    bot's entries never appears for it. ``owner`` keeps only the tasks
    that :func:`belongs_to` gives to that bot, before ``limit`` cuts.
    Open tasks with a date come first, nearest first; then the latest touched."""
    warnings: list[str] = []
    if status is not None and status not in TASK_STATUSES:
        raise ValueError(
            f"status must be one of {list(TASK_STATUSES)}, got {status!r}"
        )
    for name, value in (("date_from", date_from), ("date_to", date_to)):
        if value is not None and (
            not isinstance(value, str) or DATE_RE.fullmatch(value) is None
        ):
            raise ValueError(f"{name} must be YYYY-MM-DD, got {value!r}")
    if limit is not None:
        requested_limit = limit
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = 20
        limit = max(1, min(limit, 50))
        if limit != requested_limit:
            warnings.append(f"limit clamped from {requested_limit} to {limit}")
    facade._ensure_rollover_indexed(now)
    now_ts = format_ts(utc_now(now))
    reader = current_bot_id()
    rows = facade.archive.store.task_memory_rows(now_ts, reader=reader)
    members_by_session: dict[str, dict] = {}
    for row in rows:
        keys = row.keys()
        origin = row["chat"] if "chat" in keys else None
        if not facade._entry_readable(
            origin, row["bots"], allow_own_cross_window=allow_own_cross_window
        ):
            continue
        row_text = str(row["text_raw"] or "") if "text_raw" in keys else None
        updated_day = extract_task_updated_day(row_text)
        row_last_day = (
            max(str(row["last_day"]), updated_day)
            if updated_day
            else str(row["last_day"])
        )
        member = {
            "task": str(row["task"]),
            "memory_id": str(row["memory_id"]),
            "first_day": str(row["first_day"]),
            "last_day": row_last_day,
            "first_line": int(row["first_line"]),
            "last_line": int(row["last_line"]),
            "title": str(row["title"]),
            "status": row["status"],
            "bots": row["bots"],
            "chat": origin,
            "due": row["due"],
            "remind_at": row["remind_at"],
            "said": row["said"],
        }
        if row_text is not None:
            member["summary"] = first_summary_line(row_text)
        members_by_session[str(row["memory_id"])] = member
    today = facade.archive.day(now)
    try:
        today_text = read_text_file(facade.thyca_dir / "memory" / f"{today}.md")
    except (OSError, UnicodeDecodeError):
        today_text = None
    if today_text:
        today_chunks = facade.archive.chunker.chunk_markdown(
            str(facade.thyca_dir / "memory" / f"{today}.md"),
            today_text,
            source_kind="daily",
            timeline_day=today,
        )
        by_session: dict[str, list] = {}
        for chunk in today_chunks:
            if (
                chunk.task is None
                or not chunk.in_first_entry
                or chunk.memory_id in members_by_session
            ):
                continue
            if not facade._entry_readable(
                getattr(chunk, "chat_session", None),
                encode_bots(chunk.bots),
                allow_own_cross_window=allow_own_cross_window,
            ):
                continue
            by_session.setdefault(chunk.memory_id, []).append(chunk)
        for sid, leaves in by_session.items():
            first = leaves[0]
            if not is_visible(first.expires_at, now):
                continue
            owners = first.bots
            if (
                reader is not None
                and reader != "thyca"
                and owners is not None
                and "team" not in owners
                and reader not in owners
            ):
                continue
            today_body = "\n".join(leaf.text_raw for leaf in leaves)
            updated_day = extract_task_updated_day(today_body)
            member_last_day = max(today, updated_day) if updated_day else today
            members_by_session[sid] = {
                "task": str(first.task),
                "memory_id": sid,
                "first_day": today,
                "last_day": member_last_day,
                "first_line": min(leaf.line_start for leaf in leaves),
                "last_line": max(leaf.line_start for leaf in leaves),
                "title": first.memory_title,
                "status": first.status,
                "bots": encode_bots(first.bots),
                "chat": getattr(first, "chat_session", None),
                "summary": first_summary_line(first.text_raw),
                "due": first.due,
                "remind_at": first.remind_at,
                "said": first.said,
            }
    minute = local_minute(now, facade.archive.zone())
    grouped: dict[str, list] = {}
    for member in members_by_session.values():
        grouped.setdefault(member["task"], []).append(member)
    catalog = []
    for task_id, members in grouped.items():
        ordered = sorted(
            members,
            key=lambda r: (str(r["first_day"]), int(r["first_line"])),
        )
        latest = max(
            members,
            key=lambda r: (str(r["last_day"]), str(r["first_day"]), int(r["last_line"])),
        )
        latest_status = "open"
        latest_memory_id = str(latest["memory_id"])
        for member in sorted(
            members,
            key=lambda r: (str(r["last_day"]), str(r["first_day"]), int(r["last_line"])),
            reverse=True,
        ):
            candidate = member["status"]
            if isinstance(candidate, str) and candidate:
                latest_status = candidate
                break
        if status is not None and latest_status != status:
            continue
        first_day = str(ordered[0]["first_day"])
        last_day = str(latest["last_day"])
        if date_from is not None and last_day < date_from:
            continue
        if date_to is not None and first_day > date_to:
            continue
        owners_set: set[str] = set()
        for member in members:
            decoded = decode_bots(member["bots"])
            if decoded:
                owners_set.update(decoded)
            else:
                owners_set.add("team")
        if not belongs_to(tuple(owners_set), owner):
            continue
        latest_summary = latest.get("summary")
        if latest_summary is None:
            mem_rows = facade.archive.store.get_memory(latest_memory_id, now_ts)
            latest_summary = (
                first_summary_line(str(mem_rows[0]["text_raw"]))
                if mem_rows
                else ""
            )
        catalog.append(
            {
                "task_id": task_id,
                "title": str(ordered[0]["title"]),
                "status": latest_status,
                "latest_memory_id": latest_memory_id,
                "entry_count": len(members),
                "first_day": first_day,
                "last_day": last_day,
                "bots": sorted(owners_set),
                "chat": latest.get("chat"),
                "summary": latest_summary,
                "due": latest["due"],
                "days_left": days_left(latest["due"], minute) if latest["due"] else None,
                "overdue": bool(latest["due"]) and is_overdue(latest["due"], minute),
                "remind_at": latest["remind_at"],
                "said": latest["said"],
            }
        )
    catalog.sort(key=lambda item: item["last_day"], reverse=True)
    catalog.sort(key=_date_order)
    return {"tasks": catalog[:limit], "warnings": warnings}


def _date_order(row: dict) -> tuple[bool, str]:
    """Open rows by their nearest date, before every row without one."""
    moment = nearest(row["due"], row["remind_at"]) if row["status"] == "open" else None
    return (moment is None, moment or "")


def near_tasks(entries: list[dict], limit: int = HOT_TASK_PROMPT_LIMIT) -> list[dict]:
    """Open tasks that are overdue or due within a week, nearest first."""
    near = [
        entry
        for entry in entries
        if entry.get("due")
        and entry.get("status") not in CLOSED_STATUSES
        and (entry["overdue"] or entry["days_left"] <= NEAR_DAYS)
    ]
    return sorted(near, key=lambda entry: last_minute(entry["due"]))[:limit]


def task_dates_for_write(
    facade,
    task: str | None,
    status: str | None,
    due: str | None,
    remind_at: str | None,
    now: datetime | None,
) -> tuple[str | None, str | None, str | None]:
    """Checked ``(due, remind_at, said)`` for a new card; what is omitted comes from the task."""
    if task is None:
        if due is not None or remind_at is not None:
            raise ValueError("due and remind_at need a task")
        return None, None, None
    members = read_task_cards(facade.writer).get(task)
    known = newest_card(members).meta if members else None
    closed = (status or (task_status(members) if members else "open")) in CLOSED_STATUSES
    _check_dates(facade, due, remind_at, closed, now)
    if known is not None:
        due = known.due if due is None else due
        remind_at = known.remind_at if remind_at is None else remind_at
    return due or None, remind_at or None, known.said if known is not None else None


def _check_dates(
    facade, due: str | None, remind_at: str | None, closed: bool, now: datetime | None
) -> None:
    zone = facade.archive.zone()
    if due:
        check_due(due, zone, now)
    if remind_at:
        if closed:
            raise ValueError("a closed task cannot remind; reopen it with status='open' first")
        check_remind_at(remind_at, zone, now)


def _find_task_members(
    facade, task: str, now: datetime | None
) -> list[tuple[tuple[str, str, int], str]]:
    """All visible ``(sort_key, memory_id)`` entries for ``task`` without catalog cap."""
    facade.archive.reindex(now)
    now_ts = format_ts(utc_now(now))
    reader = current_bot_id()
    seen: dict[str, tuple[str, str, int]] = {}
    for row in facade.archive.store.task_memory_rows(now_ts, reader=reader):
        if str(row["task"]) != task:
            continue
        keys = row.keys()
        origin = row["chat"] if "chat" in keys else None
        if not facade._entry_readable(origin, row["bots"], allow_own_cross_window=True):
            continue
        row_text = str(row["text_raw"] or "") if "text_raw" in keys else None
        updated_day = extract_task_updated_day(row_text)
        row_last_day = (
            max(str(row["last_day"]), updated_day)
            if updated_day
            else str(row["last_day"])
        )
        sid = str(row["memory_id"])
        seen[sid] = (row_last_day, str(row["first_day"]), int(row["last_line"]))
    today_str, _path, lines, blocks = today_blocks(facade, now)
    for meta, resolved, start, end in blocks:
        if meta.task != task or not is_visible(meta.expires_at, now):
            continue
        if not visible_to(meta.bots, reader):
            continue
        if not facade._entry_readable(
            meta.chat, encode_bots(meta.bots), allow_own_cross_window=True
        ):
            continue
        sid = memory_id(today_str, resolved)
        if sid in seen:
            continue
        body_text = "".join(lines[start + 1 : end])
        updated_day = extract_task_updated_day(body_text)
        member_last_day = max(today_str, updated_day) if updated_day else today_str
        seen[sid] = (member_last_day, today_str, start + 1)
    return sorted(((key, sid) for sid, key in seen.items()), key=lambda pair: pair[0])


def check_task_close_allowed(facade, task: str | None, now: datetime | None) -> None:
    """Enforce that only the task opener, Thyca coordinator, or user may close a task."""
    if not task:
        return
    caller = current_bot_id()
    if caller in (None, "thyca"):
        return
    now_ts = format_ts(utc_now(now))
    # SECURITY: the opener may stand in a later entry under a shared id, which no list by id shows.
    openers: list[tuple[str, int, str, tuple[str, ...] | None]] = [
        (
            str(row["timeline_day"]),
            int(row["line_start"]),
            str(row["memory_id"]),
            decode_bots(row["bots"]),
        )
        for row in facade.archive.store.task_leaves(task, now_ts)
    ]
    today_str, path, lines, _first_blocks = today_blocks(facade, now)
    for meta, resolved, start, _end in iter_session_blocks(lines, str(path)):
        if meta.task == task and is_visible(meta.expires_at, now):
            openers.append((today_str, start + 1, memory_id(today_str, resolved), meta.bots))
    if not openers:
        return
    openers.sort(key=lambda item: (item[0], item[1], item[2]))
    opener_bots = openers[0][3]
    if opener_bots is not None and caller in opener_bots and "team" not in opener_bots:
        return
    raise ArchiveError(f"bot '{caller}' cannot close another owner's task: {task}")


def _merge_preserved_decisions(
    new_lines: list[str], existing_lines: list[str]
) -> list[str]:
    """Preserve prior ``- decisions: ...`` lines when an in-place update omits them."""
    if any(_TASK_DECISION_LINE_RE.match(line) for line in new_lines):
        return new_lines
    prior_decisions = [
        line for line in existing_lines if _TASK_DECISION_LINE_RE.match(line)
    ]
    if not prior_decisions or not new_lines:
        return new_lines
    return [new_lines[0], *prior_decisions, *new_lines[1:]]


def upsert_task_card(
    facade,
    topic: str,
    summary: str,
    content: str = "",
    *,
    task: str,
    status: str | None = None,
    importance: int | None = None,
    bots: list[str] | tuple[str, ...] | None = None,
    chat: str | None = None,
    proj: str | None = None,
    now: datetime | None = None,
    target_memory_id: str | None = None,
    due: str | None = None,
    remind_at: str | None = None,
) -> str:
    """Update an existing task card in-place or create a new checkpoint card."""
    effective_importance = (
        TASK_DEFAULT_IMPORTANCE if importance is None else importance
    )
    validate_entry_fields(topic, summary, content, effective_importance)
    validate_task_meta(task, None, None, status, None)
    normalized_proj = _absolute_proj(proj)
    clean_chat = chat.strip() if isinstance(chat, str) and chat.strip() else None
    with facade.writer.mutation_lock():
        members = _find_task_members(facade, task, now)
        if target_memory_id is None and members:
            target_memory_id = members[-1][1]
        located = locate_visible_block(facade, target_memory_id, now)
        existing_meta = located[0] if located is not None else None
        existing_body = located[1] if located is not None else []
        if status in ("done", "cancelled"):
            check_task_close_allowed(facade, task, now)
        same_window = (
            existing_meta is not None
            and (
                clean_chat is None
                or existing_meta.chat is None
                or existing_meta.chat == clean_chat
            )
        )
        if (
            existing_meta is not None
            and target_memory_id is not None
            and existing_meta.task in (None, task)
            and same_window
            and facade._may_mutate(target_memory_id, now)
        ):
            closed = (status or existing_meta.status or "open") in CLOSED_STATUSES
            _check_dates(facade, due, remind_at, closed, now)
            moment = utc_now(now)
            hour = moment.astimezone(facade.archive.zone()).strftime("%H:%M")
            today_str = facade.archive.day(now)
            origin_day = target_memory_id.split("#", 1)[0]
            clean_topic = topic.strip()
            new_topic = (
                None
                if existing_meta.title
                and (
                    clean_topic.casefold() in _GENERIC_TASK_TOPICS
                    or label_key(clean_topic) == label_key(existing_meta.title)
                )
                else clean_topic
            )
            new_kind = None if existing_meta.kind == "habit" else "checkpoint"
            new_status = (
                status
                if status is not None
                else (existing_meta.status or "open")
            )
            body_lines = [
                line
                for line in format_body(summary, content)
                if not TASK_UPDATED_DAY_RE.match(line)
            ]
            body_lines = _merge_preserved_decisions(body_lines, existing_body)
            if today_str > origin_day:
                body_lines.append(f"  - updated: {today_str}")
            facade.writer.update_memory(
                target_memory_id,
                time=hour,
                topic=new_topic,
                body_lines=body_lines,
                proj=normalized_proj,
                task=task,
                kind=new_kind,
                status=new_status,
                importance=max(existing_meta.importance, effective_importance),
                due=due,
                remind_at=remind_at,
                now=now,
            )
            facade._refresh_index(now, changed=target_memory_id)
            return target_memory_id
        closed_before = existing_meta is not None and existing_meta.status in CLOSED_STATUSES
        cont = target_memory_id if existing_meta is not None else None
        return facade.remember(
            topic,
            summary,
            content=content,
            importance=effective_importance,
            now=now,
            proj=proj,
            chat=chat,
            bots=bots,
            task=task,
            cont=cont,
            kind="checkpoint",
            status=status or (None if closed_before else "open"),
            due=due,
            remind_at=remind_at,
        )


def format_task_catalog(
    entries: list[dict],
    *,
    limit: int = 20,
    reference_day: str | None = None,
    max_age_days: int = HOT_TASK_MAX_AGE_DAYS,
) -> str:
    """Render open memory tasks as prompt index lines (phase 1C).

    One line per open task: ``- <task_id>: <title ≤80 chars> [· due ...] ·
    last active <last_day> · bots <a, b> [<latest_memory_id>] — <summary>``.
    Tasks that are overdue or due within a week come first, nearest first,
    however long nobody touched them; then the other rows in the given order.
    Closed (done/cancelled) rows are omitted. When ``reference_day`` is given,
    the other tasks idle longer than ``max_age_days`` (or beyond ``limit``) are
    folded into a single footer line so dormant tasks never bloat the prompt.
    """
    cap = max(0, limit)
    cutoff_day: str | None = None
    if reference_day:
        try:
            ref = date.fromisoformat(reference_day)
            cutoff_day = (ref - timedelta(days=max(0, max_age_days))).isoformat()
        except ValueError:
            cutoff_day = None
    open_rows = [
        entry
        for entry in entries
        if isinstance(entry, dict) and entry.get("status") not in CLOSED_STATUSES
    ]
    near = near_tasks(open_rows, len(open_rows))
    near_ids = {id(entry) for entry in near}
    others = [entry for entry in open_rows if id(entry) not in near_ids]
    active = [
        entry
        for entry in others
        if cutoff_day is None or not entry.get("last_day") or str(entry["last_day"]) >= cutoff_day
    ]
    shown = [*near, *active][:cap]
    lines = [_task_line(entry) for entry in shown]
    hidden_near = max(0, len(near) - cap)
    if hidden_near:
        lines.append(
            f"(+{hidden_near} more tasks due soon or overdue — call memory_search(scope='tasks'))"
        )
    dormant_count = len(open_rows) - len(shown) - hidden_near
    if dormant_count > 0:
        lines.append(
            f"(+{dormant_count} older open tasks — call memory_search(scope='tasks') if user brings them up)"
        )
    return "\n".join(lines)


def _task_line(entry: dict) -> str:
    title = str(entry.get("title", ""))
    if len(title) > 80:
        title = title[:79].rstrip() + "…"
    parts = [f"- {entry.get('task_id', '?')}: {title}"]
    if entry.get("due"):
        parts.append(_due_text(entry))
    if entry.get("remind_at"):
        parts.append(f"reminder {entry['remind_at']}")
    if entry.get("mention"):
        parts.append("mention today")
    parts.append(f"last active {entry.get('last_day', '?')}")
    parts.append(f"bots {', '.join(str(bot) for bot in entry.get('bots') or [])}")
    line = " · ".join(parts)
    latest_id = entry.get("latest_memory_id")
    if isinstance(latest_id, str) and latest_id:
        line += f" [{latest_id}]"
    summary = " ".join(str(entry.get("summary") or "").split())
    if len(summary) > 120:
        summary = summary[:119].rstrip() + "…"
    return f"{line} — {summary}" if summary else line


def _due_text(entry: dict) -> str:
    left = entry["days_left"]
    if left < 0:
        return f"OVERDUE by {-left} day{'s' if left < -1 else ''}, was due {entry['due']}"
    if entry["overdue"]:
        return f"OVERDUE since today, was due {entry['due']}"
    when = "today" if left == 0 else "tomorrow" if left == 1 else f"in {left} days"
    return f"due {entry['due']} ({when})"


def match_open_tasks(
    topic: str, open_tasks: list[dict]
) -> tuple[list[dict], list[dict]]:
    """Return ``(exact_matches, similar_candidates)`` for ``topic`` among ``open_tasks``."""
    target = label_key(topic)
    if not target:
        return [], []
    exact: list[dict] = []
    similar: list[dict] = []
    for entry in open_tasks:
        if not isinstance(entry, dict) or not entry.get("task_id"):
            continue
        title = str(entry.get("title") or "").strip()
        if not title:
            continue
        if label_key(title) == target:
            exact.append(entry)
        elif is_strict_label_overlap(
            topic, title, candidate_extra=str(entry.get("summary") or "")
        ):
            similar.append(entry)
    return exact, similar

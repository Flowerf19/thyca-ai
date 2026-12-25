"""Memory heading grammar for the whole memory stack.

A session line is ``## HH:mm — title`` plus an optional machine comment.
``parse_heading`` returns None only when the line is not a session heading.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from thyca.memories.task_dates import is_day, is_minute

TTL_DAYS = {1: 3, 2: 7, 3: 30, 4: 90, 5: 180}
DEFAULT_IMPORTANCE = 3
HABIT_DEFAULT_IMPORTANCE = 4
TASK_DEFAULT_IMPORTANCE = 5
IMPORTANT_IMPORTANCE = 5
ENTRY_ID_RE = re.compile(r"^[0-9a-f]{8}$")
TASK_ID_RE = re.compile(r"^task-[0-9a-f]{8}$")
TASK_STATUSES = ("open", "done", "cancelled")
CLOSED_STATUSES = ("done", "cancelled")
TASK_KINDS = ("habit", "checkpoint")
EXP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

_HEADING_RE = re.compile(
    r"^##\s+(\d{2}:\d{2})\s*[—\-]\s+(.+?)(?:\s*<!--\s*(.*?)\s*-->)?\s*$"
)
_LEGACY_ID = re.compile(r"(?:^|\s)thyca:([0-9a-f]{8})(?:\s|$)")
_LEGACY_ATTR = re.compile(r"\b(imp|exp)=(\S+)")


@dataclass(frozen=True)
class HeadingMeta:
    time: str
    title: str
    entry_id: str | None = None
    importance: int = DEFAULT_IMPORTANCE
    expires_at: str | None = None
    proj: str | None = None
    chat: str | None = None
    bots: tuple[str, ...] | None = None
    task: str | None = None
    cont: str | None = None
    kind: str | None = None
    status: str | None = None
    habit: str | None = None
    habit_explicit: bool = False
    due: str | None = None
    remind_at: str | None = None
    said: str | None = None
    about_user: bool = False
    private: bool = False
    prof: tuple[str, ...] = ()


def utc_now(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(UTC)
    if now.tzinfo is None:
        return now.replace(tzinfo=UTC)
    return now.astimezone(UTC)


def day(now: datetime | None, tz: ZoneInfo) -> str:
    """Calendar day of ``now`` in ``tz`` (naive reads as wall time in ``tz``).

    The one day computation for active + archived so day boundaries cannot
    drift between the prompt window and the index."""
    moment = now or datetime.now(tz)
    aware = moment.replace(tzinfo=tz) if moment.tzinfo is None else moment.astimezone(tz)
    return aware.date().isoformat()


def read_text_file(path: Path) -> str | None:
    """UTF-8 text of ``path``, or None when missing/not-a-file/a symlink.

    The one memory read policy: symlinks are never followed (treated as
    absent), and undecodable/unreadable files raise (UnicodeDecodeError /
    OSError) for callers to map to their typed errors (F18)."""
    if not path.is_file() or path.is_symlink():
        return None
    return path.read_text(encoding="utf-8")


def format_ts(now: datetime) -> str:
    return utc_now(now).strftime("%Y-%m-%dT%H:%M:%SZ")


def expiry_ts(importance: int, now: datetime | None = None) -> str:
    if importance not in TTL_DAYS:
        raise ValueError(f"importance must be 1..5, got {importance}")
    return format_ts(utc_now(now) + timedelta(days=TTL_DAYS[importance]))


def lifetime_ts(
    task: str | None, status: str | None, importance: int, now: datetime | None = None
) -> str | None:
    """Expiry of an entry that is written or renewed now; None = it never expires.

    An open task stays. A closed one lives as long as the most important note."""
    if task is None:
        return expiry_ts(importance, now)
    if status in CLOSED_STATUSES:
        return expiry_ts(TASK_DEFAULT_IMPORTANCE, now)
    return None


def new_entry_id() -> str:
    return secrets.token_hex(4)


def new_task_id() -> str:
    """System-generated shared task id (phase 1A)."""
    return f"task-{secrets.token_hex(4)}"


def validate_task_meta(
    task: str | None,
    cont: str | None,
    kind: str | None,
    status: str | None,
    habit: str | None,
    habit_explicit: bool = False,
) -> None:
    """Validate one entry's phase-1A task/habit fields (all-or-nothing set).

    Raises ValueError with a specific message on the first violation."""
    if task is not None and (
        not isinstance(task, str) or TASK_ID_RE.fullmatch(task) is None
    ):
        raise ValueError(f"task must match task-<8 hex>, got {task!r}")
    if status is not None and status not in TASK_STATUSES:
        raise ValueError(f"status must be one of {list(TASK_STATUSES)}, got {status!r}")
    if kind is not None and kind not in TASK_KINDS:
        raise ValueError(f"kind must be one of {list(TASK_KINDS)}, got {kind!r}")
    if status is not None and task is None:
        raise ValueError("status requires task")
    if cont is not None:
        if task is None:
            raise ValueError("cont requires task")
        if not isinstance(cont, str) or not cont or "#" not in cont:
            raise ValueError(f"cont must be a memory id, got {cont!r}")
    if kind == "habit" and (not isinstance(habit, str) or not habit.strip()):
        raise ValueError("kind='habit' requires a non-empty habit label")
    if kind == "checkpoint" and task is None:
        raise ValueError("kind='checkpoint' requires task")
    if kind == "checkpoint" and habit is not None:
        raise ValueError("kind='checkpoint' does not take a habit label")
    if habit is not None and kind is None:
        raise ValueError("habit requires kind='habit'")
    if habit is not None:
        if "\n" in habit or "\r" in habit:
            raise ValueError("habit must be a single line")
        if "<!--" in habit:
            raise ValueError("habit must not contain markup")
    if habit_explicit and kind != "habit":
        raise ValueError("habit_explicit requires kind='habit' with a habit label")


def is_session_heading(line: str) -> bool:
    return parse_heading(line) is not None


def iter_session_blocks(
    lines: list[str], path: str
) -> Iterator[tuple[HeadingMeta, str, int, int]]:
    """Yield ``(meta, entry_id, start, end)`` for each session block in order.

    The single scan every markdown mutation/chunk site shares, so duplicate
    explicit ids resolve identically everywhere: callers act on the first
    match and copy the rest verbatim.
    """
    seen: dict[str, int] = {}
    index = 0
    total = len(lines)
    while index < total:
        meta = parse_heading(lines[index])
        if meta is None:
            index += 1
            continue
        end = index + 1
        while end < total and parse_heading(lines[end]) is None:
            end += 1
        seen[meta.title] = seen.get(meta.title, 0) + 1
        yield meta, resolve_entry_id(meta, path, seen[meta.title]), index, end
        index = end


def format_body(summary: str, content: str = "") -> list[str]:
    """One ``- summary`` line plus every content line indented two spaces."""
    lines = [f"- {summary.strip()}"]
    if content:
        lines.extend(f"  {line}" for line in content.splitlines())
    return lines


def parse_heading(line: str) -> HeadingMeta | None:
    match = _HEADING_RE.match(line.rstrip("\r\n"))
    if match is None:
        return None
    time, title, comment = match.group(1), match.group(2).strip(), match.group(3) or ""
    if not title:
        return None
    return HeadingMeta(time=time, title=title, **_parse_comment(comment))


def render_heading(meta: HeadingMeta) -> str:
    if meta.entry_id is None or ENTRY_ID_RE.fullmatch(meta.entry_id) is None:
        raise ValueError(f"render requires 8-hex entry_id, got {meta.entry_id!r}")
    if meta.importance not in TTL_DAYS:
        raise ValueError(f"importance must be 1..5, got {meta.importance}")
    payload: dict[str, object] = {"id": meta.entry_id, "imp": meta.importance}
    if meta.expires_at:
        if EXP_RE.fullmatch(meta.expires_at) is None:
            raise ValueError(f"invalid expires_at {meta.expires_at!r}")
        payload["exp"] = meta.expires_at
    if meta.proj:
        payload["proj"] = meta.proj
    if meta.chat:
        payload["chat"] = meta.chat
    if meta.bots is not None:
        payload["bots"] = list(meta.bots)
    if meta.task is not None:
        payload["task"] = meta.task
    if meta.cont is not None:
        payload["cont"] = meta.cont
    if meta.kind is not None:
        payload["kind"] = meta.kind
    if meta.status is not None:
        payload["status"] = meta.status
    for key in ("due", "remind_at", "said"):
        value = getattr(meta, key)
        if value is not None:
            payload[key] = value
    if meta.about_user:
        payload["about_user"] = True
    elif meta.private:
        payload["about_user"] = False
    if meta.prof:
        payload["prof"] = list(meta.prof)
    if meta.habit is not None:
        payload["habit"] = meta.habit
    if meta.habit_explicit:
        payload["habit_explicit"] = True
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return f"## {meta.time} — {meta.title} <!-- thyca {body} -->\n"


def strip_comment(line: str) -> str:
    meta = parse_heading(line)
    if meta is None:
        return line.rstrip("\r\n")
    return f"## {meta.time} — {meta.title}"


def strip_heading_comments(text: str) -> str:
    lines = text.splitlines()
    ended = text.endswith("\n")
    out = [strip_comment(line) if is_session_heading(line) else line for line in lines]
    result = "\n".join(out)
    if ended and (result or text):
        result += "\n"
    return result


def memory_id(prefix: str, entry_id: str) -> str:
    return f"{prefix}#{entry_id}"


def legacy_entry_id(path: str, title: str, occurrence: int) -> str:
    payload = f"{path}\0{title}\0{occurrence}".encode()
    return hashlib.sha256(payload).hexdigest()[:8]


def resolve_entry_id(meta: HeadingMeta, path: str, occurrence: int) -> str:
    if meta.entry_id is not None:
        return meta.entry_id
    return legacy_entry_id(path, meta.title, occurrence)


VISIBLE_SQL = "forgotten_at IS NULL AND (expires_at IS NULL OR expires_at > ?)"


def is_visible(expires_at: str | None, now: datetime | None = None) -> bool:
    if not expires_at:
        return True
    return expires_at > format_ts(now)


def is_expired(expires_at: str | None, now: datetime | None = None) -> bool:
    return bool(expires_at) and not is_visible(expires_at, now)


def _parse_comment(comment: str) -> dict[str, Any]:
    """Heading fields of a machine comment; what is missing or invalid is left out."""
    raw = comment.strip()
    if raw.startswith("thyca"):
        rest = raw[5:].lstrip()
        if rest.startswith("{"):
            return _from_json(rest)
    return _from_legacy(raw)


def _from_json(blob: str) -> dict[str, Any]:
    try:
        data = json.loads(blob)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}

    def text(key: str, valid: Callable[[str], object]) -> str | None:
        value = data.get(key)
        return value if isinstance(value, str) and valid(value) else None

    kind = text("kind", TASK_KINDS.__contains__)
    prof = data.get("prof")
    if not isinstance(prof, list):
        prof = []
    return {
        "entry_id": text("id", ENTRY_ID_RE.fullmatch),
        "importance": _coerce_imp(data.get("imp")),
        "expires_at": text("exp", EXP_RE.fullmatch),
        "proj": text("proj", bool),
        "chat": text("chat", bool),
        "bots": _coerce_bots(data.get("bots")),
        "task": text("task", TASK_ID_RE.fullmatch),
        "cont": text("cont", lambda value: "#" in value),
        "kind": kind,
        "status": text("status", TASK_STATUSES.__contains__),
        "due": text("due", lambda value: is_day(value) or is_minute(value)),
        "remind_at": text("remind_at", is_minute),
        "said": text("said", is_day),
        "about_user": data.get("about_user") is True,
        "private": data.get("about_user") is False,
        "prof": tuple(
            key for key in prof if isinstance(key, str) and ENTRY_ID_RE.fullmatch(key)
        ),
        "habit": text("habit", str.strip) if kind is not None else None,
        "habit_explicit": data.get("habit_explicit") is True,
    }


def _from_legacy(raw: str) -> dict[str, Any]:
    id_match = _LEGACY_ID.search(raw)
    attrs = dict(_LEGACY_ATTR.findall(raw))
    exp = attrs.get("exp")
    return {
        "entry_id": id_match.group(1) if id_match else None,
        "importance": _coerce_imp(
            int(attrs["imp"]) if "imp" in attrs and attrs["imp"].isdigit() else None
        ),
        "expires_at": exp if exp and EXP_RE.fullmatch(exp) else None,
    }


def _coerce_bots(value: object) -> tuple[str, ...] | None:
    """Bots owner list, or None when absent/invalid (legacy = team)."""
    if value is None:
        return None
    if not isinstance(value, list) or not value:
        return None
    cleaned = [item for item in value if isinstance(item, str) and item and len(item) <= 64]
    return tuple(cleaned) or None


def _coerce_imp(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return DEFAULT_IMPORTANCE
    if value not in TTL_DAYS:
        return DEFAULT_IMPORTANCE
    return value

"""Lasting facts about the user: from marked notes of every bot to one shared profile.

A note marked ``about_user`` is a source of the auto block in the shared
``USER.md``. The model proposes how new facts and present lines go together;
the rules here decide what is written. A present line leaves only for a named
fact that is not older, or when the new line says all of it.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

from thyca.memories.heading import HeadingMeta, is_visible, iter_session_blocks, memory_id
from thyca.memories.other_ledger import polarity_conflict
from thyca.memories.profile import line_hash
from thyca.memories.writer import MemoryWriter

MAX_LINE_CHARS = 300
MAX_FACT_CHARS = 500
_WORD_RE = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class UserNote:
    """One marked entry of a day file."""

    path: Path
    line: int
    memory_id: str
    text: str
    meta: HeadingMeta


@dataclass(frozen=True)
class Fact:
    """Something new for the profile: its source, its words, the day it holds from."""

    source: str
    who: str
    text: str
    day: str
    before: tuple[str, ...] = ()

    @property
    def mark(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()[:16]


@dataclass
class Merged:
    """The checked outcome of one answer."""

    lines: list[str]
    days: dict[str, str]
    handled: set[str] = field(default_factory=set)
    links: dict[str, set[str]] = field(default_factory=dict)
    moved: dict[str, set[str]] = field(default_factory=dict)

    def lines_now(self, source: str, before: Iterable[str]) -> list[str]:
        """The hashes of the lines that hold ``source`` now, when ``before`` held it so far."""
        old = set(before)
        followed = set().union(*(self.moved.get(key, set()) for key in old))
        kept = {line_hash(line) for line in self.lines}
        return sorted((old | followed | self.links.get(source, set())) & kept)


def read_user_notes(writer: MemoryWriter, now: datetime | None = None) -> list[UserNote]:
    """Every marked note that has not expired, straight from the day files."""
    notes: list[UserNote] = []
    for path in writer.day_files():
        lines = writer.read_lines(path)
        if not any('"about_user"' in line for line in lines):
            continue
        seen: set[str] = set()
        for meta, entry, start, end in iter_session_blocks(lines, str(path)):
            first = entry not in seen
            seen.add(entry)
            if first and meta.about_user and meta.task is None and is_visible(meta.expires_at, now):
                notes.append(UserNote(
                    path, start, memory_id(path.stem, entry),
                    _note_text(meta, lines[start + 1 : end]), meta,
                ))
    return notes


def merge_state_path(thyca_dir: Path) -> Path:
    """Where the merge keeps what it did."""
    return thyca_dir / "bots" / "thyca" / "workspace" / "profile_merge.json"


def read_merge_state(path: Path) -> tuple[dict[str, str], dict[str, str], dict[str, list[str]]]:
    """``(marks of the merged sources, day of each line, lines of each source)``; empty when unreadable."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return dict(data["seen"]), dict(data["days"]), dict(data.get("links", {}))
    except (OSError, ValueError, KeyError, TypeError):
        return {}, {}, {}


def _note_text(meta: HeadingMeta, body: list[str]) -> str:
    """Title and words of a note; a habit is its label, not the days it was seen."""
    said = [text for line in body if (text := line.strip().lstrip("-* ").strip())]
    if meta.kind == "habit":
        said = [meta.habit or "", *said[:1]]
    return " ".join(f"{meta.title}: {'; '.join(said)}".split())[:MAX_FACT_CHARS]


def link_notes(writer: MemoryWriter, links: dict[str, set[str]]) -> None:
    """Write into each note the hashes of the profile lines that came from it."""
    changes: dict[Path, dict[int, HeadingMeta]] = {}
    for note in read_user_notes(writer):
        prof = tuple(sorted(links.get(note.memory_id, note.meta.prof)))
        if prof != note.meta.prof:
            changes.setdefault(note.path, {})[note.line] = replace(note.meta, prof=prof)
    for path, headings in changes.items():
        writer.replace_headings(path, headings)


def merge_question(
    present: list[str], days: dict[str, str], facts: list[Fact], own_words: str, bots: str
) -> str:
    """The question to the model: present lines, new facts, and the form of the answer."""
    lines = "\n".join(
        f"L{index} ({days.get(line_hash(line)) or 'day unknown'}): {line}"
        for index, line in enumerate(present, 1)
    )
    numbers = {line_hash(line): f"L{index}" for index, line in enumerate(present, 1)}
    news = "\n".join(
        f"N{index} ({fact.day}, {fact.who}): {fact.text}"
        + "".join(f" [corrects what came from it before: {numbers[key]}]"
                  for key in fact.before if key in numbers)
        for index, fact in enumerate(facts, 1)
    )
    return (
        "Keep the profile of the user up to date. It holds lasting facts about the user: name, "
        "language, health, family, home, work, preferences, long-term goals.\n\n"
        f"PRESENT LINES:\n{lines or '(none)'}\n\n"
        f"NEW FACTS (day, source):\n{news}\n\n"
        f"WHAT THE USER WROTE (always wins; never repeat it):\n{own_words or '(nothing)'}\n\n"
        f"BOTS:\n{bots}\n\n"
        "Answer with one JSON object and nothing else:\n"
        '{"add": [{"line": "...", "from": ["N1"], "replaces": [{"line": "L2", "because": "N1"}]}],'
        ' "same": [{"fact": "N2", "line": "L3"}], "drop": [{"fact": "N3", "reason": "..."}]}\n'
        "RULES:\n"
        "1. Every new fact stands in exactly one of from, same or drop.\n"
        "2. add: one short line with one fact, in the language of the source, without its day. "
        "Facts that mean the same go into one line.\n"
        "3. replaces: only a present line that a new fact contradicts or corrects, or that the new "
        "line says completely. Every other present line stays by itself; do not repeat it.\n"
        "4. same: a present line already says this fact.\n"
        "5. drop: moods, one-time events, secrets and credentials, things that are not about the "
        "user, and what contradicts the words of the user.\n"
        "6. What holds only for one bot or channel keeps its qualifier ('Discord: ...')."
    )


def merge_answer(
    answer: str, present: list[str], days: dict[str, str], facts: list[Fact]
) -> Merged:
    """Apply a model answer by the rules; a ``ValueError`` when it is no answer at all."""
    data = _json_object(answer)
    by_fact = {f"N{index}": fact for index, fact in enumerate(facts, 1)}
    by_line = {f"L{index}": line for index, line in enumerate(present, 1)}
    merged = Merged(lines=list(present), days=dict(days))

    for item in _items(data, "add"):
        line = _clean_line(item.get("line"))
        used = [by_fact[key] for key in _names(item.get("from")) if key in by_fact]
        if line is None or not used:
            continue
        gone = _replaced(item, line, used, by_fact, by_line, merged.days)
        gone = [old for old in gone if old in merged.lines]
        _put(merged, line, gone)
        for old in gone:
            if _still_told(old, line, used):
                merged.moved.setdefault(line_hash(old), set()).add(line_hash(line))
        _settle(merged, used, line)

    for item in _items(data, "same"):
        fact, line = by_fact.get(item.get("fact")), by_line.get(item.get("line"))
        if fact is not None and line is not None and line in merged.lines:
            _settle(merged, [fact], line)

    for item in _items(data, "drop"):
        fact = by_fact.get(item.get("fact"))
        if fact is not None and isinstance(item.get("reason"), str) and item["reason"].strip():
            merged.handled.add(fact.source)
    keys = {line_hash(line) for line in merged.lines}
    merged.days = {key: day for key, day in merged.days.items() if key in keys}
    return merged


def _json_object(answer: str) -> dict:
    start, end = answer.find("{"), answer.rfind("}")
    data = json.loads(answer[start : end + 1]) if 0 <= start < end else None
    if not isinstance(data, dict):
        raise ValueError("the answer holds no JSON object")
    return data


def _items(data: dict, name: str) -> list[dict]:
    items = data.get(name)
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def _names(value: object) -> list[str]:
    return [name for name in value if isinstance(name, str)] if isinstance(value, list) else []


def _clean_line(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    line = " ".join(value.split()).removeprefix("- ").strip()
    usable = line and len(line) <= MAX_LINE_CHARS and "<!--" not in line and not line.startswith("#")
    return line if usable else None


def _replaced(
    item: dict, line: str, used: list[Fact], by_fact: dict[str, Fact],
    by_line: dict[str, str], days: dict[str, str],
) -> list[str]:
    """The present lines that may go for ``line``; one without a valid reason stays."""
    gone: list[str] = []
    for entry in _items(item, "replaces"):
        old, reason = by_line.get(entry.get("line")), by_fact.get(entry.get("because"))
        if old is None or old in gone:
            continue
        newer = reason in used and reason.day >= days.get(line_hash(old), "")
        if newer or _contains(line, old):
            gone.append(old)
    return gone


def _put(merged: Merged, line: str, gone: list[str]) -> None:
    """Write ``line`` where the first line that it replaces stood, else at the end."""
    place = min((merged.lines.index(old) for old in gone), default=len(merged.lines))
    known = {line_hash(present) for present in merged.lines if present not in gone}
    if line_hash(line) not in known:
        merged.lines.insert(place, line)
    merged.lines = [present for present in merged.lines if present == line or present not in gone]


def _settle(merged: Merged, facts: list[Fact], line: str) -> None:
    key = line_hash(line)
    for fact in facts:
        merged.handled.add(fact.source)
        merged.links.setdefault(fact.source, set()).add(key)
        merged.days[key] = max(merged.days.get(key, ""), fact.day)


def _still_told(old: str, line: str, facts: list[Fact]) -> bool:
    """True when ``line`` tells something of ``old`` that none of the new facts says."""
    said = set().union(*(_words(fact.text) for fact in facts))
    return _contains(line, old) or bool((_words(line) & _words(old)) - said)


def _contains(line: str, old: str) -> bool:
    return _words(old) <= _words(line) and not polarity_conflict(old, line)


def _words(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.casefold()))

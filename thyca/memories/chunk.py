"""Chunk markdown into archived leafs. No I/O."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from thyca.core.protocol import estimate_tokens
from thyca.memories.heading import (
    iter_session_blocks,
    memory_id,
    parse_heading,
    strip_comment,
)

_BULLET_RE = re.compile(r"^(\s*)([-*]|\d+\.)\s+")
_SENTENCE_RE = re.compile(r"(?<=[.!?。])\s+")

MAX_LEAF_CHARS = 800
MIN_LEAF_CHARS = 20
# INVARIANT: entries that share an id number their leaves this far apart; an id means the first entry.
ENTRY_STRIDE = 1_000_000
FIRST_ENTRY_SQL = f"leaf_ord <= {ENTRY_STRIDE}"


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    path: str
    source_kind: str
    timeline_day: str | None
    memory_id: str
    memory_title: str
    heading_raw: str
    leaf_ord: int
    line_start: int
    line_end: int
    text_raw: str
    text_norm: str
    content_hash: str
    expires_at: str | None = None
    forgotten_at: str | None = None
    project: str | None = None
    chat_session: str | None = None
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

    @property
    def in_first_entry(self) -> bool:
        """Same rule as ``FIRST_ENTRY_SQL``."""
        return self.leaf_ord <= ENTRY_STRIDE


class Chunker:
    """Split daily ``## HH:mm`` sessions and canonical files into leafs."""

    def chunk_markdown(
        self,
        path: Path | str,
        text: str,
        *,
        source_kind: str,
        timeline_day: str | None,
    ) -> list[Chunk]:
        path_s = str(path)
        sessions = _sessions(text, source_kind, timeline_day, path_s)
        chunks: list[Chunk] = []
        entries: Counter[str] = Counter()
        for session in sessions:
            leaves = _split_long(_merge_short(_leaves(session["body"], session["body_start"])))
            start = entries[session["memory_id"]] * ENTRY_STRIDE + 1
            entries[session["memory_id"]] += bool(leaves)
            for ord_, leaf in enumerate(leaves, start=start):
                raw = leaf["text"]
                norm = self.normalize(raw)
                chunk_id = f"{session['memory_id']}#{ord_}"
                payload = f"{session['heading']}\n{raw}".encode()
                chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        path=path_s,
                        source_kind=source_kind,
                        timeline_day=timeline_day,
                        memory_id=session["memory_id"],
                        memory_title=session["title"],
                        heading_raw=session["heading"],
                        leaf_ord=ord_,
                        line_start=leaf["start"],
                        line_end=leaf["end"],
                        text_raw=raw,
                        text_norm=norm,
                        content_hash=hashlib.sha256(payload).hexdigest(),
                        expires_at=session.get("expires_at"),
                        forgotten_at=session.get("forgotten_at"),
                        project=session.get("project"),
                        chat_session=session.get("chat_session"),
                        bots=session.get("bots"),
                        task=session.get("task"),
                        cont=session.get("cont"),
                        kind=session.get("kind"),
                        status=session.get("status"),
                        habit=session.get("habit"),
                        habit_explicit=bool(session.get("habit_explicit")),
                        due=session.get("due"),
                        remind_at=session.get("remind_at"),
                        said=session.get("said"),
                    )
                )
        return chunks

    @staticmethod
    def normalize(text: str) -> str:
        decomposed = unicodedata.normalize("NFD", text)
        stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
        return stripped.lower().replace("đ", "d")


def _sessions(
    text: str, source_kind: str, timeline_day: str | None, path: str
) -> list[dict]:
    lines = text.splitlines()
    blocks = list(iter_session_blocks(lines, path))
    if not blocks:
        name = Path(path).stem.lower()
        sid = f"canonical#{name}" if source_kind == "canonical" else f"{timeline_day}#legacy"
        return [
            {
                "heading": "",
                "title": "",
                "memory_id": sid,
                "body": text,
                "body_start": 1,
            }
        ]
    sessions: list[dict] = []
    for meta, entry, line_no, end in blocks:
        prefix = timeline_day if source_kind == "daily" else f"canonical#{Path(path).stem.lower()}"
        body = "\n".join(lines[line_no + 1 : end])
        sessions.append(
            {
                "heading": strip_comment(lines[line_no]),
                "title": meta.title,
                "memory_id": memory_id(prefix, entry),
                "body": body,
                "body_start": line_no + 2,
                "expires_at": meta.expires_at,
                "forgotten_at": None,
                "project": meta.proj,
                "chat_session": meta.chat,
                "bots": meta.bots,
                "task": meta.task,
                "cont": meta.cont,
                "kind": meta.kind,
                "status": meta.status,
                "habit": meta.habit,
                "habit_explicit": meta.habit_explicit,
                "due": meta.due,
                "remind_at": meta.remind_at,
                "said": meta.said,
            }
        )
    return sessions


def _leaves(body: str, body_start: int) -> list[dict]:
    lines = body.splitlines()
    result: list[dict] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if line.startswith("```"):
            start = index
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                index += 1
            if index < len(lines):
                index += 1
            block = lines[start:index]
            result.append(
                {
                    "text": "\n".join(block),
                    "start": body_start + start,
                    "end": body_start + index - 1,
                }
            )
            continue
        if _BULLET_RE.match(line):
            start = index
            index += 1
            while index < len(lines) and lines[index].startswith((" ", "\t")) and lines[index].strip():
                index += 1
            block = lines[start:index]
            result.append(
                {
                    "text": "\n".join(block),
                    "start": body_start + start,
                    "end": body_start + index - 1,
                }
            )
            continue
        start = index
        index += 1
        while (
            index < len(lines)
            and lines[index].strip()
            and not lines[index].startswith("```")
            and not _BULLET_RE.match(lines[index])
            and parse_heading(lines[index]) is None
        ):
            index += 1
        block = lines[start:index]
        result.append(
            {
                "text": "\n".join(block),
                "start": body_start + start,
                "end": body_start + index - 1,
            }
        )
    return result


def _merge_short(leaves: list[dict]) -> list[dict]:
    merged: list[dict] = []
    for leaf in leaves:
        if merged and len(merged[-1]["text"].strip()) < MIN_LEAF_CHARS:
            prev = merged[-1]
            prev["text"] = prev["text"] + "\n" + leaf["text"]
            prev["end"] = leaf["end"]
        else:
            merged.append(dict(leaf))
    return merged


def _split_long(leaves: list[dict]) -> list[dict]:
    out: list[dict] = []
    for leaf in leaves:
        text = leaf["text"]
        if len(text) <= MAX_LEAF_CHARS and estimate_tokens(text) <= 256:
            out.append(leaf)
            continue
        parts = [bit for bit in _SENTENCE_RE.split(text) if bit.strip()]
        if len(parts) <= 1:
            parts = text.splitlines() or [text]
        if len(parts) <= 1 and len(text) > MAX_LEAF_CHARS:
            parts = [
                text[index : index + MAX_LEAF_CHARS]
                for index in range(0, len(text), MAX_LEAF_CHARS)
            ]
        starts = [0, *(match.end() for match in re.finditer("\n", text))]

        leaf_start = leaf["start"]

        def line_of(
            offset: int,
            *,
            _leaf_start: int = leaf_start,
            _starts: list[int] = starts,
        ) -> int:
            return _leaf_start + bisect_right(_starts, offset) - 1

        buf = ""
        buf_start = 0
        buf_end = 0
        cursor = 0
        for part in parts:
            at = text.find(part, cursor)
            if at < 0:
                at = cursor
            if not buf:
                buf, buf_start, buf_end = part, at, at + len(part)
            else:
                candidate = f"{buf} {part}".strip()
                if len(candidate) > MAX_LEAF_CHARS or estimate_tokens(candidate) > 256:
                    if buf.strip():
                        out.append(
                            {"text": buf, "start": line_of(buf_start), "end": line_of(buf_end - 1)}
                        )
                    buf, buf_start, buf_end = part, at, at + len(part)
                else:
                    buf, buf_end = candidate, at + len(part)
            cursor = at + len(part)
        if buf.strip():
            out.append(
                {"text": buf, "start": line_of(buf_start), "end": line_of(buf_end - 1)}
            )
    return out

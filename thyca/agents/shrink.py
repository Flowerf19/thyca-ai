"""Mid-turn context guard: in-memory shrink of tool outputs.

Pure policy, no I/O. The loop calls :func:`shrink_stage_messages` before
each think() when ``context_tokens`` is set. Disk keeps full content: we
return new ``Message`` copies, never mutating inputs, so the caller replacing
``stage.messages`` entries leaves ``conversation.messages`` untouched.

Execution pointers come from gateway-attached metadata (``meta["exec_id"]``,
set from the gateway's own tracking) or the original ``tool_read`` call
args — never from ids quoted in output text, where an ``exec<N>`` may be a
doc example. History is always untrusted: after a restart or eviction the
id may be dead, so old rows get honest text instead of a pointer.
"""
from __future__ import annotations

import math
import re
from collections.abc import Collection
from dataclasses import dataclass, replace

from thyca.conversations.runtime.compaction import estimate_tokens as _wire_tokens
from thyca.core.context import BACKSTOP_RATIO as BACKSTOP_RATIO
from thyca.core.protocol import Message, ToolCall

TRIGGER_RATIO = 0.8
TARGET_RATIO = 0.7

REFETCH_HEAD_CHARS = 500
FASTPATH_HEAD_CHARS = 2048
PROTECT_LAST_ROUNDS = 3

_EXEC_ID_RE = re.compile(r"exec\d+")
_SHRUNK_RE = re.compile(r"\n\[shrunk: (\d+) bytes hidden; [^\n]*\]\Z")


def _calls_by_id(messages: list[Message]) -> dict[str, ToolCall]:
    """Original tool calls by id, for correlating results to their calls."""
    return {
        call.id: call
        for message in messages
        if message.role == "assistant" and message.tool_calls
        for call in message.tool_calls
    }


def _live_candidate(
    raw: object, live_exec_ids: Collection[str] | None
) -> str | None:
    """A shape-valid id that is still promiseable, or None."""
    if not isinstance(raw, str) or _EXEC_ID_RE.fullmatch(raw) is None:
        return None
    if live_exec_ids is not None and raw not in live_exec_ids:
        return None
    return raw


def _trusted_exec_id(
    message: Message,
    calls_by_id: dict[str, ToolCall],
    index: int,
    run_start: int,
    live_exec_ids: Collection[str] | None,
) -> str | None:
    """Promiseable execution id for a tool message, or None.

    Sources in order: gateway-attached ``meta["exec_id"]``, then the
    original ``tool_read`` call's ``id`` arg. History (``index < run_start``)
    and error results never promise: the id may be stale, evicted, or never
    have existed. With an unknown live set and no gateway id, a bare
    call-arg id is never promised (zero retention knowledge): delta
    guidance covers that case.
    """
    if index < run_start:
        return None
    meta = message.meta or {}
    if meta.get("is_error"):
        return None
    trusted = _live_candidate(meta.get("exec_id"), live_exec_ids)
    if trusted is not None:
        return trusted
    if live_exec_ids is None and meta.get("exec_id") is None:
        return None
    call = calls_by_id.get(message.tool_call_id or "")
    if call is not None and call.name == "tool_read" and isinstance(
        call.arguments, dict
    ):
        return _live_candidate(call.arguments.get("id"), live_exec_ids)
    return None


def _offered_but_rejected(
    message: Message,
    calls_by_id: dict[str, ToolCall],
    live_exec_ids: Collection[str] | None,
) -> bool:
    """A shape-valid id was offered but rejected by a known live set."""
    if live_exec_ids is None:
        return False
    meta = message.meta or {}
    raw_meta = meta.get("exec_id")
    if (
        isinstance(raw_meta, str)
        and _EXEC_ID_RE.fullmatch(raw_meta) is not None
        and raw_meta not in live_exec_ids
    ):
        return True
    call = calls_by_id.get(message.tool_call_id or "")
    if call is not None and call.name == "tool_read" and isinstance(
        call.arguments, dict
    ):
        raw_arg = call.arguments.get("id")
        if (
            isinstance(raw_arg, str)
            and _EXEC_ID_RE.fullmatch(raw_arg) is not None
            and raw_arg not in live_exec_ids
        ):
            return True
    return False


def estimate_wire_tokens(messages: list[Message], tools_tokens: int = 0) -> int:
    """Round payload estimate: T3 per-message wire tokens + tools schema."""
    return sum(_wire_tokens(message) for message in messages) + tools_tokens


def _msg_round(message: Message) -> int | None:
    round_no = (message.meta or {}).get("round")
    if isinstance(round_no, bool) or not isinstance(round_no, int) or round_no <= 0:
        return None
    return round_no


@dataclass(frozen=True)
class _Source:
    """Where the rest of one result can be read again."""

    exec_id: str | None
    delta: bool
    evicted: bool
    file_read: bool

    @property
    def head_chars(self) -> int:
        if self.exec_id is not None or self.delta or self.evicted:
            return REFETCH_HEAD_CHARS
        return FASTPATH_HEAD_CHARS

    @property
    def tier(self) -> int:
        """Re-fetchable first, delta polls next, fast-path last."""
        if self.exec_id is not None:
            return 0
        return 1 if self.delta or self.evicted else 2

    def pointer(self, hidden: int) -> str:
        if self.exec_id is not None:
            how = f're-read via tool_read id="{self.exec_id}" offset/limit'
        elif self.evicted:
            how = "execution no longer retained"
        elif self.delta:
            how = (
                "re-read retained output via tool_read with offset/limit — "
                "a plain re-read may report no new output"
            )
        elif self.file_read:
            how = "re-read with read offset/limit"
        else:
            how = "re-run the tool if needed"
        return f"[shrunk: {hidden} bytes hidden; {how}]"


def _source(
    message: Message,
    calls_by_id: dict[str, ToolCall],
    index: int,
    run_start: int,
    live_exec_ids: Collection[str] | None,
) -> _Source:
    exec_id = _trusted_exec_id(
        message, calls_by_id, index, run_start, live_exec_ids
    )
    call = calls_by_id.get(message.tool_call_id or "")
    name = call.name if call is not None else None
    plain_poll = (
        exec_id is None
        and name == "tool_read"
        and not (message.meta or {}).get("is_error")
    )
    evicted = plain_poll and _offered_but_rejected(
        message, calls_by_id, live_exec_ids
    )
    return _Source(exec_id, plain_poll and not evicted, evicted, name == "read")


def _cut(content: str, source: _Source, keep: int) -> tuple[str, int] | None:
    """``content`` with only ``keep`` characters of its beginning, plus the
    newly hidden bytes; None when that would not remove anything. A result
    shortened before keeps counting what was already hidden."""
    earlier = _SHRUNK_RE.search(content)
    body = content if earlier is None else content[: earlier.start()]
    if len(body) <= keep:
        return None
    head = body[:keep]
    newly = len(body.encode("utf-8")) - len(head.encode("utf-8"))
    hidden = newly + (0 if earlier is None else int(earlier.group(1)))
    return f"{head}\n{source.pointer(hidden)}", newly


def _fair_cut(
    messages: list[Message],
    group: list[tuple[int, _Source]],
    excess: int,
) -> list[tuple[int, Message, int, int]]:
    """Shorten one round to a shared length: the longest beginning, never
    under ``REFETCH_HEAD_CHARS``, that saves ``excess`` tokens, else that
    floor. Returns ``(index, replacement, saved, hidden)`` rows."""

    def cuts(keep: int) -> list[tuple[int, Message, int, int]]:
        rows = []
        for index, source in group:
            original = messages[index]
            assert isinstance(original.content, str)
            built = _cut(original.content, source, keep)
            if built is None:
                continue
            replacement = replace(original, content=built[0])
            saved = _wire_tokens(original) - _wire_tokens(replacement)
            if saved > 0:
                rows.append((index, replacement, saved, built[1]))
        return rows

    low = REFETCH_HEAD_CHARS
    high = max(len(messages[index].content or "") for index, _ in group)
    while low < high:
        middle = (low + high + 1) // 2
        if sum(row[2] for row in cuts(middle)) >= excess:
            low = middle
        else:
            high = middle - 1
    return cuts(low)


def shrink_stage_messages(
    messages: list[Message],
    *,
    current_round: int,
    context_tokens: int,
    tools_tokens: int = 0,
    run_start: int = 0,
    live_exec_ids: Collection[str] | None = None,
    calibration: float = 1.0,
) -> tuple[list[Message], int, int, int]:
    """Shrink tool outputs until under 70% of cap.

    Returns ``(new_messages, shrunk_count, hidden_bytes, estimate)`` where
    ``estimate`` is the post-shrink **calibrated** wire estimate (for the
    95% backstop). Internal trigger/target math stays in raw units
    against ``cap / calibration`` so this guard and the pre-turn
    compactor cannot drift apart.
    First pass: tool role, not already shrunk, outside the last 3 rounds,
    re-fetchable outputs first (oldest first), delta polls next, fast-path
    last. Second pass, only while still over the 95% backstop: every tool
    result, the protected rounds included, oldest round first and each
    round in fair shares.
    ``run_start`` is the index where this run's own messages begin: history
    before it restarts round numbering every turn, so round-protection would
    misfire there and is skipped — history always shrinks oldest-first, and
    its execution ids are never promised (stale after restart/eviction).
    ``live_exec_ids`` is the gateway's retained id set when known: a trusted
    id outside it is evicted, so it gets honest text, not a pointer.
    """
    factor = (
        min(2.5, max(0.5, float(calibration)))
        if isinstance(calibration, (int, float))
        and not isinstance(calibration, bool)
        and math.isfinite(float(calibration))
        and float(calibration) > 0
        else 1.0
    )
    cap_raw = context_tokens / factor
    estimate = estimate_wire_tokens(messages, tools_tokens)
    if estimate <= int(cap_raw * TRIGGER_RATIO):
        return list(messages), 0, 0, round(estimate * factor)
    calls_by_id = _calls_by_id(messages)
    sources: dict[int, _Source] = {}
    rounds: dict[int, list[tuple[int, _Source]]] = {}
    candidates: list[tuple[int, int]] = []
    for index, message in enumerate(messages):
        if message.role != "tool":
            continue
        content = message.content
        if not isinstance(content, str) or not content:
            continue
        source = _source(message, calls_by_id, index, run_start, live_exec_ids)
        sources[index] = source
        round_no = _msg_round(message) if index >= run_start else None
        rounds.setdefault(round_no or 0, []).append((index, source))
        if (
            round_no is not None
            and 0 <= current_round - round_no < PROTECT_LAST_ROUNDS
        ):
            continue
        if "[shrunk:" not in content:
            candidates.append((source.tier, index))
    candidates.sort()
    shrunk_messages = list(messages)
    hidden_by_index: dict[int, int] = {}
    target = int(cap_raw * TARGET_RATIO)
    for _, index in candidates:
        original = shrunk_messages[index]
        assert isinstance(original.content, str)
        built = _cut(original.content, sources[index], sources[index].head_chars)
        if built is None:
            continue
        text, hidden = built
        replacement = replace(original, content=text)
        saved = _wire_tokens(original) - _wire_tokens(replacement)
        if saved <= 0:
            continue
        shrunk_messages[index] = replacement
        estimate -= saved
        hidden_by_index[index] = hidden
        if estimate < target:
            break
    if round(estimate * factor) > int(context_tokens * BACKSTOP_RATIO):
        for round_no in sorted(rounds):
            excess = estimate - target + 1
            if excess <= 0:
                break
            for index, replacement, saved, hidden in _fair_cut(
                shrunk_messages, rounds[round_no], excess
            ):
                shrunk_messages[index] = replacement
                estimate -= saved
                hidden_by_index[index] = hidden_by_index.get(index, 0) + hidden
    return (
        shrunk_messages,
        len(hidden_by_index),
        sum(hidden_by_index.values()),
        round(estimate * factor),
    )

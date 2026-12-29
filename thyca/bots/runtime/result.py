"""Bot turn result and assistant-meta aggregation."""
from __future__ import annotations

import json
from dataclasses import dataclass as _dataclass

from thyca.bots.usage import is_countable_number, is_stop_status


@_dataclass
class BotTurnResult:
    """One bot turn's reply plus its aggregated assistant-meta totals.

    The app layer stamps these onto the room transcript row so serve
    trace ``by_bot`` and the FE cost grouping see the internal turn's
    real model/usage/cost/latency instead of an unattributed shell."""

    reply: str
    bot_id: str
    span_id: str
    bot_name: str | None = None
    bot_tint: str | None = None
    model: str | None = None
    usage: dict | None = None
    cost_usd: float | None = None
    latency_ms: int | None = None
    requests: int = 0
    rounds: int = 0
    status: str | None = None
    tool_calls: int = 0
    channel: str | None = None
    window_id: str | None = None
    work_id: str | None = None

    def room_meta(self, *, kind: str, trace_id: str | None,
                  parent_span_id: str | None) -> dict:
        meta: dict = {
            "bot_id": self.bot_id,
            "kind": kind,
            "trace_id": trace_id,
            "span_id": self.span_id,
            "parent_span_id": parent_span_id,
        }
        if self.bot_name:
            meta["bot_name"] = self.bot_name
        if self.bot_tint:
            meta["bot_tint"] = self.bot_tint
        if self.model is not None:
            meta["model"] = self.model
        if self.usage is not None:
            meta["usage"] = self.usage
        if self.cost_usd is not None:
            meta["cost_usd"] = self.cost_usd
        if isinstance(self.requests, int) and self.requests >= 0:
            meta["requests"] = self.requests
        if isinstance(self.tool_calls, int) and self.tool_calls >= 0:
            meta["tool_call_count"] = self.tool_calls
        if isinstance(self.rounds, int) and self.rounds >= 0:
            meta["rounds"] = self.rounds
        if self.status is not None:
            meta["status"] = self.status
        if self.latency_ms is not None:
            meta["latency_ms"] = self.latency_ms
        if self.channel:
            meta["channel"] = self.channel
        if self.window_id:
            meta["window_id"] = self.window_id
        if self.work_id:
            meta["work_id"] = self.work_id
        return meta


def _compaction_markers(messages: list) -> int:
    return sum(
        1
        for message in messages
        if getattr(message, "role", None) == "system"
        and str(getattr(message, "content", None) or "").startswith("[compaction: ")
    )


def _aggregate_turn_meta(messages: list) -> tuple[str | None, dict | None, float | None, int | None, int, int]:
    """Sum model/usage/cost/latency over one turn's assistant rows.

    Also counts real model calls and real tool calls: same row set, minus
    context-stop markers (which made no provider call)."""
    model: str | None = None
    usage: dict | None = None
    cost: float | None = None
    latency: int | None = None
    requests = 0
    tool_calls = 0
    for message in messages:
        if getattr(message, "role", None) != "assistant":
            continue
        meta = getattr(message, "meta", None) or {}
        if is_stop_status(meta):
            continue
        if isinstance(meta.get("model"), str) and meta["model"].strip():
            model = meta["model"].strip()
        raw_usage = meta.get("usage")
        if isinstance(raw_usage, dict):
            if usage is None:
                usage = {}
            for key, value in raw_usage.items():
                if is_countable_number(value):
                    usage[key] = usage.get(key, 0) + value
        if isinstance(meta.get("cost_usd"), (int, float)):
            cost = (cost or 0.0) + float(meta["cost_usd"])
        if isinstance(meta.get("latency_ms"), int) and meta["latency_ms"] >= 0:
            latency = (latency or 0) + meta["latency_ms"]
        requests += 1
        calls = getattr(message, "tool_calls", None) or []
        tool_calls += len(calls)
    return model, usage, cost, latency, requests, tool_calls


def _written_tasks(messages: list) -> set[str]:
    """Ids of the tasks that ``memory_task`` calls among ``messages`` have written."""
    calls = {
        call.id
        for message in messages
        for call in message.tool_calls or []
        if call.name == "memory_task"
    }
    written = set()
    for message in messages:
        if message.role != "tool" or message.tool_call_id not in calls:
            continue
        try:
            written.add(json.loads(message.content or "")["task_id"])
        except (ValueError, TypeError, KeyError):
            continue
    return written


def _aggregate_turn_rounds(messages: list) -> int:
    return sum(
        1
        for message in messages
        if getattr(message, "role", None) == "assistant"
        and (getattr(message, "meta", None) or {}).get("kind") == "llm"
        and not is_stop_status(getattr(message, "meta", None) or {})
    )


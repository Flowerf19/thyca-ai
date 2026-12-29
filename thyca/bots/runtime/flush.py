"""Pre-compaction memory flush and checkpoint checks."""
from __future__ import annotations

import inspect

from thyca.agents.compacting import compact_with_llm
from thyca.agents.context_budget import checkpoint_state, is_checkpoint_call
from thyca.agents.shrink import estimate_wire_tokens
from thyca.bots.workspace_context import WorkspaceContextBuilder, overhead_tokens
from thyca.conversations.runtime import calibration_factor
from thyca.conversations.runtime.summary import SUMMARY_MAX_CHARS
from thyca.core.context import BACKSTOP_RATIO
from thyca.core.protocol import Message as _Msg
from thyca.llms.prompt_manager import PromptManager


def _force_compact(
    connect, conversations, model: str, turn_cfg, *, drop_prior: bool = False
) -> dict:
    """Agent-invoked compaction of the current conversation (TURN-CURATE).

    ``LlmSummarizer`` lives under ``thyca.app`` which imports this module,
    so it is imported lazily at call time (mid-turn, all modules loaded).
    """

    from thyca.app.summarizing import LlmSummarizer  # noqa: PLC0415 -- reason: break circular import with app.summarizing

    return compact_with_llm(
        LlmSummarizer(connect),
        conversations,
        model=model,
        pricing=turn_cfg.effective_pricing() or None,
        force=True,
        drop_prior=drop_prior,
    )


def _segment_checkpointed(
    messages,
    context_tokens: int,
    *,
    current_ratio: float = BACKSTOP_RATIO,
) -> bool:
    """True when the agent recorded a fresh checkpoint for the current band.

    A checkpoint written in an earlier lower context band (``stale``) must
    not suppress the pre-compaction memory flush, otherwise post-checkpoint
    work would be lost at compaction. Legacy/unmetered checkpoints without
    token metadata count as fresh only when no later user/assistant turn
    followed them."""
    if context_tokens <= 0:
        return False
    state = checkpoint_state(
        messages,
        context_tokens=context_tokens,
        current_ratio=current_ratio,
    )
    if state == "recorded":
        return True
    if state == "none":
        return False
    start = 0
    for index, message in enumerate(messages):
        if message.role == "system" and (message.content or "").startswith(
            "[compaction: "
        ):
            start = index + 1
    segment = messages[start:]
    latest_has_telemetry = False
    latest_tool_index = -1
    qualifying: dict[str, bool] = {}
    for message in segment:
        if message.role != "assistant" or not message.tool_calls:
            continue
        meta = message.meta or {}
        usage = meta.get("usage")
        has_usage = (
            isinstance(usage, dict)
            and isinstance(usage.get("prompt_tokens"), int)
            and not isinstance(usage.get("prompt_tokens"), bool)
            and usage["prompt_tokens"] > 0
        )
        has_est = (
            isinstance(meta.get("estimate_tokens"), int)
            and not isinstance(meta.get("estimate_tokens"), bool)
            and meta["estimate_tokens"] > 0
        )
        has_telemetry = has_usage or has_est
        for call in message.tool_calls:
            if is_checkpoint_call(call):
                qualifying[call.id] = has_telemetry
    for index, message in enumerate(segment):
        if message.role != "tool":
            continue
        call_id = message.tool_call_id or ""
        if call_id not in qualifying or (message.meta or {}).get("is_error"):
            continue
        latest_has_telemetry = qualifying[call_id]
        latest_tool_index = index
    if latest_tool_index < 0 or latest_has_telemetry:
        return False
    return not any(
        msg.role in ("user", "assistant") for msg in segment[latest_tool_index + 1 :]
    )


async def maybe_memory_flush(
    runtime,
    *,
    conversations,
    turn_cfg,
    card,
    room_id: str,
    wire_text: str,
    group_row,
    retry: bool,
    model: str,
    filtered,
    hot,
) -> bool:
    """Flush memory before compaction when the turn plans to compact."""
    will_compact = False
    if runtime.memory_flush is not None:
        try:

            history = list(conversations.current.messages)
            context_tokens = turn_cfg.effective_limits().contextTokens
            pending_rows = [_Msg(role="user", content=wire_text)]
            if group_row is not None and not retry:
                pending_rows.append(group_row)
            pending = estimate_wire_tokens(pending_rows)
            calibration = calibration_factor(history, model=model)
            _, _tools_tokens = overhead_tokens(tool_schemas=filtered)
            _hot_tokens, _ = overhead_tokens(
                WorkspaceContextBuilder.with_context_budget(
                    hot,
                    messages=history,
                    context_tokens=context_tokens,
                    pending_tokens=pending,
                    calibration=calibration,
                    tools_tokens=_tools_tokens,
                    tool_names=None if filtered is None else {
                        schema.get("function", {}).get("name") for schema in filtered
                    },
                    prompts=PromptManager(runtime._dir),
                ),
                thyca_dir=runtime._dir,
            )
            plan = conversations.compactor.plan(
                history,
                context_tokens,
                hot_tokens=_hot_tokens,
                tools_tokens=_tools_tokens,
                pending_user_tokens=pending,
                calibration=calibration,
                body_chars=SUMMARY_MAX_CHARS,
            )
            will_compact = plan is not None
        except Exception:
            will_compact = False
        if will_compact and not _segment_checkpointed(
            list(conversations.current.messages),
            turn_cfg.effective_limits().contextTokens,
        ):
            try:
                flush_kwargs = {}
                try:
                    params = inspect.signature(
                        runtime.memory_flush).parameters
                    if "room_id" in params or any(
                        p.kind is inspect.Parameter.VAR_KEYWORD
                        for p in params.values()
                    ):
                        flush_kwargs["room_id"] = room_id
                except (TypeError, ValueError):
                    pass
                flushed = runtime.memory_flush(
                    card.bot_id, list(conversations.current.messages),
                    turn_cfg, **flush_kwargs
                )
                if inspect.isawaitable(flushed):
                    await flushed
            except Exception:
                pass
    return will_compact


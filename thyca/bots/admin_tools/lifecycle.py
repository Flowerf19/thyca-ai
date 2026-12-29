"""Bot lifecycle tools: create / pause / delete / restore / edit_card / stop."""
from __future__ import annotations

import inspect
import json
import sys
from dataclasses import replace
from datetime import datetime, timedelta

from thyca.bots.card import (
    AVATAR_VARIANTS,
    BASELINE_BOT_TOOLS,
    BotCard,
    BotMemoryPolicy,
    BotModel,
    with_baseline_tools,
)
from thyca.bots.command_approval import CommandRefused, command_level_of
from thyca.bots.registry import MAX_CHILD_BOTS, MAX_TOTAL_BOTS
from thyca.bots.scheduler import CronError, due, next_run
from thyca.configs import ConfigError, default_config, load
from thyca.configs.coordination import CoordinationError, hold
from thyca.tools.registry import ToolSpec

from .deps import AdminDeps, _deny_child


def _command_grant():
    from thyca.bots.context import current_command_grant  # noqa: PLC0415 -- reason: avoid import cycle at module load

    return current_command_grant()

_LEAP_YEAR = datetime(2024, 1, 1)
_SCHEDULE_FORMAT = (
    "five cron fields, numbers only (no names such as MON, no @daily), "
    "in the local time of the computer that runs Thyca"
)


def _str_list_arg(args: dict, key: str) -> tuple[str, ...]:
    value = args.get(key)
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)) or any(not isinstance(v, str) for v in value):
        raise ValueError(f"{key} must be a list of strings")
    return tuple(value)


def _memory_arg(args: dict) -> BotMemoryPolicy:
    value = args.get("memory")
    if value is None:
        return BotMemoryPolicy()
    if not isinstance(value, dict):
        raise ValueError("memory must be an object {read, write}")
    fields = {}
    for key in ("read", "write"):
        field_value = value.get(key, True)
        if not isinstance(field_value, bool):
            raise ValueError("memory must be an object {read, write}")
        fields[key] = field_value
    return BotMemoryPolicy(**fields)


def _schedule_arg(args: dict) -> str | None:
    """The schedule to save; ``ValueError`` for one that the scheduler cannot read.

    The cron reader stops at the first part that matches, so the bad part of
    ``25,32`` shows on some dates only: every day of a leap year is read."""
    value = args.get("schedule")
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValueError(f"schedule must be a string; want {_SCHEDULE_FORMAT}")
    try:
        first = next_run(value, _LEAP_YEAR)
        if first is not None:
            for days in range(366):
                due(value, first + timedelta(days=days))
    except CronError as exc:
        raise ValueError(f"invalid schedule: {exc}; want {_SCHEDULE_FORMAT}") from exc
    return value


def _build_create_card(
    args: dict, *, suggest_tint=None, suggest_avatar=None
) -> tuple[BotCard | None, str]:
    try:
        explicit_tools = _str_list_arg(args, "tools")
        hidden_tools = _str_list_arg(args, "hidden_tools")
        skills = _str_list_arg(args, "skills")
        memory = _memory_arg(args)
        schedule = _schedule_arg(args)
    except ValueError as exc:
        return None, f"bot_create failed: {exc}"
    avatar = args.get("avatar")
    if avatar == "sun":
        return None, "bot_create failed: avatar 'sun' is reserved for Thyca"
    if avatar is not None and avatar not in AVATAR_VARIANTS:
        return None, (
            "bot_create failed: invalid avatar (want one of "
            + ", ".join(AVATAR_VARIANTS) + ")"
        )
    try:
        card = BotCard(
            bot_id=args["bot_id"],
            name=args["bot_id"],
            role=args.get("role", "Trợ lý"),
            description=args.get("description", ""),
            tint=args.get("tint") or (suggest_tint() if suggest_tint else "blue"),
            avatar=avatar or (suggest_avatar() if suggest_avatar else "mercury"),
            model=BotModel(
                id=args.get("model", "default"),
                thinking=args.get("thinking") if isinstance(args.get("thinking"), str) else None,
            ),
            skills=skills,
            tools=with_baseline_tools(explicit_tools),
            hidden_tools=hidden_tools,
            bash=args.get("bash", "ask"),
            memory=memory,
            schedule=schedule,
            persona=args.get("persona", ""),
        )
    except KeyError as exc:
        return None, f"missing argument: {exc}"
    if not card.description:
        return None, "missing argument: description"
    if card.bash not in ("ask", "allow", "deny"):
        return None, "invalid bash (ask|allow|deny)"
    return card, ""


def compute_call_levels(bots, tool_name: str, args: dict) -> tuple[str, str, str]:
    """Shared (target_bot_id, from_level, to_level) for one lifecycle call."""
    if tool_name == "bot_create":
        card, error = _build_create_card(args)
        if card is None:
            raise ValueError(error)
        return card.bot_id, "deny", command_level_of(card)
    bot_id = args["bot_id"]
    if not isinstance(bot_id, str):
        raise ValueError("bot_id must be a string")
    patch = {k: v for k, v in args.items() if k != "bot_id" and v is not None}
    current = bots.require(bot_id)
    updated = apply_card_edit(current, patch)
    return bot_id, command_level_of(current), command_level_of(updated)


def _create_spec(deps: AdminDeps) -> ToolSpec:
    async def handler(args: dict) -> str:
        denied = _deny_child()
        if denied:
            return denied
        card, error = _build_create_card(
            args,
            suggest_tint=deps.bots.suggest_tint,
            suggest_avatar=deps.bots.suggest_avatar,
        )
        if card is None:
            return error
        from thyca.app.bot_settings import BotSettingsError, check_model_against_config  # noqa: PLC0415 -- reason: break circular import with app.bot_settings

        grant = _command_grant()
        try:
            if grant is not None:
                grant.check_create(card)
            with hold(deps.bots.thyca_dir):
                cfg_path = deps.bots.thyca_dir / "config.json"
                live = load(cfg_path) if cfg_path.exists() else default_config()
                check_model_against_config(live, card.model)
                created = deps.bots.create(
                    card,
                    check_guard=(
                        (lambda: grant.check_create(card)) if grant is not None else None
                    ),
                )
        except BotSettingsError as exc:
            return f"bot_create failed: {exc}"
        except (ConfigError, CoordinationError):
            return "bot_create failed: configuration unavailable, retry later"
        except Exception as exc:
            return f"bot_create failed: {exc}"
        return json.dumps(
            {"ok": True, "bot_id": created.bot_id, "tools": list(created.tools)},
            ensure_ascii=False,
        )

    return ToolSpec(
        name="bot_create",
        description=(
            f"Create a new team bot (Thyca only; team cap: at most {MAX_CHILD_BOTS} "
            f"child bots + thyca = {MAX_TOTAL_BOTS} total, matching the Solar System). "
            "Needs bot_id (a-z, 0-9, hyphens), "
            "role, description; optional model ('default' keeps Settings), "
            "thinking, tint (theme token), avatar (sun|mercury|venus|earth|mars|"
            "jupiter|saturn|uranus|neptune|pluto; 'sun' is reserved for Thyca), "
            "bash (ask|allow|deny), skills, tools, "
            "hidden_tools, memory {read,write}, schedule, persona. "
            f"Every created bot also receives the baseline tools ({', '.join(BASELINE_BOT_TOOLS)}) "
            "unioned with `tools`; hidden_tools still blocks them."
        ),
        parameters={
            "type": "object",
            "properties": {
                "bot_id": {"type": "string"},
                "role": {"type": "string"},
                "description": {"type": "string"},
                "model": {"type": "string"},
                "thinking": {"type": "string"},
                "tint": {"type": "string"},
                "avatar": {"type": "string"},
                "bash": {"type": "string"},
                "skills": {"type": "array", "items": {"type": "string"}},
                "tools": {"type": "array", "items": {"type": "string"}},
                "hidden_tools": {"type": "array", "items": {"type": "string"}},
                "memory": {"type": "object"},
                "schedule": {
                    "type": "string",
                    "description": f"When the bot runs: {_SCHEDULE_FORMAT}.",
                },
                "persona": {"type": "string"},
            },
            "required": ["bot_id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
    )


def _pause_spec(deps: AdminDeps) -> ToolSpec:
    async def handler(args: dict) -> str:
        denied = _deny_child()
        if denied:
            return denied
        try:
            deps.bots.set_paused(args["bot_id"], True)
        except Exception as exc:
            return f"bot_pause failed: {exc}"
        return json.dumps({"ok": True, "bot_id": args["bot_id"], "status": "paused"})

    return ToolSpec(
        name="bot_pause",
        description="Pause a bot (Thyca only). Paused bots leave rooms' rosters readable but never answer.",
        parameters={
            "type": "object",
            "properties": {"bot_id": {"type": "string"}},
            "required": ["bot_id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
    )


def _restore_spec(deps: AdminDeps) -> ToolSpec:
    async def handler(args: dict) -> str:
        denied = _deny_child()
        if denied:
            return denied
        try:
            deps.bots.set_paused(args["bot_id"], False)
        except Exception as exc:
            return f"bot_restore failed: {exc}"
        return json.dumps({"ok": True, "bot_id": args["bot_id"], "status": "active"})

    return ToolSpec(
        name="bot_restore",
        description="Restore a paused bot (Thyca only).",
        parameters={
            "type": "object",
            "properties": {"bot_id": {"type": "string"}},
            "required": ["bot_id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
    )


def _delete_spec(deps: AdminDeps) -> ToolSpec:
    async def handler(args: dict) -> str:
        denied = _deny_child()
        if denied:
            return denied
        bot_id = args["bot_id"]
        pruned: list[str] = []
        dissolved: list[str] = []
        if getattr(deps, "prune_groups_for_bot", None) is not None:
            try:
                prune_result = deps.prune_groups_for_bot(bot_id)
            except Exception as exc:
                return f"bot_delete failed: {exc}"
            pruned = list(prune_result.pruned)
            dissolved = list(prune_result.dissolved)
        try:
            removed = deps.facade_fn().forget_bot_entries(bot_id)
            deps.bots.delete(bot_id)
        except Exception as exc:
            if pruned or dissolved:
                return f"bot_delete failed: {exc} (bot already left {len(pruned) + len(dissolved)} groups)"
            return f"bot_delete failed: {exc}"
        vault = getattr(deps, "vault", None)
        if vault is not None:
            try:
                vault.purge_bot(bot_id)
            except Exception as exc:
                print(
                    f"bot_delete vault purge failed for {bot_id}: {type(exc).__name__}",
                    file=sys.stderr,
                )
        stop_bot_mcp = getattr(deps, "stop_bot_mcp", None)
        if callable(stop_bot_mcp):
            try:
                outcome = stop_bot_mcp(bot_id)
                if inspect.isawaitable(outcome):
                    await outcome
            except Exception as exc:
                print(
                    f"bot_delete mcp teardown failed for {bot_id}: {type(exc).__name__}",
                    file=sys.stderr,
                )
        return json.dumps(
            {"ok": True, "bot_id": bot_id, "private_memories_removed": removed,
             "groups_pruned": len(pruned), "groups_dissolved": len(dissolved)},
            ensure_ascii=False,
        )

    return ToolSpec(
        name="bot_delete",
        description=(
            "Delete a bot (Thyca only): its card, private skills/conversations, and "
            "private memories go; team-promoted memories stay with the team. "
            "The bot also leaves every group; a group left with no "
            "member dissolves (is deleted), while a group with other "
            "members keeps them."
        ),
        parameters={
            "type": "object",
            "properties": {"bot_id": {"type": "string"}},
            "required": ["bot_id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
    )


_EDITABLE_FIELDS = (
    "role", "description", "tint", "avatar", "model", "thinking",
    "skills", "tools", "hidden_tools", "bash", "schedule", "persona",
)


def apply_card_edit(card: BotCard, patch: dict) -> BotCard:
    """Pure card patch used by the bot_create/bot_edit_card tools."""
    unknown = [key for key in patch if key not in _EDITABLE_FIELDS]
    if unknown:
        raise ValueError(f"unknown card field: {unknown[0]}")
    updated = card
    if "role" in patch:
        updated = replace(updated, role=str(patch["role"]))
    if "description" in patch:
        updated = replace(updated, description=str(patch["description"]))
    if "tint" in patch:
        updated = replace(updated, tint=str(patch["tint"]))
    if "avatar" in patch:
        if patch["avatar"] == "sun" and not card.system:
            raise ValueError("avatar 'sun' is reserved for Thyca")
        if patch["avatar"] not in AVATAR_VARIANTS:
            raise ValueError(
                "invalid avatar (want one of " + ", ".join(AVATAR_VARIANTS) + ")"
            )
        updated = replace(updated, avatar=str(patch["avatar"]))
    if "model" in patch or "thinking" in patch:
        model_id = str(patch.get("model", card.model.id if card.model else "default"))
        thinking = patch.get("thinking", card.model.thinking if card.model else None)
        updated = replace(updated, model=BotModel(id=model_id, thinking=thinking))
    for key in ("skills", "tools", "hidden_tools"):
        if key in patch:
            value = patch[key]
            if not isinstance(value, list):
                raise ValueError(f"{key} must be a list of strings")
            updated = replace(updated, **{key: tuple(value)})
    if "bash" in patch:
        if patch["bash"] not in ("ask", "allow", "deny"):
            raise ValueError("invalid bash (ask|allow|deny)")
        updated = replace(updated, bash=patch["bash"])
    if "schedule" in patch:
        updated = replace(updated, schedule=_schedule_arg(patch))
    if "persona" in patch:
        updated = replace(updated, persona=str(patch["persona"]))
    return updated


def _edit_card_spec(deps: AdminDeps) -> ToolSpec:
    async def handler(args: dict) -> str:
        denied = _deny_child()
        if denied:
            return denied
        bot_id = args["bot_id"]
        patch = {k: v for k, v in args.items() if k != "bot_id" and v is not None}
        model_changed = ("model" in patch or "thinking" in patch)
        grant = _command_grant()
        try:
            if grant is not None:
                grant.check_edit(bot_id, patch)
            if model_changed:
                from thyca.app.bot_settings import BotSettingsError, check_model_against_config  # noqa: PLC0415 -- reason: break circular import with app.bot_settings

                try:
                    with hold(deps.bots.thyca_dir):
                        card = deps.bots.require(bot_id)
                        updated = apply_card_edit(card, patch)
                        cfg_path = deps.bots.thyca_dir / "config.json"
                        live = load(cfg_path) if cfg_path.exists() else default_config()
                        current = updated.model if updated.model is not None else BotModel(id="default")
                        check_model_against_config(live, current)
                        deps.bots.update_card(
                            bot_id,
                            updated,
                            model_changed=True,
                            check_guard=(
                                (lambda: grant.check_edit(bot_id, patch))
                                if grant is not None else None
                            ),
                        )
                except BotSettingsError as exc:
                    return f"bot_edit_card failed: {exc}"
                except (ConfigError, CoordinationError):
                    return "bot_edit_card failed: configuration unavailable, retry later"
            else:
                card = deps.bots.require(bot_id)
                updated = apply_card_edit(card, patch)
                deps.bots.update_card(
                    bot_id,
                    updated,
                    model_changed=False,
                    check_guard=(
                        (lambda: grant.check_edit(bot_id, patch))
                        if grant is not None else None
                    ),
                )
        except CommandRefused as exc:
            return str(exc)
        except Exception as exc:
            return f"bot_edit_card failed: {exc}"
        return json.dumps({"ok": True, "bot_id": bot_id}, ensure_ascii=False)

    return ToolSpec(
        name="bot_edit_card",
        description=(
            "Edit a bot's Agent Card (Thyca only; bots cannot self-edit). "
            "Patch any of: role, description, tint, avatar, model, thinking, skills, "
            "tools, hidden_tools, bash, schedule, persona."
        ),
        parameters={
            "type": "object",
            "properties": {
                "bot_id": {"type": "string"},
                "role": {"type": "string"},
                "description": {"type": "string"},
                "tint": {"type": "string"},
                "avatar": {"type": "string"},
                "model": {"type": "string"},
                "thinking": {"type": "string"},
                "skills": {"type": "array"},
                "tools": {"type": "array"},
                "hidden_tools": {"type": "array"},
                "bash": {"type": "string"},
                "schedule": {
                    "type": "string",
                    "description": (
                        f"When the bot runs: {_SCHEDULE_FORMAT}. Empty text removes the schedule."
                    ),
                },
                "persona": {"type": "string"},
            },
            "required": ["bot_id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
    )


def _stop_spec(deps: AdminDeps) -> ToolSpec:
    async def handler(args: dict) -> str:
        denied = _deny_child()
        if denied:
            return denied
        bot_id = args["bot_id"]
        try:
            deps.bots.require(bot_id)
        except Exception as exc:
            return f"bot_stop failed: {exc}"
        pending = deps.runtime._bus.drain(bot_id, include_held=True)
        return json.dumps(
            {"ok": True, "bot_id": bot_id, "queued_dropped": len(pending)},
            ensure_ascii=False,
        )

    return ToolSpec(
        name="bot_stop",
        description=(
            "Stop a bot's queued work (Thyca only): drops its pending A2A "
            "mailbox. (Turns run synchronously in v1; in-flight room turns "
            "are cancelled via the conversation cancel endpoint.)"
        ),
        parameters={
            "type": "object",
            "properties": {"bot_id": {"type": "string"}},
            "required": ["bot_id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=False,
    )

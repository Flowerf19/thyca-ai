"""BE-5: admin tools (Thyca-only), scheduler."""
from __future__ import annotations

import asyncio
import json
import json as _json
import threading
import time
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from test_serve_chat import FakeLLM, _chat

from thyca.app.chat_app import ChatApp
from thyca.bots.admin_tools import (
    ADMIN_TOOL_NAMES,
    AdminDeps,
    apply_card_edit,
    lifecycle,
    register_admin_tools,
    visible_for_bot,
)
from thyca.bots.bus import Bus
from thyca.bots.card import (
    BASELINE_BOT_TOOLS,
    CHILD_AVATAR_VARIANTS,
    TEAM_TINTS,
    BotCard,
    BotCardDoc,
    BotModel,
)
from thyca.bots.card import BotCard as _BotCard
from thyca.bots.registry import BotRegistry
from thyca.bots.registry import BotRegistry as _Registry
from thyca.bots.runtime import BotRuntime, filtered_tool_schemas
from thyca.bots.scheduler import CronError, due, match_field, next_run, tick
from thyca.configs import ModelCfg, ProviderEntry, default_config, load, save
from thyca.configs.coordination import CoordinationError, hold
from thyca.conversations.runtime import ConversationBusy
from thyca.conversations.store.admin import AdminStore
from thyca.llms.llm_base import ChatReply
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.tools.registry import ToolRegistry


def _card(**overrides) -> BotCard:
    base = {"bot_id": "coder", "name": "coder", "role": "Coder",
                "description": "Codes.", "persona": "persona"}
    base.update(overrides)
    return BotCard(**base)


def test_admin_names_shape() -> None:
    assert set(ADMIN_TOOL_NAMES) == {
        "bot_create", "bot_pause", "bot_delete", "bot_restore",
        "bot_edit_card", "bot_delegate", "bot_stop", "group_delete",
    }


def test_admin_handlers_deny_child_bot(tmp_path: Path) -> None:


    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    tool_registry = ToolRegistry()
    register_admin_tools(tool_registry,
                         AdminDeps(registry, BotRuntime(tmp_path, registry, Bus()),
                                   lambda: None))
    assert all(tool_registry.get(name) is not None for name in ADMIN_TOOL_NAMES)
    token = bind_bot_id("coder")
    try:
        for name in ADMIN_TOOL_NAMES:
            spec = tool_registry.get(name)
            args = {"bot_id": "x", "task": "t", "conversation_id": "s"}
            out = asyncio.run(spec.handler(dict(args.items())))
            assert out.startswith("denied:"), name
    finally:
        reset_bot_id(token)


def test_visible_for_bot_hides_admin() -> None:
    schemas = [{"type": "function", "function": {"name": n}}
               for n in ("bot_delegate", "read")]
    assert visible_for_bot(schemas, None) == schemas
    assert visible_for_bot(schemas, "thyca") == schemas
    assert visible_for_bot(schemas, "coder") == [schemas[1]]


def test_apply_card_edit() -> None:
    card = _card()
    updated = apply_card_edit(card, {"role": "Senior", "bash": "deny",
                                     "hidden_tools": ["bash"]})
    assert updated.role == "Senior"
    assert updated.bash == "deny"
    assert updated.hidden_tools == ("bash",)
    try:
        apply_card_edit(card, {"nope": 1})
    except ValueError as exc:
        assert "unknown card field" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def _create_via_tool(tmp_path: Path, args: dict):


    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    tool_registry = ToolRegistry()
    register_admin_tools(tool_registry,
                         AdminDeps(registry, BotRuntime(tmp_path, registry, Bus()),
                                   lambda: None))
    spec = tool_registry.get("bot_create")
    out = _json.loads(asyncio.run(spec.handler(args)))
    assert out["ok"] is True, out
    return registry.require(out["bot_id"]), out


def _schemas(*names: str) -> list[dict]:
    return [{"type": "function", "function": {"name": name}} for name in names]


def test_bot_create_grants_baseline_tools(tmp_path: Path) -> None:

    card, out = _create_via_tool(tmp_path, {
        "bot_id": "helper", "role": "Helper", "description": "Helps.",
    })
    assert set(BASELINE_BOT_TOOLS) <= set(card.tools)
    assert set(out["tools"]) == set(card.tools)
    schemas = _schemas(*BASELINE_BOT_TOOLS, "read", "bash")
    names = [s["function"]["name"] for s in filtered_tool_schemas(schemas, card)]
    assert set(names) == set(BASELINE_BOT_TOOLS)


def test_bot_create_explicit_tools_union_and_hidden_wins(tmp_path: Path) -> None:

    card, _ = _create_via_tool(tmp_path, {
        "bot_id": "helper", "role": "Helper", "description": "Helps.",
        "tools": ["read", "memory_search"],
        "hidden_tools": ["memory_search", "bot_send"],
    })
    assert "read" in card.tools and "memory_note" in card.tools and "memory_task" in card.tools
    schemas = _schemas("bot_send", "memory_note", "memory_task", "memory_search",
                       "memory_get", "read")
    names = [s["function"]["name"] for s in filtered_tool_schemas(schemas, card)]
    assert "read" in names and "memory_note" in names and "memory_task" in names
    assert "memory_search" not in names
    assert "bot_send" not in names


def test_bot_create_memory_policy_still_filters_baseline(tmp_path: Path) -> None:

    card, _ = _create_via_tool(tmp_path, {
        "bot_id": "helper", "role": "Helper", "description": "Helps.",
        "memory": {"read": False, "write": False},
    })
    schemas = _schemas("bot_send", "memory_note", "memory_task", "memory_search",
                       "memory_get")
    names = [s["function"]["name"] for s in filtered_tool_schemas(schemas, card)]
    assert names == ["bot_send"]


def _tooled_registry(tmp_path: Path, models: dict):


    cfg = replace(
        default_config(),
        providers={"alpha": ProviderEntry(baseUrl="https://alpha.invalid/v1", apiKey="k")},
        defaultProvider="alpha",
        defaultModel="m1",
        models={name: ModelCfg(**spec) for name, spec in models.items()},
    )
    save(cfg, tmp_path / "config.json")
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    tool_registry = ToolRegistry()
    register_admin_tools(tool_registry,
                         AdminDeps(registry, BotRuntime(tmp_path, registry, Bus()),
                                   lambda: None))
    return tool_registry


def _run_tool(tool_registry, name: str, args: dict) -> str:

    spec = tool_registry.get(name)
    out = asyncio.run(spec.handler(args))
    try:
        body = _json.loads(out)
        assert body.get("ok") is True, out
        return out
    except (ValueError, AssertionError):
        return out


def test_bot_create_validates_model_against_live_config(tmp_path: Path) -> None:
    tools = _tooled_registry(tmp_path, {"m1": {}})
    ok = _run_tool(tools, "bot_create", {
        "bot_id": "helper", "role": "Helper", "description": "Helps.", "model": "m1",
    })
    assert '"ok": true' in ok
    failed = _run_tool(tools, "bot_create", {
        "bot_id": "ghost", "role": "Ghost", "description": "Haunts.", "model": "nope",
    })
    assert failed == "bot_create failed: unknown model"
    inherited = _run_tool(tools, "bot_create", {
        "bot_id": "plain", "role": "Plain", "description": "Plain."
    })
    assert '"ok": true' in inherited


def test_bot_edit_card_validates_model_changes_only(tmp_path: Path) -> None:

    tools = _tooled_registry(tmp_path, {"m1": {}})
    _run_tool(tools, "bot_create", {
        "bot_id": "helper", "role": "Helper", "description": "Helps.", "model": "m1",
    })
    failed = _run_tool(tools, "bot_edit_card", {"bot_id": "helper", "model": "nope"})
    assert failed == "bot_edit_card failed: unknown model"
    moved = _run_tool(tools, "bot_edit_card", {"bot_id": "helper", "role": "Senior"})
    assert '"ok": true' in moved
    BotRegistry(tmp_path).create(BotCard(
        bot_id="legacy", name="legacy", role="Old", description="Old.",
        persona="p", model=BotModel(id="ghost"),
    ))
    renamed = _run_tool(tools, "bot_edit_card", {"bot_id": "legacy", "role": "New"})
    assert '"ok": true' in renamed

    _Registry(tmp_path).create(_BotCard(
        bot_id="plain-legacy", name="plain-legacy", role="Old", description="Old.",
        persona="p",
    ))
    thinking_only = _run_tool(
        tools, "bot_edit_card", {"bot_id": "plain-legacy", "thinking": "low"})
    assert '"ok": true' in thinking_only


def test_bot_edit_card_model_change_serializes_with_settings_update(tmp_path: Path) -> None:


    tools = _tooled_registry(tmp_path, {"m1": {}, "m2": {}})
    BotRegistry(tmp_path).create(_card(model=BotModel(id="m1", thinking=None)))
    app = ChatApp(tmp_path, load(tmp_path / "config.json"))
    try:
        entered, release = threading.Event(), threading.Event()
        real_apply = lifecycle.apply_card_edit

        def hooked(card, patch):
            entered.set()
            assert release.wait(timeout=10)
            return real_apply(card, patch)

        real_target = lifecycle.apply_card_edit
        lifecycle.apply_card_edit = hooked
        try:
            spec = tools.get("bot_edit_card")
            outcome: dict = {}

            def run_edit() -> None:
                try:
                    outcome["edit"] = asyncio.run(
                        spec.handler({"bot_id": "coder", "thinking": "low"}))
                except Exception as exc:
                    outcome["error"] = exc

            editor = threading.Thread(target=run_edit)
            editor.start()
            try:
                assert entered.wait(timeout=10)
                with pytest.raises(CoordinationError), hold(tmp_path, timeout=0.3):
                    pass
                outcome["settings"] = None

                def run_settings() -> None:
                    try:
                        outcome["settings"] = app.update_bot_settings(
                            "coder", {"model": {"id": "m2", "thinking": None}})
                    except Exception as exc:
                        outcome["settings_error"] = exc

                setter = threading.Thread(target=run_settings)
                setter.start()
                time.sleep(0.3)
            finally:
                release.set()
            editor.join(timeout=20)
            setter.join(timeout=20)
            assert not editor.is_alive() and not setter.is_alive()
            assert "error" not in outcome, outcome.get("error")
            assert "settings_error" not in outcome, outcome.get("settings_error")
            assert json.loads(outcome["edit"])["ok"] is True
            final = BotRegistry(tmp_path).require("coder")
            assert final.model == BotModel(id="m2", thinking=None)
        finally:
            lifecycle.apply_card_edit = real_target
    finally:
        app.shutdown()


def _scheduled_coder(tmp_path: Path) -> tuple[ToolRegistry, BotRegistry]:
    """The real tools of a team with one child bot, ``coder``, that runs on weekdays."""
    tools = _tooled_registry(tmp_path, {"m1": {}})
    registry = BotRegistry(tmp_path)
    registry.create(_card(schedule="0 9 * * 1-5"))
    return tools, registry


def _give_schedule(tools: ToolRegistry, name: str, schedule: object) -> str:
    """Create ``nightly`` with a schedule, or edit role and schedule of ``coder``."""
    args = {
        "bot_create": {"bot_id": "nightly", "description": "Works at night."},
        "bot_edit_card": {"bot_id": "coder", "role": "Senior"},
    }[name]
    return _run_tool(tools, name, {**args, "schedule": schedule})


def _bots_on_disk(tmp_path: Path) -> dict[Path, bytes | None]:
    return {
        path: path.read_bytes() if path.is_file() else None
        for path in (tmp_path / "bots").rglob("*")
    }


@pytest.mark.parametrize("name", ["bot_create", "bot_edit_card"])
@pytest.mark.parametrize(("schedule", "problem"), [
    ("0 9 * * MON-FRI", "bad cron range in 'MON-FRI'"),
    ("0 9 * JAN *", "bad cron number in 'JAN'"),
    ("@daily", "cron needs 5 fields, got '@daily'"),
    ("9:00", "cron needs 5 fields, got '9:00'"),
    ("0 9 * *", "cron needs 5 fields, got '0 9 * *'"),
    ("0 0 9 * * *", "cron needs 5 fields, got '0 0 9 * * *'"),
    ("61 * * * *", "cron value out of range in '61'"),
    ("0 24 * * *", "cron value out of range in '24'"),
    ("0 9 32 * *", "cron value out of range in '32'"),
    ("0 9 * 13 *", "cron value out of range in '13'"),
    ("0 9 * * 8", "cron value out of range in '8'"),
    ("30-10 9 * * *", "cron value out of range in '30-10'"),
    ("*/0 * * * *", "bad cron step in '*/0'"),
    ("0,60 9 * * *", "cron value out of range in '0,60'"),
])
def test_an_unreadable_schedule_is_refused_and_nothing_is_saved(
    tmp_path: Path, name: str, schedule: str, problem: str,
) -> None:
    tools, _registry = _scheduled_coder(tmp_path)
    before = _bots_on_disk(tmp_path)
    answer = _give_schedule(tools, name, schedule)
    assert answer.startswith(f"{name} failed: invalid schedule: {problem}; want five cron fields, ")
    assert _bots_on_disk(tmp_path) == before


@pytest.mark.parametrize("name", ["bot_create", "bot_edit_card"])
@pytest.mark.parametrize("schedules", [
    [f"* * {day},32 * *" for day in range(1, 32)],
    [f"* * * {month},JAN *" for month in range(1, 13)],
    ["* * * 1-11,DEC *", "* * 1-28,32 2 *"],
], ids=["day list", "month list", "bad in December or on 29 February only"])
def test_a_bad_part_behind_a_good_one_is_refused_on_every_date(
    tmp_path: Path, name: str, schedules: list[str],
) -> None:
    """The cron reader stops at the first part that matches: on some dates it reads these."""
    tools, _registry = _scheduled_coder(tmp_path)
    before = _bots_on_disk(tmp_path)
    refusal = f"{name} failed: invalid schedule: "
    accepted = [
        schedule for schedule in schedules
        if not _give_schedule(tools, name, schedule).startswith(refusal)
    ]
    assert accepted == []
    assert _bots_on_disk(tmp_path) == before


def test_an_unreadable_schedule_stops_a_model_change_as_well(tmp_path: Path) -> None:
    tools, _registry = _scheduled_coder(tmp_path)
    before = _bots_on_disk(tmp_path)
    answer = _run_tool(
        tools, "bot_edit_card", {"bot_id": "coder", "model": "m1", "schedule": "@daily"})
    assert answer.startswith("bot_edit_card failed: invalid schedule: cron needs 5 fields")
    assert _bots_on_disk(tmp_path) == before


@pytest.mark.parametrize("name", ["bot_create", "bot_edit_card"])
@pytest.mark.parametrize("schedule", [
    5, 0, True, False, ["0 9 * * *"], [], {"cron": "0 9 * * *"}, {},
])
def test_a_schedule_that_is_not_text_is_refused_by_both_tools_alike(
    tmp_path: Path, name: str, schedule: object,
) -> None:
    tools, _registry = _scheduled_coder(tmp_path)
    before = _bots_on_disk(tmp_path)
    answer = _give_schedule(tools, name, schedule)
    assert answer.startswith(f"{name} failed: schedule must be a string; want five cron fields, ")
    assert _bots_on_disk(tmp_path) == before


@pytest.mark.parametrize(
    ("name", "bot_id"), [("bot_create", "nightly"), ("bot_edit_card", "coder")])
@pytest.mark.parametrize("schedule", [
    "30 8 * * *", "*/15 8-18 * * 1-5", "0  9 1,15 * 7", "0 0 29 2 *", "0 0 30 2 *",
])
def test_a_readable_schedule_is_saved_as_given_even_if_it_never_comes(
    tmp_path: Path, name: str, bot_id: str, schedule: str,
) -> None:
    tools, registry = _scheduled_coder(tmp_path)
    assert json.loads(_give_schedule(tools, name, schedule))["ok"] is True
    assert registry.require(bot_id).schedule == schedule


def test_a_missing_schedule_changes_nothing_and_an_empty_one_clears(tmp_path: Path) -> None:
    tools, registry = _scheduled_coder(tmp_path)
    for bot_id, extra in (("plain", {}), ("null", {"schedule": None}), ("empty", {"schedule": ""})):
        created = _run_tool(tools, "bot_create", {"bot_id": bot_id, "description": "D.", **extra})
        assert json.loads(created)["ok"] is True
        assert registry.require(bot_id).schedule is None
    for patch, schedule in (
        ({"role": "Senior"}, "0 9 * * 1-5"),
        ({"role": "Senior", "schedule": None}, "0 9 * * 1-5"),
        ({"schedule": ""}, None),
    ):
        edited = _run_tool(tools, "bot_edit_card", {"bot_id": "coder", **patch})
        assert json.loads(edited)["ok"] is True
        assert registry.require("coder").schedule == schedule


def test_a_card_on_disk_with_an_unreadable_schedule_can_still_be_edited(tmp_path: Path) -> None:
    tools, registry = _scheduled_coder(tmp_path)
    card_file = registry.bot_dir("coder") / "TWIN.md"
    text = card_file.read_text(encoding="utf-8")
    assert "schedule: 0 9 * * 1-5\n" in text
    card_file.write_text(text.replace("0 9 * * 1-5", "0 9 * * MON-FRI"), encoding="utf-8")
    for patch in ({"role": "Senior"}, {"thinking": "low"}):
        edited = _run_tool(tools, "bot_edit_card", {"bot_id": "coder", **patch})
        assert json.loads(edited)["ok"] is True
    card = registry.require("coder")
    assert (card.role, card.schedule) == ("Senior", "0 9 * * MON-FRI")
    assert card.model == BotModel(id="default", thinking="low")
    repaired = _run_tool(tools, "bot_edit_card", {"bot_id": "coder", "schedule": "0 9 * * 1-5"})
    assert json.loads(repaired)["ok"] is True
    assert registry.require("coder").schedule == "0 9 * * 1-5"


def test_both_tools_tell_the_model_which_schedule_format_is_wanted(tmp_path: Path) -> None:
    tools, _registry = _scheduled_coder(tmp_path)
    wanted = (
        "When the bot runs: five cron fields, numbers only (no names such as MON, "
        "no @daily), in the local time of the computer that runs Thyca."
    )
    for name, removal in (
        ("bot_create", ""), ("bot_edit_card", " Empty text removes the schedule."),
    ):
        parameter = tools.get(name).parameters["properties"]["schedule"]
        assert parameter == {"type": "string", "description": wanted + removal}


def test_cron_matcher() -> None:
    assert match_field("*", 7, 0, 59) is True
    assert match_field("*/15", 30, 0, 59) is True
    assert match_field("*/15", 31, 0, 59) is False
    assert match_field("9-17", 12, 0, 23) is True
    assert match_field("9,12,15", 12, 0, 23) is True
    try:
        match_field("nope", 1, 0, 59)
    except CronError:
        pass
    else:
        raise AssertionError("expected CronError")


def test_due_minute_precision() -> None:
    now = datetime(2026, 8, 3, 9, 30)
    assert due("30 9 * * *", now) is True
    assert due("31 9 * * *", now) is False
    assert due("* * * * *", now) is True
    assert due(None, now) is False
    assert due("30 9 * * 1", now) is True
    assert due("30 9 * * 2", now) is False
    assert due("30 9 * * 0", now) is False
    sunday = datetime(2026, 8, 2, 9, 30)
    assert due("30 9 * * 0", sunday) is True
    assert due("30 9 * * 7", sunday) is True
    assert due("30 9 15 * 1", now) is True
    assert due("30 9 15 * 1", datetime(2026, 9, 15, 9, 30)) is True
    assert due("30 9 15 * 1", datetime(2026, 9, 16, 9, 30)) is False
    try:
        due("0 9 * *", now)
    except CronError:
        pass
    else:
        raise AssertionError("expected CronError")


@pytest.mark.parametrize(("schedule", "after", "expected"), [
    ("0 9 * * *", datetime(2026, 8, 3, 8, 59), datetime(2026, 8, 3, 9, 0)),
    ("0 9 * * *", datetime(2026, 8, 3, 9, 0), datetime(2026, 8, 4, 9, 0)),
    ("0 9 * * *", datetime(2026, 8, 3, 9, 0, 30), datetime(2026, 8, 4, 9, 0)),
    ("*/15 * * * *", datetime(2026, 8, 3, 9, 31), datetime(2026, 8, 3, 9, 45)),
    ("*/15 * * * *", datetime(2026, 8, 3, 9, 45), datetime(2026, 8, 3, 10, 0)),
    ("0 9 * * 1", datetime(2026, 8, 3, 8, 0), datetime(2026, 8, 3, 9, 0)),
    ("0 9 * * 1", datetime(2026, 8, 3, 9, 0), datetime(2026, 8, 10, 9, 0)),
    ("0 9 * * 7", datetime(2026, 8, 3, 9, 0), datetime(2026, 8, 9, 9, 0)),
    ("30 9 15 * 1", datetime(2026, 9, 14, 9, 30), datetime(2026, 9, 15, 9, 30)),
    ("30 9 15 * 1", datetime(2026, 9, 15, 9, 30), datetime(2026, 9, 21, 9, 30)),
    ("0 9 * * *", datetime(2026, 8, 31, 9, 0), datetime(2026, 9, 1, 9, 0)),
    ("0 0 31 * *", datetime(2026, 8, 31, 0, 0), datetime(2026, 10, 31, 0, 0)),
    ("* * * * *", datetime(2026, 12, 31, 23, 59), datetime(2027, 1, 1, 0, 0)),
    ("0 0 29 2 *", datetime(2026, 8, 3, 9, 30), datetime(2028, 2, 29, 0, 0)),
    ("0 0 29 2 *", datetime(2096, 2, 29, 0, 0), datetime(2104, 2, 29, 0, 0)),
    ("0 0 30 2 *", datetime(2026, 8, 3, 9, 30), None),
    (None, datetime(2026, 8, 3, 9, 30), None),
])
def test_next_run(schedule: str | None, after: datetime, expected: datetime | None) -> None:
    assert next_run(schedule, after) == expected


def test_next_run_keeps_the_timezone_of_the_start() -> None:
    zone = ZoneInfo("Asia/Ho_Chi_Minh")
    found = next_run("0 9 * * *", datetime(2026, 8, 3, 9, 0, tzinfo=zone))
    assert found == datetime(2026, 8, 4, 9, 0, tzinfo=zone)
    assert found.tzinfo is zone


@pytest.mark.parametrize("schedule", ["0 9 * *", "61 * * * *"])
def test_next_run_raises_the_same_error_as_due(schedule: str) -> None:
    now = datetime(2026, 8, 3, 9, 30)
    with pytest.raises(CronError) as from_due:
        due(schedule, now)
    with pytest.raises(CronError) as from_next_run:
        next_run(schedule, now)
    assert str(from_next_run.value) == str(from_due.value)


@pytest.mark.parametrize("schedule", [
    "* * * * *", "*/15 * * * *", "0 9 * * *", "5,35 8-17/3 * * *", "59 23 * * *",
    "0 9-17 * * 1-5", "30 9 5 * 4", "0 7 * * 0", "15 10 4 8 *", "0 0 1 1 *",
])
def test_next_run_is_the_first_minute_that_is_due(schedule: str) -> None:
    start = datetime(2026, 8, 3, 9, 30, 12)
    found = next_run(schedule, start)
    assert found is not None and due(schedule, found) is True
    minute = datetime(2026, 8, 3, 9, 31)
    stop = min(found, minute + timedelta(days=3))
    while minute < stop:
        assert due(schedule, minute) is False, minute
        minute += timedelta(minutes=1)


class _TickApp:
    """Counts sweeps and scheduled turns; the room of ``busy`` is always taken."""

    def __init__(self, *cards: BotCard) -> None:
        self.sweeps: list[str] = []
        self.turns: list[tuple[str, str]] = []
        self.vault = SimpleNamespace(sweep_expired=lambda: self.sweeps.append("vault") or {})
        self._bots = SimpleNamespace(list=lambda: [BotCardDoc(card, ok=True) for card in cards])

    def sweep_idle_conversations(self, idle_s: int) -> dict:
        self.sweeps.append(f"idle {idle_s}")
        return {}

    def scheduled_turn(self, bot_id: str, text: str) -> dict:
        self.turns.append((bot_id, text))
        if bot_id == "busy":
            raise ConversationBusy(bot_id)
        return {"conversation_id": f"dm-{bot_id}", "reply": "done"}


def test_tick_with_a_given_time_looks_at_that_minute_only() -> None:
    app = _TickApp(
        _card(bot_id="before", schedule="29 9 * * *"),
        _card(bot_id="then", schedule="30 9 * * *"),
        _card(bot_id="after", schedule="31 9 * * *"),
    )
    report = tick(app, now=datetime(2026, 8, 3, 9, 30, 59))
    assert report == {
        "swept": {}, "vault": {}, "skipped": [],
        "fired": [{"bot_id": "then", "room": "dm-then", "reply": "done"}],
    }


def test_tick_applies_every_rule_once_for_all_minutes_of_a_pass() -> None:
    app = _TickApp(
        _card(bot_id="busy", schedule="* * * * *"),
        _card(bot_id="every-minute", schedule="* * * * *"),
        _card(bot_id="last-minute", schedule="31 9 * * *"),
        _card(bot_id="later", schedule="32 9 * * *"),
        _card(bot_id="paused", schedule="* * * * *", paused=True),
        _card(bot_id="unreadable", schedule="61 * * * *"),
    )
    report = tick(app, minutes=[datetime(2026, 8, 3, 9, minute) for minute in (29, 30, 31)])
    assert [fired["bot_id"] for fired in report["fired"]] == ["every-minute", "last-minute"]
    assert report["skipped"] == [
        "busy: room busy", "unreadable: cron value out of range in '61'",
    ]
    assert app.turns == [
        (bot_id, f"[scheduled {schedule}] Đến giờ làm việc định kỳ. "
                 "Thực hiện nhiệm vụ thường lệ của bạn rồi báo cáo ngắn gọn.")
        for bot_id, schedule in (
            ("busy", "* * * * *"), ("every-minute", "* * * * *"), ("last-minute", "31 9 * * *"),
        )
    ]
    assert app.sweeps == ["vault", "idle 900"]


def test_tick_without_a_new_minute_only_sweeps() -> None:
    app = _TickApp(_card(schedule="* * * * *"))
    report = tick(app, minutes=[])
    assert report == {"swept": {}, "vault": {}, "fired": [], "skipped": []}
    assert app.sweeps == ["vault", "idle 900"]


def test_suggest_tint_picks_least_used_and_create_uses_it(tmp_path: Path) -> None:


    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    tool_registry = ToolRegistry()
    register_admin_tools(tool_registry,
                         AdminDeps(registry, BotRuntime(tmp_path, registry, Bus()),
                                   lambda: None))
    create = tool_registry.get("bot_create")

    async def make(bot_id: str, **extra) -> str:
        out = await create.handler(
            {"bot_id": bot_id, "role": "R", "description": "D.", **extra})
        assert json.loads(out)["ok"], out
        return registry.require(bot_id).tint

    first = asyncio.run(make("twin-a"))
    second = asyncio.run(make("twin-b"))
    assert first in TEAM_TINTS and second in TEAM_TINTS
    assert first != "accent", "accent is Thyca's; a fresh twin must differ"
    assert second != first, "consecutive creations spread across the palette"
    explicit = asyncio.run(make("twin-c", tint="ink"))
    assert explicit == "ink", "an explicit tint always wins over the suggestion"


def test_bot_create_avatar_suggestion_and_explicit(tmp_path: Path) -> None:


    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    tool_registry = ToolRegistry()
    register_admin_tools(tool_registry,
                         AdminDeps(registry, BotRuntime(tmp_path, registry, Bus()),
                                   lambda: None))
    create = tool_registry.get("bot_create")

    async def make(bot_id: str, **extra) -> str:
        out = await create.handler(
            {"bot_id": bot_id, "role": "R", "description": "D.", **extra})
        assert json.loads(out)["ok"], out
        return registry.require(bot_id).avatar

    first = asyncio.run(make("twin-a"))
    second = asyncio.run(make("twin-b"))
    assert first in CHILD_AVATAR_VARIANTS and second in CHILD_AVATAR_VARIANTS
    assert first != second, "consecutive creations spread across Solar planets"
    assert asyncio.run(make("twin-c", avatar="saturn")) == "saturn"
    out = asyncio.run(create.handler(
        {"bot_id": "twin-d", "role": "R", "description": "D.", "avatar": "sun"}))
    assert "reserved for Thyca" in out
    assert not registry.exists("twin-d")
    legacy = asyncio.run(create.handler(
        {"bot_id": "twin-e", "role": "R", "description": "D.", "avatar": "single-flag"}))
    assert "invalid avatar" in legacy
    assert not registry.exists("twin-e")


def test_bot_create_enforces_solar_system_nine_child_limit(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    tool_registry = ToolRegistry()
    register_admin_tools(
        tool_registry,
        AdminDeps(registry, BotRuntime(tmp_path, registry, Bus()), lambda: None),
    )
    create = tool_registry.get("bot_create")
    assert create is not None
    assert "9 child bots" in create.description

    assigned: list[str] = []
    for idx in range(1, 10):
        out = asyncio.run(
            create.handler(
                {"bot_id": f"planet-{idx}", "role": "Planet", "description": f"Planet {idx}."}
            )
        )
        assert json.loads(out)["ok"] is True, out
        assigned.append(registry.require(f"planet-{idx}").avatar or "")
    assert set(assigned) == set(CHILD_AVATAR_VARIANTS)

    blocked = asyncio.run(
        create.handler(
            {"bot_id": "planet-10", "role": "Extra", "description": "Should be rejected."}
        )
    )
    assert blocked.startswith("bot_create failed: bot limit reached:")
    assert "9 child bots" in blocked
    assert not registry.exists("planet-10")


def test_group_delete_hidden_from_child_and_denies_child() -> None:
    schemas = [
        {"type": "function", "function": {"name": "group_delete"}},
        {"type": "function", "function": {"name": "read"}},
    ]
    assert visible_for_bot(schemas, "coder") == [schemas[1]]
    assert visible_for_bot(schemas, "thyca") == schemas


def test_group_delete_tool_via_chatapp(tmp_path: Path) -> None:



    app = _chat(tmp_path, FakeLLM(ChatReply(content="pong")))
    try:
        app._bots.create(BotCard(bot_id="coder", name="coder", role="Coder", description="Codes.", persona="You code."))
        app._bots.create(BotCard(bot_id="helper", name="helper", role="Helper", description="Helps.", persona="You help."))
        group = app.create(bots=["coder", "helper"])
        app.turn(group["conversation_id"], "hi")
        spec = app._registry.get("group_delete")
        assert spec is not None
        dm = app.bot_dm("coder")
        refused = asyncio.run(spec.handler({"group_id": dm["conversation_id"]}))
        assert "failed" in refused and "not a group" in refused, refused
        token = bind_bot_id("coder")
        try:
            denied = asyncio.run(spec.handler({"group_id": group["conversation_id"]}))
            assert denied.startswith("denied:")
        finally:
            reset_bot_id(token)
        app._turns.claim(group["conversation_id"])
        try:
            busy = asyncio.run(spec.handler({"group_id": group["conversation_id"]}))
            assert "failed" in busy and "busy" in busy
            assert group["conversation_id"] in {row.ref.id for row in AdminStore(tmp_path).list(limit=5000)[0]}
        finally:
            app._turns.release(group["conversation_id"])
        ok = _json.loads(asyncio.run(spec.handler({"group_id": group["conversation_id"]})))
        assert ok["ok"] is True and ok["group_id"] == group["conversation_id"]
        assert group["conversation_id"] not in {row.ref.id for row in AdminStore(tmp_path).list(limit=5000)[0]}
    finally:
        app.shutdown()


def test_bot_delete_prunes_and_dissolves_empty_group(tmp_path: Path) -> None:



    app = _chat(tmp_path, FakeLLM(ChatReply(content="pong")))
    try:
        app._bots.create(BotCard(bot_id="coder", name="coder", role="Coder", description="Codes.", persona="You code."))
        app._bots.create(BotCard(bot_id="helper", name="helper", role="Helper", description="Helps.", persona="You help."))
        group = app.create(bots=["coder", "helper"])
        app.turn(group["conversation_id"], "hi")
        prune_spec = app._registry.get("bot_delete")
        assert prune_spec is not None
        app._turns.claim(group["conversation_id"])
        try:
            busy = asyncio.run(prune_spec.handler({"bot_id": "coder"}))
            assert "failed" in busy and "busy" in busy, busy
            assert app._bots.exists("coder")
            assert app.room_bots(group["conversation_id"]) == ["coder", "helper"]
        finally:
            app._turns.release(group["conversation_id"])
        ok = _json.loads(asyncio.run(prune_spec.handler({"bot_id": "coder"})))
        assert ok["ok"] is True and ok["groups_pruned"] == 1 and ok["groups_dissolved"] == 0
        assert not app._bots.exists("coder")
        assert app.room_bots(group["conversation_id"]) == ["helper"]
        app._turns.claim(group["conversation_id"])
        try:
            busy_dissolve = asyncio.run(prune_spec.handler({"bot_id": "helper"}))
            assert "failed" in busy_dissolve and "busy" in busy_dissolve, busy_dissolve
            assert app._bots.exists("helper")
            assert app.room_bots(group["conversation_id"]) == ["helper"]
        finally:
            app._turns.release(group["conversation_id"])
        gone = _json.loads(asyncio.run(prune_spec.handler({"bot_id": "helper"})))
        assert gone["ok"] is True and gone["groups_pruned"] == 0 and gone["groups_dissolved"] == 1, gone
        assert not app._bots.exists("helper")
        assert group["conversation_id"] not in {row.ref.id for row in AdminStore(tmp_path).list(limit=5000)[0]}
        try:
            app.get_payload(group["conversation_id"])
        except Exception:
            pass
        else:
            raise AssertionError("expected dissolved group to be unreadable")
    finally:
        app.shutdown()

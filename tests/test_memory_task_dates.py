"""Due dates and reminder times of a task, and the one mention a day.

Real day files and a real app; only the model is scripted.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from memory_world import (
    START,
    TASK,
    TZ,
    Model,
    call,
    card,
    headings,
    open_app,
    open_memory,
    task_lines,
    write_day,
)

from thyca.bots.card import BotCard
from thyca.configs import load, save
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.memories.task_dates import check_due, check_remind_at
from thyca.memories.task_ledger import format_task_catalog


def on_day(days: int, clock: str = "", tz: ZoneInfo = TZ) -> str:
    day = (datetime.now(tz).date() + timedelta(days=days)).isoformat()
    return f"{day}T{clock}" if clock else day


async def new_task(facade, title: str = "Nộp hồ sơ", bot: str = "thyca", chat: str = "dm-1",
                   **dates) -> dict:
    return json.loads(await call(facade, "memory_task", bot=bot, chat=chat, topic=title,
                                 summary=f"bước đầu của {title}", force_new=True, **dates))


def seed(root: Path, *rows: tuple[str, str, dict]) -> None:
    """A day file of yesterday with one open card per ``(task id, title, dates)``."""
    write_day(root, on_day(-1), "".join(
        card("09:00", title, f"bước đầu của {title}", id=task[-8:], imp=4, bots=["thyca"],
             task=task, kind="checkpoint", status="open", **dates)
        for task, title, dates in rows))


def user_turn(app, model: Model, bot: str = "thyca", text: str = "chào bạn") -> list[str]:
    app.turn(app.bot_dm(bot)["conversation_id"], text)
    return task_lines(model.prompts[-1])


async def test_dates_are_saved_shown_changed_and_cleared(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    due, remind = on_day(20), on_day(19, "08:30")
    made = await new_task(facade, due=due, remind_at=remind)
    assert (made["due"], made["remind_at"]) == (due, remind)
    assert made["now"].endswith(" Asia/Ho_Chi_Minh") and on_day(0) in made["now"]
    found = json.loads(await call(facade, "memory_search", scope="tasks"))
    row = found["tasks"][0]
    assert (row["due"], row["remind_at"], row["days_left"], row["overdue"]) == (due, remind, 20, False)
    assert "said" not in row and on_day(0) in found["now"]

    kept = json.loads(await call(facade, "memory_task", task=made["task_id"],
                                 topic="Nộp hồ sơ", summary="đã có ảnh"))
    assert (kept["due"], kept["remind_at"]) == (due, remind)
    moved = json.loads(await call(facade, "memory_task", task=made["task_id"], topic="Nộp hồ sơ",
                                  summary="lùi lại", due=on_day(30, "17:00")))
    assert (moved["due"], moved["remind_at"]) == (on_day(30, "17:00"), remind)
    cleared = json.loads(await call(facade, "memory_task", task=made["task_id"], topic="Nộp hồ sơ",
                                    summary="không gấp nữa", due="", remind_at=" "))
    assert "due" not in cleared and "remind_at" not in cleared
    row = open_memory(tmp_path).tasks()["tasks"][0]
    assert (row["due"], row["remind_at"], row["days_left"], row["overdue"]) == (None, None, None, False)


@pytest.mark.parametrize("value", [
    "2027-02-29", "2027-13-01", "27-01-01", "2027-1-5", "ngày mai", "2027-01-05T24:00",
    "2027-01-05T09:00:00", "2027-01-05T09:00Z", "2027-01-05 09:00", "2027-01-05T", "٢٠٢٧-01-05"])
async def test_a_date_that_is_not_real_is_refused(tmp_path: Path, value: str) -> None:
    facade = open_memory(tmp_path)
    for field in ("due", "remind_at"):
        with pytest.raises(ValueError, match=f"{field} must be a real day .*now is "):
            await new_task(facade, **{field: value})
    assert headings(tmp_path) == {}


async def test_wrong_kinds_and_past_reminders_are_refused(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    with pytest.raises(ValueError, match="due must be a string"):
        await new_task(facade, due=20270105)
    with pytest.raises(ValueError, match="remind_at must be a real day with a time"):
        await new_task(facade, remind_at=on_day(1))
    with pytest.raises(ValueError, match=r"is already over; now is \w{3} "):
        await new_task(facade, remind_at=on_day(-1, "23:59"))
    assert headings(tmp_path) == {}
    made = await new_task(facade, due=on_day(-3))
    path = next((tmp_path / "memory").glob("*.md"))
    before = path.read_bytes()
    with pytest.raises(ValueError, match="already over"):
        await call(facade, "memory_task", task=made["task_id"], topic="Nộp hồ sơ",
                   summary="chữ mới", remind_at=on_day(-1, "08:00"))
    assert path.read_bytes() == before


def test_a_reminder_for_the_present_minute_counts_and_summer_time_gaps_do_not() -> None:
    berlin = ZoneInfo("Europe/Berlin")
    now = datetime(2027, 3, 1, 9, 0, 40, tzinfo=berlin)
    assert check_remind_at("2027-03-01T09:00", berlin, now) == "2027-03-01T09:00"
    with pytest.raises(ValueError, match="already over"):
        check_remind_at("2027-03-01T08:59", berlin, now)
    with pytest.raises(ValueError, match="real day"):
        check_remind_at("2027-03-28T02:30", berlin, now)
    assert check_remind_at("2027-03-28T02:30", TZ, now) == "2027-03-28T02:30"
    assert check_due("2027-10-31T02:30", berlin, now) == "2027-10-31T02:30"
    for edge in ("0001-01-01T00:00", "9999-12-31T23:59"):
        for zone in (TZ, ZoneInfo("America/New_York")):
            try:
                check_due(edge, zone, now)
            except ValueError as exc:
                assert "due must be" in str(exc)


async def test_a_closed_task_keeps_no_reminder(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    made = await new_task(facade, due=on_day(2), remind_at=on_day(1, "08:00"))
    args = {"task": made["task_id"], "topic": "Nộp hồ sơ"}
    with pytest.raises(ValueError, match="a closed task cannot remind"):
        await call(facade, "memory_task", **args, summary="xong", status="done",
                   remind_at=on_day(1, "09:00"))
    await call(facade, "memory_task", **args, summary="xong", status="done")
    meta = next(iter(headings(tmp_path).values()))
    assert (meta.status, meta.due, meta.remind_at) == ("done", on_day(2), None)
    with pytest.raises(ValueError, match="a closed task cannot remind"):
        await call(facade, "memory_task", **args, summary="nhắc", remind_at=on_day(1, "09:00"))
    again = json.loads(await call(facade, "memory_task", **args, summary="mở lại", status="open",
                                  remind_at=on_day(1, "09:00")))
    assert again["remind_at"] == on_day(1, "09:00")


async def test_every_card_of_a_task_has_the_newest_dates(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    made = await new_task(facade, bot="coder", chat="dm-coder", due=on_day(5))
    args = {"task": made["task_id"], "topic": "Nộp hồ sơ"}
    await call(facade, "memory_task", chat="dm-thyca", **args, summary="ghi thêm")
    assert {meta.due for meta in headings(tmp_path).values()} == {on_day(5)}
    await call(facade, "memory_task", bot="coder", chat="dm-coder", **args,
               summary="hoãn", due=on_day(9), remind_at=on_day(8, "07:00"))
    metas = headings(tmp_path)
    assert len(metas) == 2
    assert {(meta.due, meta.remind_at) for meta in metas.values()} == {
        (on_day(9), on_day(8, "07:00"))}


def test_a_file_of_the_version_before_opens_and_takes_dates(tmp_path: Path) -> None:
    body = card("09:00", "Sửa nhà", "xin giấy phép", id="aaaaaaaa", imp=4,
                exp="2026-04-01T00:00:00Z", bots=["thyca"], task=TASK, kind="checkpoint",
                status="open")
    write_day(tmp_path, "2026-03-02", body, newline="\r\n")
    facade = open_memory(tmp_path)
    assert facade.tasks()["tasks"][0]["due"] is None
    facade.upsert_task_card("Sửa nhà", "có hạn", task=TASK, due="2026-05-01",
                            target_memory_id="2026-03-02#aaaaaaaa", now=START + timedelta(days=1))
    assert headings(tmp_path)["2026-03-02#aaaaaaaa"].due == "2026-05-01"


def test_an_index_of_the_version_before_learns_the_dates(tmp_path: Path) -> None:
    """The index has no date columns yet, the day file already has a date."""
    write_day(tmp_path, "2026-03-02", card(
        "09:00", "Sửa nhà", "xin giấy phép", id="aaaaaaaa", imp=4, task=TASK, status="open",
        due="2026-05-01"))
    open_memory(tmp_path)
    with sqlite3.connect(tmp_path / "memory.sqlite") as db:
        for column in ("due", "remind_at", "said"):
            db.execute(f"ALTER TABLE chunks DROP COLUMN {column}")
    assert open_memory(tmp_path).tasks()["tasks"][0]["due"] == "2026-05-01"


def test_dates_changed_by_hand_count_and_broken_ones_do_not_break(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Sửa nhà", {"due": "2026-05-01", "remind_at": "2026-04-30T08:00"}))
    path = tmp_path / "memory" / f"{on_day(-1)}.md"
    text = path.read_text(encoding="utf-8")
    assert open_memory(tmp_path).tasks()["tasks"][0]["due"] == "2026-05-01"
    path.write_text(text.replace("2026-05-01", "2026-06-01"), encoding="utf-8")
    assert open_memory(tmp_path).tasks()["tasks"][0]["due"] == "2026-06-01"
    path.write_text(text.replace("2026-05-01", "2026-99-01").replace("T08:00", ""), encoding="utf-8")
    row = open_memory(tmp_path).tasks()["tasks"][0]
    assert (row["title"], row["due"], row["remind_at"]) == ("Sửa nhà", None, None)


def test_overdue_depends_on_the_clock_of_the_user(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    facade.remember("Sửa nhà", "xin giấy phép", task=TASK, status="open", due="2026-03-02", now=START)
    late = datetime(2026, 3, 2, 23, 59, tzinfo=TZ)

    def state(now: datetime) -> tuple[int, bool]:
        row = facade.tasks(now=now)["tasks"][0]
        return row["days_left"], row["overdue"]

    assert state(late) == (0, False)
    assert state(late + timedelta(minutes=1)) == (-1, True)
    facade.set_timezone("America/New_York")
    assert state(late + timedelta(minutes=1)) == (0, False)
    facade.set_timezone("Asia/Ho_Chi_Minh")
    facade.upsert_task_card("Sửa nhà", "giờ cụ thể", task=TASK, due="2026-03-02T17:00", now=START)
    assert state(datetime(2026, 3, 2, 17, 0, tzinfo=TZ)) == (0, False)
    assert state(datetime(2026, 3, 2, 17, 1, tzinfo=TZ)) == (0, True)


def test_near_tasks_come_first_and_the_rest_keeps_its_rule(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    today = "2026-05-01"
    now = datetime(2026, 5, 1, 9, 0, tzinfo=TZ)
    rows = [("a", -60, "2026-05-08"), ("b", -60, "2026-05-09"), ("c", -60, "2026-04-29"),
            ("d", -60, "2026-05-01"), ("e", -2, None), ("f", -40, None), ("g", -1, "2026-07-01"),
            ("h", -60, "2026-05-02T10:00"), ("i", -60, "2026-05-01T08:00")]
    for letter, idle, due in rows:
        facade.remember(f"việc {letter}", "ghi", task=f"task-0000000{letter}".replace("g", "7")
                        .replace("h", "8").replace("i", "9"), status="open", due=due,
                        now=now + timedelta(days=idle))
    listed = sorted(facade.tasks(status="open", limit=None, now=now)["tasks"],
                    key=lambda row: row["last_day"], reverse=True)
    lines = format_task_catalog(listed, reference_day=today).splitlines()
    assert [line.split(": ")[1].split(" · ")[0] for line in lines[:-1]] == [
        "việc c", "việc i", "việc d", "việc h", "việc a", "việc g", "việc e"]
    assert [line.split(" · ")[1] for line in lines[:6]] == [
        "OVERDUE by 2 days, was due 2026-04-29", "OVERDUE since today, was due 2026-05-01T08:00",
        "due 2026-05-01 (today)", "due 2026-05-02T10:00 (tomorrow)", "due 2026-05-08 (in 7 days)",
        "due 2026-07-01 (in 61 days)"]
    assert lines[-1].startswith("(+2 older open tasks")
    short = format_task_catalog(listed, limit=3, reference_day=today).splitlines()
    assert len(short) == 5
    assert short[3].startswith("(+2 more tasks due soon or overdue")
    assert short[4].startswith("(+4 older open tasks")


def test_the_work_of_a_bot_lists_the_nearest_date_first(tmp_path: Path) -> None:
    app = open_app(tmp_path, Model())
    try:
        facade = app._memory_facade
        task = iter("12345")
        for title, dates in (("không hạn", {}), ("hạn xa", {"due": on_day(30)}),
                             ("nhắc trước", {"due": on_day(9), "remind_at": on_day(1, "08:00")}),
                             ("quá hạn", {"due": on_day(-2)})):
            facade.upsert_task_card(title, "ghi", task=f"task-0000000{next(task)}", chat="thyca", bots=["thyca"], **dates)
        facade.upsert_task_card("đã xong", "ghi", task=f"task-0000000{next(task)}", chat="thyca",
                                bots=["thyca"], status="done", due=on_day(3, "10:00"))
        work = app.bot_work("thyca")
        assert [(row["title"], row["due"], row["remind_at"]) for row in work["open"]] == [
            ("quá hạn", on_day(-2), None), ("nhắc trước", on_day(9), on_day(1, "08:00")),
            ("hạn xa", on_day(30), None), ("không hạn", None, None)]
        assert [(row["title"], row["due"], row["remind_at"]) for row in work["closed"]] == [
            ("đã xong", on_day(3, "10:00"), None)]
    finally:
        app.shutdown()


NEAR, FAR, PLAIN = "task-00000001", "task-00000002", "task-00000003"


def two_bots(root: Path, model: Model):
    app = open_app(root, model)
    if not app._bots.exists("coder"):
        app._bots.create(BotCard(bot_id="coder", name="Coder", role="Coder", description="viết code"))
    return app


def near_task(root: Path) -> None:
    write_day(root, on_day(-1), "".join(
        card("09:00", title, "ghi", id=task[-8:], imp=4, bots=["thyca", "coder"], task=task,
             kind="checkpoint", status="open", **dates)
        for task, title, dates in ((NEAR, "Nộp thuế", {"due": on_day(2)}),
                                   (FAR, "Đổi xe", {"due": on_day(40)}), (PLAIN, "Đọc sách", {}))))


def test_a_near_task_is_marked_once_a_day_for_all_bots(tmp_path: Path) -> None:
    near_task(tmp_path)
    model = Model()
    app = two_bots(tmp_path, model)
    try:
        first = user_turn(app, model)
        assert first[0].startswith(
            f"- {NEAR}: Nộp thuế · due {on_day(2)} (in 2 days) · mention today · last active")
        assert sum("mention today" in line for line in first) == 1 and len(first) == 3
        assert not any("mention today" in line for line in user_turn(app, model))
        assert not any("mention today" in line for line in user_turn(app, model, "coder"))
    finally:
        app.shutdown()
    app = two_bots(tmp_path, model)
    try:
        lines = user_turn(app, model, "coder")
        assert lines[0].startswith(f"- {NEAR}: Nộp thuế · due") and "mention today" not in lines[0]
    finally:
        app.shutdown()
    path = tmp_path / "memory" / f"{on_day(-1)}.md"
    text = path.read_text(encoding="utf-8")
    assert text.count(f'"said":"{on_day(0)}"') == 1
    path.write_text(text.replace(f'"said":"{on_day(0)}"', f'"said":"{on_day(-1)}"'), encoding="utf-8")
    app = two_bots(tmp_path, model)
    try:
        assert "mention today" in user_turn(app, model, "coder")[0]
    finally:
        app.shutdown()


def test_a_turn_without_an_answer_leaves_the_mention_to_the_next(tmp_path: Path) -> None:
    near_task(tmp_path)
    model = Model(lambda prompt: RuntimeError("provider down"))
    app = two_bots(tmp_path, model)
    try:
        with pytest.raises(RuntimeError, match="provider down"):
            user_turn(app, model)
        assert "mention today" in task_lines(model.prompts[-1])[0]
        model.answer = lambda prompt: "vâng ạ"
        assert "mention today" in user_turn(app, model, "coder")[0]
        assert "mention today" not in user_turn(app, model)[0]
    finally:
        app.shutdown()


def test_no_mention_in_a_group_or_a_scheduled_turn(tmp_path: Path) -> None:
    model = Model()
    app = two_bots(tmp_path, model)
    try:
        group = app.create(["thyca", "coder"], title="nhóm")["conversation_id"]
        app._memory_facade.upsert_task_card(
            "Nộp thuế", "ghi", task=NEAR, chat=group, bots=["thyca"], due=on_day(2))
        app.turn(group, "chào cả nhóm")
        app.scheduled_turn("thyca", "Việc định kỳ")
        seen = [task_lines(prompt) for prompt in model.prompts]
        assert len(seen) == 2
        assert all(lines[0].startswith(f"- {NEAR}: Nộp thuế · due") for lines in seen)
        assert not any("mention today" in lines[0] for lines in seen)
        assert "mention today" in user_turn(app, model)[0]
    finally:
        app.shutdown()


def test_no_mention_when_one_bot_works_for_another(tmp_path: Path) -> None:
    """The task appears only once Thyca's own turn has begun, so nobody has taken it yet."""
    asked = []

    def ask_coder(prompt: str) -> object:
        if asked:
            return "xong"
        asked.append(True)
        app._memory_facade.upsert_task_card(
            "Nộp thuế", "ghi", task=NEAR, chat="coder", bots=["coder"], due=on_day(2))
        return {"tool": "bot_delegate", "args": {"bot_id": "coder", "task": "xem giúp việc này"}}

    model = Model(ask_coder)
    app = two_bots(tmp_path, model)
    try:
        app.turn(app.bot_dm("thyca")["conversation_id"], "nhờ coder xem giúp")
        worked = [lines for prompt in model.prompts if (lines := task_lines(prompt))]
        assert len(worked) == 1 and worked[0][0].startswith(f"- {NEAR}: Nộp thuế · due")
        assert "mention today" not in worked[0][0]
        assert "mention today" in user_turn(app, model, "coder")[0]
    finally:
        app.shutdown()


def test_a_task_the_user_postponed_today_is_not_mentioned_again_today(tmp_path: Path) -> None:
    near_task(tmp_path)
    done = []

    def postpone(prompt: str) -> object:
        if done:
            return "Đã lùi ạ"
        done.append(True)
        return {"tool": "memory_task", "args": {
            "task": FAR, "topic": "Đổi xe", "summary": "lùi lên tuần này", "due": on_day(3)}}

    model = Model(postpone)
    app = two_bots(tmp_path, model)
    try:
        user_turn(app, model, text="đổi xe để ba ngày nữa nhé")
        lines = user_turn(app, model)
        assert [line.split(" · ")[1] for line in lines[:2]] == [
            f"due {on_day(2)} (in 2 days)", f"due {on_day(3)} (in 3 days)"]
        assert not any("mention today" in line for line in lines)
    finally:
        app.shutdown()


@pytest.mark.parametrize("tz", ["Pacific/Kiritimati", "Etc/GMT+12"])
def test_days_are_the_days_of_the_user(tmp_path: Path, tz: str) -> None:
    """These two zones never share a date, so one of them always differs from UTC."""
    zone = ZoneInfo(tz)
    day = datetime.now(UTC).astimezone(zone).date()
    write_day(tmp_path, (day - timedelta(days=1)).isoformat(), card(
        "09:00", "Nộp thuế", "ghi", id="00000001", imp=4, bots=["thyca"], task=NEAR,
        kind="checkpoint", status="open", due=day.isoformat()))
    model = Model()
    app = open_app(tmp_path, model, tz)
    try:
        assert f"due {day} (today) · mention today" in user_turn(app, model)[0]
    finally:
        app.shutdown()
    assert next(iter(headings(tmp_path).values())).said == day.isoformat()


def test_a_changed_time_zone_counts_without_a_restart(tmp_path: Path) -> None:
    model = Model()
    app = open_app(tmp_path, model, "Pacific/Kiritimati")
    try:
        user_turn(app, model)
        config = load(tmp_path / "config.json")
        save(replace(config, timeline=replace(config.timeline, timezone="Etc/GMT+12")),
             tmp_path / "config.json")
        user_turn(app, model)
        assert app._memory_facade.archive.day() == on_day(0, tz=ZoneInfo("Etc/GMT+12"))
    finally:
        app.shutdown()


def test_a_bot_does_not_see_or_use_up_the_task_of_another(tmp_path: Path) -> None:
    seed(tmp_path, (NEAR, "Nộp thuế", {"due": on_day(1)}))
    model = Model()
    app = two_bots(tmp_path, model)
    try:
        assert user_turn(app, model, "coder") == []
        assert "mention today" in user_turn(app, model)[0]
        token = bind_bot_id("coder")
        try:
            assert app._memory_facade.tasks()["tasks"] == []
        finally:
            reset_bot_id(token)
    finally:
        app.shutdown()

"""Reminders: Thyca writes once in the user's private chat when the time has come.

A real app and the real scheduler pass; only the model is scripted.
"""
from __future__ import annotations

import asyncio
import json
import threading
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from memory_world import (
    TASK,
    TZ,
    Model,
    call,
    card,
    headings,
    on_day,
    open_app,
    seed,
    task_lines,
    two_bots,
    user_turn,
    write_day,
)

from thyca.app.background_jobs import reminders
from thyca.bots.scheduler import tick
from thyca.configs import load, save

OTHER = "task-00000002"


def ago(minutes: int, tz: ZoneInfo = TZ) -> str:
    return (datetime.now(tz) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M")


def spoken(moment: str) -> str:
    day, clock = moment.split("T")
    return f"{clock} ngày {'/'.join(reversed(day.split('-')))}"


def pass_once(app) -> dict:
    """One scheduler pass; the minute list is empty, so no bot runs by its schedule."""
    return tick(app, minutes=[]).get("reminders", {})


def rows(app) -> list:
    chat = app.bot_dm("thyca")["conversation_id"]
    return app._conversations.store.load(chat).messages


def texts(app) -> list[tuple[str, str]]:
    return [(row.role, row.content) for row in rows(app)]


def meta_of(root: Path, task: str = TASK):
    return next(meta for meta in headings(root).values() if meta.task == task)


def test_a_reminder_comes_once_and_leaves_no_instruction(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1), "due": on_day(0)}))
    model = Model(lambda prompt: "Bạn ơi, đến giờ Gọi nha sĩ rồi nhé!")
    app = open_app(tmp_path, model)
    try:
        assert pass_once(app) == {"sent": [TASK]}
        assert texts(app) == [("assistant", "Bạn ơi, đến giờ Gọi nha sĩ rồi nhé!")]
        row = rows(app)[0]
        assert app._runtime.internal_conversation("thyca", "thyca").messages == []
        assert row.meta["bot_id"] == "thyca" and len(row.meta["reminders"]) == 1
        assert len(model.prompts) == 1 and model.tools == [[]]
        assert "bước đầu của Gọi nha sĩ" in model.prompts[0]
        meta = meta_of(tmp_path)
        assert (meta.remind_at, meta.due, meta.status) == (None, on_day(0), "open")
        assert meta.said == on_day(0)
        assert pass_once(app) == {}
    finally:
        app.shutdown()
    app = open_app(tmp_path, model)
    try:
        assert pass_once(app) == {}
        assert len(rows(app)) == 1 and len(model.prompts) == 1
        assert "mention today" not in user_turn(app, model)[0]
    finally:
        app.shutdown()


def test_nothing_happens_before_the_time(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(-3)}))
    model = Model()
    app = open_app(tmp_path, model)
    try:
        assert pass_once(app) == {}
        assert model.prompts == [] and meta_of(tmp_path).remind_at is not None
        assert app._conversations.store.list_paths() == []
    finally:
        app.shutdown()


def test_several_reminders_come_in_one_message(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(2)}),
         (OTHER, "Mua thuốc", {"remind_at": ago(1), "due": on_day(3, "17:00")}))
    model = Model(lambda prompt: "Nhớ gọi  NHA SĨ nhé: Gọi nha sĩ")
    app = open_app(tmp_path, model)
    try:
        assert pass_once(app) == {"sent": [TASK, OTHER]}
        day = "/".join(reversed(on_day(3).split("-")))
        assert texts(app) == [("assistant", "Nhớ gọi  NHA SĨ nhé: Gọi nha sĩ\n\n"
                               f"Đến giờ mình nhắc bạn:\n- Mua thuốc (hạn 17:00 ngày {day})")]
        assert {meta.remind_at for meta in headings(tmp_path).values()} == {None}
    finally:
        app.shutdown()


@pytest.mark.parametrize("answer", [RuntimeError("provider down"), "", "   "])
def test_a_reminder_does_not_depend_on_the_model(tmp_path: Path, answer: object) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}))
    app = open_app(tmp_path, Model(lambda prompt: answer))
    try:
        assert pass_once(app) == {"sent": [TASK]}
        assert texts(app) == [("assistant", "Đến giờ mình nhắc bạn:\n- Gọi nha sĩ")]
        assert meta_of(tmp_path).remind_at is None
    finally:
        app.shutdown()


def test_a_model_that_never_answers_does_not_stop_the_reminder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Silent(Model):
        async def chat(self, messages, tools=None):
            await asyncio.sleep(60)

    monkeypatch.setattr(reminders, "ANSWER_TIMEOUT_S", 0.05)
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}))
    app = open_app(tmp_path, Silent())
    try:
        assert pass_once(app) == {"sent": [TASK]}
        assert texts(app) == [("assistant", "Đến giờ mình nhắc bạn:\n- Gọi nha sĩ")]
    finally:
        app.shutdown()


def test_after_a_time_off_it_comes_once_and_says_that_it_is_late(tmp_path: Path) -> None:
    planned = on_day(-3, "08:00")
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": planned}))
    app = open_app(tmp_path, Model(lambda prompt: "Gọi nha sĩ thôi!"))
    try:
        assert pass_once(app) == {"sent": [TASK]}
        assert texts(app) == [("assistant", "Gọi nha sĩ thôi!\n\nMình nhắc trễ, giờ bạn đã hẹn là "
                               f"{spoken(planned)}.")]
        assert pass_once(app) == {}
    finally:
        app.shutdown()


def test_a_busy_chat_waits_for_the_next_pass(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}))
    started, finish = threading.Event(), threading.Event()

    def answer(prompt: str) -> str:
        if "câu hỏi dài" in prompt and not finish.is_set():
            started.set()
            finish.wait(20)
        return "vâng ạ, Gọi nha sĩ"

    model = Model(answer)
    app = open_app(tmp_path, model)
    chat = app.bot_dm("thyca")["conversation_id"]
    talk = threading.Thread(target=app.turn, args=(chat, "câu hỏi dài"))
    try:
        talk.start()
        assert started.wait(20)
        assert app._background_jobs.send_due_reminders() == {"waiting": [TASK]}
        assert meta_of(tmp_path).remind_at is not None
        finish.set()
        talk.join(20)
        assert pass_once(app) == {"sent": [TASK]}
        assert [role for role, _ in texts(app)] == ["user", "assistant", "assistant"]
    finally:
        finish.set()
        app.shutdown()


def test_a_user_who_writes_first_is_not_interrupted(tmp_path: Path) -> None:
    """The user's turn begins while the model still writes the reminder."""
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}))

    def answer(prompt: str) -> str:
        if not app._turns.is_busy(chat):
            app._turns.claim(chat)
        return "Gọi nha sĩ"

    app = open_app(tmp_path, Model(answer))
    chat = app.bot_dm("thyca")["conversation_id"]
    try:
        assert pass_once(app) == {"waiting": [TASK]}
        assert rows(app) == [] and meta_of(tmp_path).remind_at is not None
        app._turns.release(chat)
        app._injected_connect.answer = lambda prompt: "Gọi nha sĩ"
        assert pass_once(app) == {"sent": [TASK]}
    finally:
        app.shutdown()


@pytest.mark.parametrize("change", ["done", "cancelled", "cleared", "moved", "forgotten"])
def test_a_task_that_changed_does_not_remind(tmp_path: Path, change: str) -> None:
    """The change comes while the model writes: too late for the first look, not for the second."""
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}),
         (OTHER, "Mua thuốc", {"remind_at": ago(1)}))

    def answer(prompt: str) -> str:
        facade = app._memory_facade
        sid = next(sid for sid, meta in headings(tmp_path).items() if meta.task == TASK)
        if change == "forgotten":
            facade.forget(sid)
        elif change in ("done", "cancelled"):
            facade.update(sid, status=change)
        else:
            facade.upsert_task_card("Gọi nha sĩ", "đổi", task=TASK, target_memory_id=sid,
                                    remind_at="" if change == "cleared" else on_day(1, "08:00"))
        return "Gọi nha sĩ và Mua thuốc nhé"

    app = open_app(tmp_path, Model(answer))
    try:
        assert pass_once(app) == {"sent": [OTHER]}
        assert texts(app) == [("assistant", "Đến giờ mình nhắc bạn:\n- Mua thuốc")]
        assert pass_once(app) == {}
        if change == "moved":
            assert meta_of(tmp_path).remind_at == on_day(1, "08:00")
    finally:
        app.shutdown()


def test_a_closed_task_with_an_old_reminder_stays_silent(tmp_path: Path) -> None:
    write_day(tmp_path, on_day(-1), card(
        "09:00", "Gọi nha sĩ", "xong", id="00000001", imp=5, bots=["thyca"], task=TASK,
        kind="checkpoint", status="done", remind_at=ago(1)))
    model = Model()
    app = open_app(tmp_path, model)
    try:
        assert pass_once(app) == {} and model.prompts == []
    finally:
        app.shutdown()


def test_the_task_of_another_bot_is_reminded_by_thyca(tmp_path: Path) -> None:
    write_day(tmp_path, on_day(-1), card(
        "09:00", "Gửi bản nháp", "Coder ghi", id="00000001", imp=4, bots=["coder"], chat="coder",
        task=TASK, kind="checkpoint", status="open", remind_at=ago(1)))
    app = two_bots(tmp_path, Model(lambda prompt: "Gửi bản nháp nha"))
    try:
        assert pass_once(app) == {"sent": [TASK]}
        assert texts(app) == [("assistant", "Gửi bản nháp nha")]
        coder = app.bot_dm("coder")["conversation_id"]
        assert app._conversations.store.load(coder).messages == []
    finally:
        app.shutdown()


def test_a_stop_after_the_post_does_not_post_again(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}))
    path = tmp_path / "memory" / f"{on_day(-1)}.md"
    before = path.read_bytes()
    app = open_app(tmp_path, Model(lambda prompt: "Gọi nha sĩ"))
    try:
        assert pass_once(app) == {"sent": [TASK]}
    finally:
        app.shutdown()
    path.write_bytes(before)
    model = Model()
    app = open_app(tmp_path, model)
    try:
        assert pass_once(app) == {"sent": []}
        assert len(rows(app)) == 1 and model.prompts == []
        assert meta_of(tmp_path).remind_at is None
    finally:
        app.shutdown()


def test_thyca_knows_what_it_wrote(tmp_path: Path) -> None:
    app = open_app(tmp_path, model := Model())
    try:
        user_turn(app, model, text="chào")
        app._memory_facade.upsert_task_card(
            "Gọi nha sĩ", "ghi", task=TASK, chat="thyca", bots=["thyca"], remind_at=ago(0))
        model.answer = lambda prompt: "Tới giờ Gọi nha sĩ rồi đó"
        assert pass_once(app) == {"sent": [TASK]}
        moved = []

        def move(prompt: str) -> object:
            if moved:
                return "Đã dời"
            moved.append(prompt)
            return {"tool": "memory_task", "args": {
                "task": TASK, "topic": "Gọi nha sĩ", "summary": "dời sang mai",
                "remind_at": on_day(1, "08:00")}}

        model.answer = move
        lines = user_turn(app, model, text="dời sang mai nhé")
        assert "Tới giờ Gọi nha sĩ rồi đó" in moved[0]
        assert "Write the message that goes to the user" not in moved[0]
        assert task_lines(moved[0])[0].startswith(f"- {TASK}: Gọi nha sĩ · last active")
        assert lines and meta_of(tmp_path).remind_at == on_day(1, "08:00")
    finally:
        app.shutdown()


def test_the_time_is_the_time_of_the_user(tmp_path: Path) -> None:
    """The same wall-clock minute has come in Kiritimati, not yet at the date line's other side."""
    east, west = ZoneInfo("Pacific/Kiritimati"), ZoneInfo("Etc/GMT+12")
    for zone, expected in ((west, {}), (east, {"sent": [TASK]})):
        root = tmp_path / zone.key.replace("/", "-")
        root.mkdir()
        write_day(root, on_day(-3), card(
            "09:00", "Gọi nha sĩ", "ghi", id="00000001", imp=4, bots=["thyca"], task=TASK,
            kind="checkpoint", status="open", remind_at=ago(1, east)))
        app = open_app(root, Model(lambda prompt: "Gọi nha sĩ"), zone.key)
        try:
            assert pass_once(app) == expected
        finally:
            app.shutdown()


def test_a_changed_time_zone_counts_in_the_next_pass(tmp_path: Path) -> None:
    east = ZoneInfo("Pacific/Kiritimati")
    write_day(tmp_path, on_day(-3), card(
        "09:00", "Gọi nha sĩ", "ghi", id="00000001", imp=4, bots=["thyca"], task=TASK,
        kind="checkpoint", status="open", remind_at=ago(1, east)))
    app = open_app(tmp_path, Model(lambda prompt: "Gọi nha sĩ"), "Etc/GMT+12")
    try:
        assert pass_once(app) == {}
        config = load(tmp_path / "config.json")
        save(replace(config, timeline=replace(config.timeline, timezone=east.key)),
             tmp_path / "config.json")
        assert pass_once(app) == {"sent": [TASK]}
    finally:
        app.shutdown()


def test_a_group_room_gets_nothing(tmp_path: Path) -> None:
    app = two_bots(tmp_path, Model(lambda prompt: "Gọi nha sĩ"))
    try:
        group = app.create(["thyca", "coder"], title="nhóm")["conversation_id"]
        app._memory_facade.upsert_task_card(
            "Gọi nha sĩ", "ghi", task=TASK, chat=group, bots=["thyca"], remind_at=ago(0))
        app.turn(group, "chào cả nhóm")
        before = len(app._conversations.store.load(group).messages)
        assert pass_once(app) == {"sent": [TASK]}
        assert len(app._conversations.store.load(group).messages) == before == 2
        assert len(rows(app)) == 1
    finally:
        app.shutdown()


async def test_a_reminder_can_be_set_again_after_it_came(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}))
    app = open_app(tmp_path, Model(lambda prompt: "Gọi nha sĩ"))
    try:
        assert await asyncio.to_thread(pass_once, app) == {"sent": [TASK]}
        again = json.loads(await call(app._memory_facade, "memory_task", task=TASK,
                                      topic="Gọi nha sĩ", summary="nhắc lại", remind_at=ago(0)))
        assert again["remind_at"]
        assert await asyncio.to_thread(pass_once, app) == {"sent": [TASK]}
        assert len(rows(app)) == 2
    finally:
        app.shutdown()


def test_a_damaged_day_file_neither_stops_nor_repeats_the_reminder(tmp_path: Path) -> None:
    seed(tmp_path, (TASK, "Gọi nha sĩ", {"remind_at": ago(1)}))
    app = open_app(tmp_path, Model())
    try:
        today = tmp_path / "memory" / f"{on_day(0)}.md"
        today.write_bytes(b"\xff\xfe broken \xff")
        for _ in range(2):
            report = tick(app, minutes=[])
            assert report["reminders"] == {"error": "ArchiveError"}
            assert "bots" in report["swept"]
            assert texts(app) == [("assistant", "Đến giờ mình nhắc bạn:\n- Gọi nha sĩ")]
        today.write_text(f"# {on_day(0)}\n", encoding="utf-8")
        assert pass_once(app) == {"sent": []}
        assert meta_of(tmp_path).remind_at is None and len(rows(app)) == 1
    finally:
        app.shutdown()

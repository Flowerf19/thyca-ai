"""The rules of ``.agents/decisions/2026-12-25-memory-rules.md``, one test group per rule.

Written from the table, not from the code: a real app, talks with its bots, real
day files and days that pass. Only the model is scripted. A failing test here
means that Thyca breaks a promise to the user; the expectation changes only
together with the table.
"""
from __future__ import annotations

import asyncio
import json
import re
import threading
import time
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from memory_world import TZ, Model, headings, on_day, task_lines, two_bots

from thyca.app.chat_app import ChatApp
from thyca.bots.scheduler import tick
from thyca.configs import load, save
from thyca.conversations.runtime.summary import summary_instruction

FACT = "Dị ứng tôm nặng"


class Script(Model):
    """Runs the tool calls that a test puts in ``todo``; merges facts by ``replaces``."""

    def __init__(self) -> None:
        super().__init__(self._answer)
        self.todo: list[dict] = []
        self.replaces: str | None = None
        self.reminder: object = "Đến giờ rồi bạn ơi."
        self.summary = "vâng ạ"

    def _answer(self, prompt: str) -> object:
        if "NEW FACTS (day, source):" in prompt:
            present = re.findall(r"^(L\d+) \([^)]*\): (.*)$", prompt, re.MULTILINE)
            return json.dumps({"add": [
                {"line": text.split(": ", 1)[-1], "from": [key], "replaces": [
                    {"line": name, "because": key} for name, line in present
                    if self.replaces and self.replaces in line]}
                for key, text in re.findall(r"^(N\d+) \([^)]*\): (.*)$", prompt, re.MULTILINE)]})
        if "The user asked to be reminded" in prompt:
            return self.reminder
        if prompt.startswith(summary_instruction()):
            return self.summary
        return self.todo.pop(0) if self.todo else "vâng ạ"


class Life:
    """One Thyca folder over several days."""

    def __init__(self, root: Path) -> None:
        self.root, self.model = root, Script()
        self.app = two_bots(root, self.model)

    def say(self, text: str, *calls: tuple[str, dict], bot: str = "thyca") -> str:
        """One message of the user; the bot makes these tool calls. Returns the prompt it saw."""
        self.model.todo = [{"tool": tool, "args": args} for tool, args in calls]
        seen = len(self.model.prompts)
        self.app.turn(self.app.bot_dm(bot)["conversation_id"], text)
        assert self.model.todo == []
        return self.model.prompts[seen]

    def answer_of(self, tool: str, args: dict, bot: str = "thyca") -> str:
        """What a tool tells the bot, as the bot reads it in the next step."""
        before = self.say("xem lại giúp mình", (tool, args), bot=bot)
        return self.model.prompts[-1].removeprefix(before)

    def pause(self) -> None:
        self.app.sweep_idle_conversations(idle_s=0)

    def days(self, count: int) -> None:
        """``count`` days pass while the program is off."""
        self.app.shutdown()

        def earlier(found: re.Match) -> str:
            return (date.fromisoformat(found[0]) - timedelta(days=count)).isoformat()

        files = sorted((self.root / "memory").glob("????-??-??.md"))
        for path in files:
            text = re.sub(r"\d{4}-\d{2}-\d{2}", earlier, path.read_text(encoding="utf-8"))
            path.unlink()
            path.with_name(re.sub(r"\d{4}-\d{2}-\d{2}", earlier, path.name)).write_text(
                text, encoding="utf-8")
        merged = self.root / "bots" / "thyca" / "workspace" / "profile_merge.json"
        if merged.is_file():
            merged.write_text(
                re.sub(r"\d{4}-\d{2}-\d{2}", earlier, merged.read_text(encoding="utf-8")),
                encoding="utf-8")
        self.app = two_bots(self.root, self.model)

    def task(self) -> str:
        return next(meta.task for meta in headings(self.root).values() if meta.task)

    def note(self) -> str:
        return next(key for key, meta in headings(self.root).items() if meta.task is None)

    def files(self) -> str:
        return "".join(path.read_text(encoding="utf-8")
                       for path in sorted((self.root / "memory").glob("*.md")))

    def chat(self, bot: str = "thyca") -> list[str]:
        """What the bot wrote to the user in its private chat."""
        found = self.app._conversations.store.load(self.app.bot_dm(bot)["conversation_id"])
        return [row.content for row in found.messages if row.role == "assistant"]

    def minute(self) -> None:
        tick(self.app, minutes=[])


@pytest.fixture
def life(tmp_path: Path):
    world = Life(tmp_path)
    yield world
    world.app.shutdown()


def note(summary: str, **more) -> tuple[str, dict]:
    return "memory_note", {"topic": summary, "summary": summary, **more}


def new_task(title: str = "Nộp báo cáo thuế", **more) -> tuple[str, dict]:
    return "memory_task", {"topic": title, "summary": f"cần làm: {title}", **more}


def in_minutes(count: int) -> str:
    return (datetime.now(TZ) + timedelta(minutes=count)).strftime("%Y-%m-%dT%H:%M")


@contextmanager
def past_reminder(life: Life, minutes: int):
    """The user asked for a reminder that became due ``minutes`` ago, the program was off."""
    asked = in_minutes(30)
    life.say("nhắc mình nhé", new_task("Gọi cho mẹ", remind_at=asked))
    life.app.shutdown()
    [path] = (life.root / "memory").glob("*.md")
    path.write_text(path.read_text(encoding="utf-8").replace(asked, in_minutes(-minutes)),
                    encoding="utf-8")
    life.app = two_bots(life.root, life.model)
    yield


@pytest.mark.parametrize(("call", "kept"), [
    (note("Wifi quán là abcxyz"), 30),
    (("memory_note", {"topic": "Cà phê", "summary": "uống đen", "habit": "cà phê đen",
                      "explicit": True}), 90),
    (note("Hộ chiếu hết hạn tháng 6", important=True), 180),
])
def test_m1_a_note_lives_as_long_as_promised(life: Life, call: tuple, kept: int) -> None:
    life.say("nhớ giúp mình", call)
    life.days(kept - 1)
    life.say("chào", note("việc khác"))
    assert call[1]["summary"] in life.files()
    life.days(2)
    life.say("chào", note("việc khác nữa"))
    assert call[1]["summary"] not in life.files()


def test_m2_an_open_task_is_still_there_after_two_years(life: Life) -> None:
    life.say("theo dõi giúp mình", new_task())
    life.days(730)
    life.say("chào", note("việc khác"))
    assert "Nộp báo cáo thuế" in life.answer_of("memory_search", {"scope": "tasks"})


@pytest.mark.parametrize("status", ["done", "cancelled"])
def test_m2_a_closed_task_is_kept_half_a_year_from_its_last_change(life: Life, status: str) -> None:
    life.say("theo dõi giúp mình", new_task())
    life.days(300)
    life.say("xong rồi", ("memory_task", {"task": life.task(), "status": status, "summary": "khép"}))
    life.days(179)
    life.say("chào", note("việc khác"))
    assert "Nộp báo cáo thuế" in life.files()
    life.days(2)
    life.say("chào", note("việc khác nữa"))
    assert "Nộp báo cáo thuế" not in life.files()


def test_m3_a_fact_told_to_one_bot_is_known_to_all_and_outlives_its_note(life: Life) -> None:
    life.say("mình dị ứng tôm", note(FACT, about_user=True), bot="coder")
    life.pause()
    assert FACT in life.say("đặt món gì đây")
    life.days(400)
    life.say("chào", note("việc khác"))
    assert FACT not in life.files()
    assert FACT in life.say("đặt món gì đây")


def test_m4_what_one_bot_shall_keep_reaches_no_other(life: Life) -> None:
    life.say("chỉ mình bạn biết thôi nhé", note("Định nghỉ việc"), bot="coder")
    life.pause()
    assert "Định nghỉ việc" not in life.say("mình đang định làm gì")
    assert "Định nghỉ việc" not in life.answer_of("memory_search", {"query": "nghỉ việc"})
    assert "Định nghỉ việc" not in (life.root / "USER.md").read_text(encoding="utf-8")
    assert "Định nghỉ việc" in life.answer_of("memory_search", {"query": "nghỉ việc"}, bot="coder")


def test_m4_a_habit_that_one_bot_shall_keep_reaches_no_other(life: Life) -> None:
    life.say("thói quen này chỉ bạn biết thôi", note(
        "Hay thức khuya", habit="thức khuya đọc truyện", explicit=True, about_user=False), bot="coder")
    for _ in range(2):
        life.pause()
    assert "thức khuya" not in life.say("mình có thói quen gì")
    assert "thức khuya" in life.say("mình có thói quen gì", bot="coder")


def test_m5_a_newer_fact_takes_the_place_of_the_old_one(life: Life) -> None:
    life.say("nhà mình ở Hà Nội", note("Sống ở Hà Nội", about_user=True), bot="coder")
    life.pause()
    life.days(5)
    life.model.replaces = "Sống ở Hà Nội"
    life.say("mình chuyển nhà rồi", note("Sống ở Đà Nẵng", about_user=True))
    life.pause()
    profile = (life.root / "USER.md").read_text(encoding="utf-8")
    assert "Sống ở Đà Nẵng" in profile and "Sống ở Hà Nội" not in profile


def test_m6_a_forgotten_fact_is_gone_everywhere(life: Life) -> None:
    life.say("mình dị ứng tôm", note(FACT, about_user=True), bot="coder")
    life.pause()
    life.say("quên chuyện đó đi", ("memory_forget", {"memory_id": life.note()}))
    assert FACT not in life.files()
    assert FACT not in (life.root / "USER.md").read_text(encoding="utf-8")
    assert "nặng" not in life.answer_of("memory_search", {"query": "dị ứng tôm"})
    life.pause()
    assert FACT not in (life.root / "USER.md").read_text(encoding="utf-8")


def test_m6_a_forgotten_habit_does_not_come_back(life: Life) -> None:
    life.say("mình thích trả lời ngắn", note(
        "Trả lời ngắn", habit="thích câu trả lời ngắn", explicit=True), bot="coder")
    life.pause()
    assert "thích câu trả lời ngắn" in life.say("chào", bot="coder")
    life.say("quên thói quen đó đi", ("memory_forget", {"memory_id": life.note()}))
    for _ in range(2):
        life.pause()
    for bot in ("thyca", "coder"):
        assert "thích câu trả lời ngắn" not in life.say("mình thích gì", bot=bot).rsplit("<user>", 1)[-1]


def test_m6_a_line_taken_out_of_the_profile_is_not_found_by_search(life: Life) -> None:
    life.say("mình dị ứng tôm", note(FACT, about_user=True), bot="coder")
    life.pause()
    life.days(400)
    assert "nặng" in life.answer_of("memory_search", {"query": "dị ứng tôm"})
    life.say("quên chuyện đó đi", ("profile_update", {"lines": []}))
    assert "nặng" not in life.answer_of("memory_search", {"query": "dị ứng tôm"})


def test_m7_postponing_moves_the_dates_of_the_same_task(life: Life) -> None:
    life.say("thứ hai nộp", new_task(due=on_day(3), remind_at=on_day(2, "08:00")))
    life.say("lùi lại một tuần", ("memory_task", {
        "task": life.task(), "summary": "lùi một tuần", "due": on_day(10),
        "remind_at": on_day(9, "08:00")}))
    [row] = life.app.bot_work("thyca")["open"]
    assert (row["due"], row["remind_at"]) == (on_day(10), on_day(9, "08:00"))


@pytest.mark.parametrize(("due", "shown"), [(-40, True), (0, True), (7, True), (8, False)])
def test_m8_a_near_task_is_before_the_bot_whoever_touched_it(
    life: Life, due: int, shown: bool
) -> None:
    life.say("ghi lại nhé", new_task(due=on_day(due + 60)))
    life.days(60)
    life.say("chào", note("việc khác"))
    lines = task_lines(life.say("hôm nay làm gì"))
    assert any(line.startswith("- task-") and "Nộp báo cáo thuế" in line for line in lines) is shown


def test_m9_a_near_task_is_brought_up_once_a_day_over_all_bots(life: Life) -> None:
    life.say("ghi lại nhé", new_task(due=on_day(5)))
    life.days(1)
    assert "\n".join(task_lines(life.say("chào"))).count("mention today") == 1
    assert "mention today" not in "\n".join(task_lines(life.say("còn gì nữa")))
    assert "mention today" not in "\n".join(task_lines(life.say("chào", bot="coder")))
    life.days(1)
    assert "mention today" in "\n".join(task_lines(life.say("chào")))


def test_m9_a_task_due_later_is_not_brought_up(life: Life) -> None:
    life.say("ghi lại nhé", new_task(due=on_day(20)))
    life.days(1)
    assert "mention today" not in "\n".join(task_lines(life.say("chào")))


def test_m10_a_reminder_comes_once_and_in_the_private_chat_of_thyca(life: Life) -> None:
    life.say("nhắc mình nhé", new_task("Gọi cho mẹ", remind_at=in_minutes(0)), bot="coder")
    of_coder = life.chat("coder")
    life.minute()
    [written] = life.chat()
    assert "Gọi cho mẹ" in written and "trễ" not in written
    life.minute()
    life.days(0)
    life.minute()
    assert life.chat() == [written] and life.chat("coder") == of_coder


def test_m10_no_reminder_before_its_time(life: Life) -> None:
    life.say("nhắc mình nhé", new_task("Gọi cho mẹ", remind_at=in_minutes(5)))
    before = life.chat()
    life.minute()
    assert life.chat() == before


@pytest.mark.parametrize("answer", ["", RuntimeError("no connection")])
def test_m10_a_reminder_comes_without_the_model(life: Life, answer: object) -> None:
    life.model.reminder = answer
    life.say("nhắc mình nhé", new_task("Gọi cho mẹ", remind_at=in_minutes(0)))
    life.minute()
    assert "Gọi cho mẹ" in life.chat()[-1]


def test_m10_after_a_time_off_the_reminder_comes_and_says_that_it_is_late(life: Life) -> None:
    with past_reminder(life, 60):
        life.minute()
        written = life.chat()[-1]
        assert "Gọi cho mẹ" in written and "trễ" in written
        life.minute()
        assert life.chat()[-1] == written and sum("Gọi cho mẹ" in row for row in life.chat()) == 1


@pytest.mark.parametrize("status", ["done", "cancelled"])
def test_m11_a_closed_task_reminds_nobody(life: Life, status: str) -> None:
    life.say("nhắc mình nhé", new_task("Gọi cho mẹ", remind_at=in_minutes(1), due=on_day(1)))
    life.say("xong rồi", ("memory_task", {"task": life.task(), "status": status, "summary": "khép"}))
    before = life.chat()
    life.days(1)
    life.minute()
    assert life.chat() == before
    assert "Gọi cho mẹ" not in "\n".join(task_lines(life.say("chào")))


@pytest.mark.parametrize("place", [0, 20, 39])
def test_m12_the_memory_job_reads_every_message_of_a_long_talk(life: Life, place: int) -> None:
    for number in range(40):
        fact = "mật khẩu cửa sổ tầng hai là hoa sen" if number == place else "chuyện trời mưa"
        life.say(f"{number}: {fact} " + "và cứ thế kể tiếp " * 40)
    seen = len(life.model.prompts)
    life.pause()
    assert any("mật khẩu cửa sổ tầng hai là hoa sen" in prompt
               for prompt in life.model.prompts[seen:])



def test_m13_after_a_pause_a_summary_of_the_model_stands_for_the_old_messages(
    tmp_path: Path,
) -> None:
    life = Life(tmp_path)
    life.app.shutdown()
    config = load(tmp_path / "config.json")
    save(replace(config, limits=replace(config.limits, contextTokens=32_000)),
         tmp_path / "config.json")
    life.app = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=life.model)
    try:
        for number in range(22):
            life.say(f"chuyện số {number}: " + "và cứ thế kể tiếp " * 200)
        assert "chuyện số 0:" in life.model.prompts[-1]
        life.model.summary = "TÓM TẮT: đã kể nhiều chuyện"
        life.pause()
        seen = life.say("mình vừa kể gì nhỉ")
        assert "TÓM TẮT: đã kể nhiều chuyện" in seen and "chuyện số 0:" not in seen
    finally:
        life.app.shutdown()


def test_m6_a_reworded_line_is_named_when_its_note_is_forgotten(life: Life) -> None:
    life.say("mình dị ứng tôm", note(FACT, about_user=True), bot="coder")
    life.pause()
    life.say("ghi gọn lại", ("profile_update", {"lines": ["Không ăn được hải sản có vỏ"]}))
    told = life.answer_of("memory_forget", {"memory_id": life.note()})
    assert "Không ăn được hải sản có vỏ" in told and "profile_update" in told
    assert "hải sản" in (life.root / "USER.md").read_text(encoding="utf-8")


def reading(life: Life, since: int = 0) -> list[str]:
    """What the memory job was asked to read, without what it had read before."""
    return [prompt.rsplit("NEW TRANSCRIPT:", 1)[-1] for prompt in life.model.prompts[since:]
            if prompt.startswith("You extract durable memories")]


def test_m14_a_talk_without_a_pause_is_read_while_it_goes_on(life: Life) -> None:
    said = [f"chuyện số {number}: " + "dài dòng " * 430 for number in range(9)]
    for text in said:
        life.say(text)
    assert reading(life) == []
    life.minute()
    first = "\n".join(reading(life))
    assert all(first.count(f"chuyện số {number}:") == 1 for number in range(5))
    seen = len(life.model.prompts)
    life.minute()
    assert reading(life, seen) == []
    life.pause()
    everything = "\n".join(reading(life))
    assert all(everything.count(f"chuyện số {number}:") == 1 for number in range(9))


def test_m14_nobody_waits_for_the_reading(life: Life, monkeypatch: pytest.MonkeyPatch) -> None:
    """The reading would take far longer than the test; the answer comes at once and nothing is lost."""
    for number in range(9):
        life.say(f"chuyện số {number}: " + "dài dòng " * 430)
    real, started, slow = life.model.chat, threading.Event(), [True]

    async def chat(messages, tools=None):
        if slow and "You extract durable memories" in str(messages[0].content):
            started.set()
            await asyncio.sleep(30)
        return await real(messages, tools)

    monkeypatch.setattr(life.model, "chat", chat)
    reader = threading.Thread(target=life.minute, daemon=True)
    reader.start()
    assert started.wait(5)
    asked = time.monotonic()
    life.say("nhanh nhé")
    assert time.monotonic() - asked < 3
    reader.join(5)
    assert not reader.is_alive() and reading(life) == []
    slow.clear()
    life.pause()
    everything = "\n".join(reading(life))
    assert all(everything.count(f"chuyện số {number}:") == 1 for number in range(9))


def test_m14_a_short_talk_waits_for_its_pause(life: Life) -> None:
    life.say("chào bạn")
    life.minute()
    assert reading(life) == []

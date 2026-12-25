"""Lasting facts about the user: from the marked notes of every bot to one profile.

A real app and the real idle sweep; only the model is scripted. Its answer to
the merge question is JSON, and the rules in code decide what is written.
"""
from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Callable
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from memory_world import (
    TASK,
    Model,
    call,
    card,
    headings,
    on_day,
    open_app,
    open_memory,
    two_bots,
    user_turn,
    write_day,
)

from thyca.memories import jobs
from thyca.memories.habits import PROFILE_AUTO_END, PROFILE_AUTO_START
from thyca.memories.profile import line_hash, profile_block_lines, update_profile_block
from thyca.memories.user_facts import Fact, merge_answer, read_user_notes
from thyca.serve.memory import memory_endpoint

OWN = "# User\n\nTên tôi là Minh.\n"


def profile(root: Path, *lines: str, own: str = OWN, newline: str = "\n") -> Path:
    path = root / "USER.md"
    text = f"{own}\n## Profile\n{PROFILE_AUTO_START}\n" + "".join(f"- {line}\n" for line in lines)
    path.write_bytes(f"{text}{PROFILE_AUTO_END}\n\n## Ghi tay\nđừng đụng vào\n".replace(
        "\n", newline).encode())
    return path


def lines_of(root: Path) -> list[str]:
    path = root / "USER.md"
    return profile_block_lines(path.read_text(encoding="utf-8")) if path.is_file() else []


class MergeModel(Model):
    """Answers a merge question with ``merge(facts, present)``; talks otherwise."""

    def __init__(self, merge: Callable[[dict[str, str], dict[str, str]], object]) -> None:
        super().__init__(self._answer)
        self.merge = merge
        self.questions: list[str] = []

    def _answer(self, prompt: str) -> object:
        if "NEW FACTS (day, source):" not in prompt:
            return "vâng ạ"
        self.questions.append(prompt)
        facts = dict(re.findall(r"^(N\d+) \([^)]*\): (.*)$", prompt, re.MULTILINE))
        present = dict(re.findall(r"^(L\d+) \([^)]*\): (.*)$", prompt, re.MULTILINE))
        answer = self.merge(facts, present)
        return answer if isinstance(answer, (str, Exception)) else json.dumps(answer)


def add_each(facts: dict[str, str], present: dict[str, str]) -> dict:
    """One line for each fact: its words after the title."""
    return {"add": [{"line": text.split(": ", 1)[-1], "from": [key], "replaces": []}
                    for key, text in facts.items()]}


def sweep(app) -> dict:
    return app.sweep_idle_conversations()["profiles_aggregated"]


async def in_thread(function, *args):
    """The app has a loop of its own; calls that wait for it must not block this one."""
    return await asyncio.to_thread(function, *args)


async def note(facade, topic: str, summary: str, bot: str = "thyca", chat: str = "dm-1",
               **args) -> str:
    args.setdefault("about_user", True)
    return json.loads(await call(
        facade, "memory_note", bot=bot, chat=chat, topic=topic, summary=summary, **args))["memory_id"]


async def test_marked_notes_of_every_bot_reach_the_profile_once(tmp_path: Path) -> None:
    path = profile(tmp_path, "Thích trả lời ngắn")
    before = path.read_text(encoding="utf-8")
    app = two_bots(tmp_path, model := MergeModel(add_each))
    try:
        facade = app._memory_facade
        coder = await note(facade, "Sức khỏe", "Dị ứng tôm", bot="coder", chat="coder")
        thyca = await note(facade, "Gia đình", "Có con gái tên An")
        await note(facade, "Tâm trạng", "Hôm nay hơi mệt", about_user=False)
        await note(facade, "Riêng", "Chuyện này chỉ mình bạn biết", bot="coder", about_user=None)
        assert await in_thread(sweep, app) == {"ran": True, "added": 2, "removed": 0}
        assert lines_of(tmp_path) == ["Thích trả lời ngắn", "Dị ứng tôm", "Có con gái tên An"]
        question = model.questions[0]
        assert f"({on_day(0)}, bot coder): Sức khỏe: Dị ứng tôm" in question
        assert f"({on_day(0)}, bot thyca): Gia đình: Có con gái tên An" in question
        assert "Hôm nay hơi mệt" not in question and "chỉ mình bạn" not in question
        assert "Tên tôi là Minh" in question
        metas = headings(tmp_path)
        assert metas[coder].prof == (line_hash("Dị ứng tôm"),)
        assert metas[thyca].prof == (line_hash("Có con gái tên An"),)
        after = path.read_text(encoding="utf-8")
        assert after.split(PROFILE_AUTO_START)[0] == before.split(PROFILE_AUTO_START)[0]
        assert after.split(PROFILE_AUTO_END)[1] == before.split(PROFILE_AUTO_END)[1]
        assert await in_thread(sweep, app) == {"ran": False}
        assert len(model.prompts) == 1 and model.tools == [[]]
    finally:
        app.shutdown()
    app = two_bots(tmp_path, model)
    try:
        assert await in_thread(sweep, app) == {"ran": False}
        assert len(model.prompts) == 1
    finally:
        app.shutdown()


async def test_the_merge_leaves_nothing_in_any_chat(tmp_path: Path) -> None:
    app = open_app(tmp_path, model := MergeModel(add_each))
    try:
        await in_thread(user_turn, app, model)
        chat = app.bot_dm("thyca")["conversation_id"]
        before = [row.content for row in app._conversations.store.load(chat).messages]
        own = [row.content for row in app._runtime.internal_conversation("thyca", chat).messages]
        await note(app._memory_facade, "Sức khỏe", "Dị ứng tôm")
        assert (await in_thread(sweep, app))["ran"] is True
        assert [row.content for row in app._conversations.store.load(chat).messages] == before
        assert [row.content for row in
                app._runtime.internal_conversation("thyca", chat).messages] == own
        await in_thread(user_turn, app, model)
        assert "- Dị ứng tôm" in model.prompts[-1]
    finally:
        app.shutdown()


async def test_a_changed_note_runs_the_merge_and_the_newer_fact_wins(tmp_path: Path) -> None:
    def merge(facts: dict[str, str], present: dict[str, str]) -> dict:
        if not present:
            return add_each(facts, present)
        return {"add": [{"line": "Sống ở Hà Nội", "from": ["N1"],
                         "replaces": [{"line": "L1", "because": "N1"}]}]}

    app = open_app(tmp_path, model := MergeModel(merge))
    try:
        sid = await note(app._memory_facade, "Nhà", "Sống ở Huế")
        await in_thread(sweep, app)
        await call(app._memory_facade, "memory_note", memory_id=sid, summary="Đã dọn ra Hà Nội")
        assert await in_thread(sweep, app) == {"ran": True, "added": 1, "removed": 1}
        assert "[corrects what came from it before: L1]" in model.questions[1]
        assert lines_of(tmp_path) == ["Sống ở Hà Nội"]
        assert headings(tmp_path)[sid].prof == (line_hash("Sống ở Hà Nội"),)
        await call(app._memory_facade, "memory_note", memory_id=sid, important=True)
        assert await in_thread(sweep, app) == {"ran": False}
    finally:
        app.shutdown()


def merged(present: list[str], days: dict[str, str], facts: list[Fact], answer: dict) -> list[str]:
    known = {line_hash(line): day for line, day in days.items()}
    return merge_answer(json.dumps(answer), present, known, facts).lines


@pytest.mark.parametrize(("replaces", "kept"), [
    ([], True),
    ([{"line": "L1"}], True),
    ([{"line": "L1", "because": "N9"}], True),
    ([{"line": "L1", "because": "N2"}], True),
    (["L1"], True),
    ("L1", True),
    ([{"line": "L9", "because": "N1"}], True),
    ([{"line": "L1", "because": "N1"}], False),
])
def test_a_line_leaves_only_for_a_named_new_fact(replaces: object, kept: bool) -> None:
    facts = [Fact("a", "bot thyca", "ở Hà Nội", "2026-05-02"),
             Fact("b", "bot thyca", "tuổi 30", "2026-05-02")]
    answer = {"add": [{"line": "Nhà ở Hà Nội", "from": ["N1"], "replaces": replaces}]}
    lines = merged(["Sống tại Huế"], {"Sống tại Huế": "2026-05-01"}, facts, answer)
    assert lines == (["Sống tại Huế", "Nhà ở Hà Nội"] if kept else ["Nhà ở Hà Nội"])


def test_an_older_fact_never_removes_a_newer_line() -> None:
    facts = [Fact("a", "bot thyca", "ở Huế", "2026-05-01")]
    answer = {"add": [{"line": "Sống tại Huế", "from": ["N1"],
                       "replaces": [{"line": "L1", "because": "N1"}]}]}
    newer = {"Nhà ở Hà Nội": "2026-05-02"}
    assert merged(["Nhà ở Hà Nội"], newer, facts, answer) == ["Nhà ở Hà Nội", "Sống tại Huế"]
    assert merged(["Nhà ở Hà Nội"], {}, facts, answer) == ["Sống tại Huế"]


def test_a_line_that_the_new_one_says_completely_may_go_but_not_its_opposite() -> None:
    facts = [Fact("a", "bot thyca", "mèo tên Mun", "2026-05-01")]
    days = {"Nuôi mèo": "2026-05-09"}

    def run(line: str) -> list[str]:
        return merged(["Nuôi mèo"], days, facts, {"add": [
            {"line": line, "from": ["N1"], "replaces": [{"line": "L1", "because": "N1"}]}]})

    assert run("Nuôi mèo tên Mun") == ["Nuôi mèo tên Mun"]
    assert run("Không nuôi mèo tên Mun") == ["Nuôi mèo", "Không nuôi mèo tên Mun"]


@pytest.mark.parametrize("item", [
    {"line": "Bịa ra", "from": []}, {"line": "Bịa ra", "from": ["N7"]}, {"line": "", "from": ["N1"]},
    {"line": "<!-- x -->", "from": ["N1"]}, {"line": "## Mục", "from": ["N1"]},
    {"line": "x" * 301, "from": ["N1"]}, {"line": 5, "from": ["N1"]}, {"from": ["N1"]}, "chữ"])
def test_a_line_without_a_source_or_a_form_is_not_written(item: object) -> None:
    facts = [Fact("a", "bot thyca", "ở Huế", "2026-05-01")]
    result = merge_answer(json.dumps({"add": [item]}), ["Cũ"], {}, facts)
    assert result.lines == ["Cũ"] and result.handled == set()


@pytest.mark.parametrize("answer", ["xin lỗi", "[]", "{", "", RuntimeError("provider down")])
async def test_a_useless_answer_changes_nothing_and_waits(tmp_path: Path, answer: object) -> None:
    path = profile(tmp_path, "Thích trả lời ngắn")
    before = path.read_bytes()
    app = open_app(tmp_path, model := MergeModel(lambda facts, present: answer))
    try:
        await note(app._memory_facade, "Sức khỏe", "Dị ứng tôm")
        result = await in_thread(sweep, app)
        assert result["ran"] is True and "error" in result
        assert path.read_bytes() == before
        assert await in_thread(sweep, app) == {"ran": False}
        assert len(model.questions) == 1
        model.merge = add_each
        await note(app._memory_facade, "Gia đình", "Có con gái tên An")
        assert (await in_thread(sweep, app))["added"] == 2
        assert lines_of(tmp_path) == ["Thích trả lời ngắn", "Dị ứng tôm", "Có con gái tên An"]
    finally:
        app.shutdown()


async def test_a_fact_the_answer_leaves_out_is_asked_again(tmp_path: Path) -> None:
    def first_only(facts: dict[str, str], present: dict[str, str]) -> dict:
        return add_each({"N1": facts["N1"]}, present)

    app = open_app(tmp_path, model := MergeModel(first_only))
    try:
        await note(app._memory_facade, "Sức khỏe", "Dị ứng tôm")
        await note(app._memory_facade, "Gia đình", "Có con gái tên An")
        for added in (1, 1):
            assert (await in_thread(sweep, app))["added"] == added
        assert await in_thread(sweep, app) == {"ran": False}
        assert sorted(lines_of(tmp_path)) == ["Có con gái tên An", "Dị ứng tôm"]
        assert [question.count("\nN2 (") for question in model.questions] == [1, 0]
        model.merge = lambda facts, present: {}
        await note(app._memory_facade, "Công việc", "Làm kế toán")
        assert (await in_thread(sweep, app))["ran"] is True
        assert await in_thread(sweep, app) == {"ran": False}
        assert len(model.questions) == 3
    finally:
        app.shutdown()


async def test_a_dropped_fact_is_not_asked_again(tmp_path: Path) -> None:
    app = open_app(tmp_path, model := MergeModel(
        lambda facts, present: {"drop": [{"fact": "N1", "reason": "chuyện một lần"}]}))
    try:
        await note(app._memory_facade, "Hôm nay", "Đi xem phim")
        assert await in_thread(sweep, app) == {"ran": True, "added": 0, "removed": 0}
        assert await in_thread(sweep, app) == {"ran": False}
        assert not (tmp_path / "USER.md").is_file() or lines_of(tmp_path) == []
        assert len(model.questions) == 1
    finally:
        app.shutdown()


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
async def test_forgetting_a_note_takes_its_fact_out_of_the_profile(
    tmp_path: Path, newline: str
) -> None:
    own = OWN + "- Dị ứng tôm\n"
    path = profile(tmp_path, "Thích trả lời ngắn", own=own, newline=newline)
    before = path.read_bytes()
    app = two_bots(tmp_path, MergeModel(add_each))
    try:
        facade = app._memory_facade
        sid = await note(facade, "Sức khỏe", "Dị ứng tôm", bot="coder", chat="coder")
        await in_thread(sweep, app)
        assert lines_of(tmp_path) == ["Thích trả lời ngắn", "Dị ứng tôm"]
        assert await call(facade, "memory_forget", bot="coder", chat="coder", memory_id=sid) == "forgotten"
        assert lines_of(tmp_path) == ["Thích trả lời ngắn"]
        marks = PROFILE_AUTO_START.encode(), PROFILE_AUTO_END.encode()
        after = path.read_bytes()
        assert after.split(marks[0])[0] == before.split(marks[0])[0]
        assert after.split(marks[1])[1] == before.split(marks[1])[1]
        assert await in_thread(sweep, app) == {"ran": False}
        assert lines_of(tmp_path) == ["Thích trả lời ngắn"]
    finally:
        app.shutdown()


async def test_taking_the_mark_away_takes_the_fact_out_of_the_profile(tmp_path: Path) -> None:
    app = open_app(tmp_path, MergeModel(add_each))
    try:
        facade = app._memory_facade
        sid = await note(facade, "Sức khỏe", "Dị ứng tôm")
        await in_thread(sweep, app)
        await call(facade, "memory_note", memory_id=sid, summary="Dị ứng tôm nặng")
        assert headings(tmp_path)[sid].about_user is True
        await call(facade, "memory_note", memory_id=sid, about_user=False)
        meta = headings(tmp_path)[sid]
        assert (meta.about_user, meta.prof, lines_of(tmp_path)) == (False, (), [])
        assert await in_thread(sweep, app) == {"ran": False}
    finally:
        app.shutdown()


async def test_a_mark_that_comes_back_brings_the_fact_back(tmp_path: Path) -> None:
    app = open_app(tmp_path, model := MergeModel(add_each))
    try:
        facade = app._memory_facade
        sid = await note(facade, "Sức khỏe", "Dị ứng tôm")
        await in_thread(sweep, app)
        for marked, lines in ((False, []), (True, ["Dị ứng tôm"])):
            await call(facade, "memory_note", memory_id=sid, about_user=marked)
            assert (await in_thread(sweep, app))["ran"] is marked
            assert lines_of(tmp_path) == lines
        assert len(model.questions) == 2
    finally:
        app.shutdown()


async def test_a_note_forgotten_while_the_model_thinks_does_not_come_back(tmp_path: Path) -> None:
    sids: list[str] = []

    def forget(facts: dict[str, str], present: dict[str, str]) -> dict:
        if sids:
            app._memory_facade.forget(sids.pop())
        return add_each(facts, present)

    app = open_app(tmp_path, MergeModel(forget))
    try:
        sids.append(await note(app._memory_facade, "Sức khỏe", "Dị ứng tôm"))
        await note(app._memory_facade, "Gia đình", "Có con gái tên An")
        assert await in_thread(sweep, app) == {"ran": True, "outdated": True}
        assert lines_of(tmp_path) == []
        await in_thread(sweep, app)
        assert lines_of(tmp_path) == ["Có con gái tên An"]
    finally:
        app.shutdown()


async def test_a_line_that_joins_two_notes_leaves_with_either(tmp_path: Path) -> None:
    def merge(facts: dict[str, str], present: dict[str, str]) -> dict:
        if not present:
            return add_each(facts, present)
        return {"add": [{"line": "Nuôi mèo tên Mun", "from": ["N1"],
                         "replaces": [{"line": "L1", "because": "N1"}]}]}

    app = open_app(tmp_path, MergeModel(merge))
    try:
        facade = app._memory_facade
        first = await note(facade, "Thú cưng", "Nuôi mèo")
        await in_thread(sweep, app)
        second = await note(facade, "Tên mèo", "Mèo tên Mun")
        await in_thread(sweep, app)
        assert lines_of(tmp_path) == ["Nuôi mèo tên Mun"]
        metas = headings(tmp_path)
        assert metas[first].prof == metas[second].prof == (line_hash("Nuôi mèo tên Mun"),)
        facade.forget(first)
        assert lines_of(tmp_path) == []
    finally:
        app.shutdown()


async def test_forgetting_an_outdated_note_leaves_the_correction(tmp_path: Path) -> None:
    def merge(facts: dict[str, str], present: dict[str, str]) -> dict:
        if not present:
            return add_each(facts, present)
        return {"add": [{"line": "Sống ở Hà Nội", "from": ["N1"],
                         "replaces": [{"line": "L1", "because": "N1"}]}]}

    app = open_app(tmp_path, MergeModel(merge))
    try:
        old = await note(app._memory_facade, "Nhà", "Sống ở Huế")
        await in_thread(sweep, app)
        await note(app._memory_facade, "Dọn nhà", "Đã sống ở Hà Nội")
        await in_thread(sweep, app)
        app._memory_facade.forget(old)
        assert lines_of(tmp_path) == ["Sống ở Hà Nội"]
    finally:
        app.shutdown()


async def test_a_marked_note_stands_alone(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    plain = await note(facade, "Sức khỏe", "Hôm nay đau đầu", about_user=None)
    marked = await note(facade, "Sức khỏe", "Dị ứng tôm từ nhỏ")
    later = await note(facade, "Sức khỏe", "Tối nay ngủ sớm", about_user=None)
    assert plain == later != marked
    metas = headings(tmp_path)
    assert (metas[plain].about_user, metas[marked].about_user) == (False, True)
    copy = await note(facade, "Sức khỏe", "Tối nay ngủ sớm")
    assert copy not in (plain, marked) and headings(tmp_path)[plain].about_user is False
    assert await note(facade, "Sức khỏe", "Dị ứng tôm từ nhỏ", about_user=None) == marked
    assert headings(tmp_path)[marked].about_user is True


async def test_a_plain_note_never_joins_a_marked_one(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    marked = await note(facade, "Sức khỏe", "Dị ứng tôm từ nhỏ")
    plain = await note(facade, "Sức khỏe", "Chuyện này chỉ mình bạn biết", about_user=None)
    assert plain != marked
    assert [note.text for note in read_user_notes(facade.writer)] == ["Sức khỏe: Dị ứng tôm từ nhỏ"]


async def test_saying_a_single_note_again_with_the_mark_marks_it(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    sid = await note(facade, "Sức khỏe", "Dị ứng tôm từ nhỏ", about_user=None)
    assert await note(facade, "Sức khỏe", "Dị ứng tôm từ nhỏ") == sid
    assert headings(tmp_path)[sid].about_user is True
    habit = await note(facade, "Cà phê", "Uống cà phê đen", about_user=None, habit="cà phê đen")
    assert await note(facade, "Cà phê", "Uống cà phê đen", habit="cà phê đen") == habit
    assert headings(tmp_path)[habit].about_user is True


async def test_wrong_input_is_refused(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    with pytest.raises(ValueError, match="about_user must be true or false"):
        await note(facade, "a", "b c d", about_user="có")
    task = facade.remember("Việc", "ghi", task=TASK, status="open")
    with pytest.raises(ValueError, match="for notes, not for tasks"):
        await call(facade, "memory_note", memory_id=task, about_user=True)
    assert headings(tmp_path)[task].about_user is False


async def test_a_repeated_habit_does_not_run_the_merge_every_day(tmp_path: Path) -> None:
    write_day(tmp_path, on_day(-2), card(
        "09:00", "Cà phê", "Uống cà phê đen", id="aaaaaaaa", imp=4, bots=["thyca"], kind="habit",
        habit="cà phê đen", about_user=True))
    app = open_app(tmp_path, model := MergeModel(add_each))
    try:
        await in_thread(sweep, app)
        assert len(model.questions) == 1 and f"({on_day(-2)}, bot thyca)" in model.questions[0]
        assert await note(app._memory_facade, "Cà phê", "Lại cà phê đen",
                          habit="cà phê đen") == f"{on_day(-2)}#aaaaaaaa"
        assert await in_thread(sweep, app) == {"ran": False}
    finally:
        app.shutdown()


async def test_the_memory_job_can_mark_a_fact(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    model = Model(lambda prompt: {"tool": "memory_note", "args": {
        "topic": "Sức khỏe", "summary": "Dị ứng tôm", "about_user": True, "important": True}})
    out = await jobs.extract_memories(model, facade, "user: mình dị ứng tôm nhé", bot_id="coder",
                                      chat="coder")
    meta = headings(tmp_path)[out["written"][0]]
    assert (meta.about_user, meta.importance, meta.bots) == (True, 5, ("coder",))
    assert "about_user=true" in model.prompts[0]


async def test_a_note_from_a_group_room_counts_too(tmp_path: Path) -> None:
    app = two_bots(tmp_path, MergeModel(add_each))
    try:
        group = app.create(["thyca", "coder"], title="nhóm")["conversation_id"]
        await note(app._memory_facade, "Công việc", "Làm kế toán", bot="coder", chat=group)
        await in_thread(sweep, app)
        assert lines_of(tmp_path) == ["Làm kế toán"]
    finally:
        app.shutdown()


async def test_an_expired_note_leaves_its_line(tmp_path: Path) -> None:
    app = open_app(tmp_path, MergeModel(add_each))
    try:
        await note(app._memory_facade, "Sức khỏe", "Dị ứng tôm")
        await in_thread(sweep, app)
    finally:
        app.shutdown()
    path = tmp_path / "memory" / f"{on_day(0)}.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r'"exp":"\d{4}', '"exp":"2020', text), encoding="utf-8")
    app = open_app(tmp_path, MergeModel(add_each))
    try:
        assert read_user_notes(app._memory_facade.writer) == []
        assert await in_thread(sweep, app) == {"ran": False}
        assert lines_of(tmp_path) == ["Dị ứng tôm"]
    finally:
        app.shutdown()


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
async def test_marks_in_a_file_changed_by_hand_or_of_an_older_version(
    tmp_path: Path, newline: str
) -> None:
    path = write_day(
        tmp_path, on_day(-1),
        card("08:00", "Bản cũ", "Ghi chú của bản trước", id="0000000a", imp=3)
        + card("09:00", "Sức khỏe", "Dị ứng tôm", id="0000000b", imp=3, about_user=True)
        + card("10:00", "Gõ sai", "Dấu này không phải đúng sai", id="0000000c", imp=3,
               about_user="yes", prof="hỏng")
        + card("11:00", "Gia đình", "Có con gái tên An", id="0000000d", imp=3,
               about_user=True, prof=["hỏng", 7]),
        newline=newline,
    )
    def written() -> list[str]:
        return [line for line in path.read_text(encoding="utf-8").splitlines() if line[:2] != "##"]

    before = written()
    app = open_app(tmp_path, model := MergeModel(add_each))
    try:
        assert (await in_thread(sweep, app))["added"] == 2
        assert lines_of(tmp_path) == ["Dị ứng tôm", "Có con gái tên An"]
        assert "bản trước" not in model.questions[0] and "Dấu này" not in model.questions[0]
        assert written() == before
        metas = headings(tmp_path)
        assert metas[f"{on_day(-1)}#0000000b"].prof == (line_hash("Dị ứng tôm"),)
        assert metas[f"{on_day(-1)}#0000000d"].prof == (line_hash("Có con gái tên An"),)
        await call(app._memory_facade, "memory_forget", memory_id=f"{on_day(-1)}#0000000d")
        assert lines_of(tmp_path) == ["Dị ứng tôm"]
    finally:
        app.shutdown()


@pytest.mark.parametrize("zone", ["Pacific/Kiritimati", "Etc/GMT+12"])
async def test_the_day_of_a_fact_is_the_day_of_the_user(tmp_path: Path, zone: str) -> None:
    app = open_app(tmp_path, model := MergeModel(add_each), tz=zone)
    try:
        await note(app._memory_facade, "Sức khỏe", "Dị ứng tôm")
        await in_thread(sweep, app)
        today = on_day(0, tz=ZoneInfo(zone))
        assert f"({today}, bot thyca): Sức khỏe: Dị ứng tôm" in model.questions[0]
        state = json.loads(
            (tmp_path / "bots/thyca/workspace/profile_merge.json").read_text(encoding="utf-8"))
        assert state["days"] == {line_hash("Dị ứng tôm"): today}
    finally:
        app.shutdown()


async def reworded_note(tmp_path: Path, other_line: str | None = None,
                        bot: str = "thyca") -> tuple[str, str]:
    model = MergeModel(add_each)
    if other_line is not None:
        def two(facts: dict[str, str], present: dict[str, str]) -> dict:
            key = next(iter(facts))
            return {"add": [{"line": line, "from": [key], "replaces": []}
                            for line in ("Dị ứng tôm", other_line)]}
        model = MergeModel(two)
    app = open_app(tmp_path, model)
    try:
        sid = await note(app._memory_facade, "Sức khỏe", "Dị ứng tôm", bot=bot)
        await in_thread(sweep, app)
    finally:
        app.shutdown()
    lines = ["Dị ứng hải sản nặng"] + ([other_line] if other_line else [])
    profile(tmp_path, *lines)
    return sid, "Dị ứng hải sản nặng"


async def test_reworded_profile_line_is_reported_to_thyca_without_touching_it(tmp_path: Path) -> None:
    sid, reworded = await reworded_note(tmp_path)
    answer = await call(open_memory(tmp_path), "memory_forget", memory_id=sid, bot="thyca")
    assert answer == (
        "forgotten\n"
        "a line that came from this note is no longer in the shared profile word for word: "
        "it was reworded or taken out. Check whether one of these still says it:\n"
        f"- {reworded}\n"
        "If so, take it out with profile_update."
    )
    assert lines_of(tmp_path) == [reworded]


async def test_reworded_profile_line_is_reported_to_another_bot_and_to_none(tmp_path: Path) -> None:
    for bot in ("coder", None):
        root = tmp_path / str(bot)
        sid, reworded = await reworded_note(root, bot=bot or "thyca")
        answer = await call(open_memory(root), "memory_forget", memory_id=sid, bot=bot)
        assert answer == (
            "forgotten\n"
            "a line that came from this note is no longer in the shared profile word for word: "
            "it was reworded or taken out. Check whether one of these still says it:\n"
            f"- {reworded}\n"
            "If so, tell the user; only Thyca can take it out."
        )
        assert lines_of(root) == [reworded]


async def test_reworded_profile_line_is_returned_by_the_forget_api(tmp_path: Path) -> None:
    sid, reworded = await reworded_note(tmp_path)
    status, body = memory_endpoint(open_memory(tmp_path), "forget", {"memory_id": sid})
    assert (status, body) == (200, {"ok": True, "profile_lines": [reworded]})
    assert lines_of(tmp_path) == [reworded]


async def test_untouched_profile_line_is_removed_with_the_old_answer(tmp_path: Path) -> None:
    app = open_app(tmp_path, MergeModel(add_each))
    try:
        facade = app._memory_facade
        first = await note(facade, "Sức khỏe", "Dị ứng tôm")
        second = await note(facade, "Nhà", "Sống ở Huế")
        await in_thread(sweep, app)
        result = facade.forget(first)
        assert result.cards == [] and result.profile_lines == []
        assert await call(facade, "memory_forget", memory_id=second) == "forgotten"
    finally:
        app.shutdown()
    assert lines_of(tmp_path) == []


async def test_two_profile_lines_one_reworded_removes_the_other_and_lists_the_rest(tmp_path: Path) -> None:
    sid, reworded = await reworded_note(tmp_path, other_line="Sống ở Hà Nội")
    assert set(lines_of(tmp_path)) == {reworded, "Sống ở Hà Nội"}
    answer = await call(open_memory(tmp_path), "memory_forget", memory_id=sid)
    assert lines_of(tmp_path) == [reworded]
    assert f"- {reworded}\nIf so, take it out with profile_update." in answer
    assert "Sống ở Hà Nội" not in answer


async def test_note_without_prof_keeps_the_old_answer(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    plain = await note(facade, "Sức khỏe", "Hôm nay đau đầu", about_user=None)
    assert await call(facade, "memory_forget", memory_id=plain) == "forgotten"
    sid = await note(facade, "Nhà", "Sống ở Huế", about_user=None)
    assert memory_endpoint(facade, "forget", {"memory_id": sid}) == (200, {"ok": True})


async def test_profile_empty_after_the_line_was_taken_out_gives_no_hint(tmp_path: Path) -> None:
    app = open_app(tmp_path, MergeModel(add_each))
    try:
        facade = app._memory_facade
        sid = await note(facade, "Sức khỏe", "Dị ứng tôm")
        await in_thread(sweep, app)
        update_profile_block(facade.thyca_dir / "USER.md", [], lock_for=facade.writer.lock_for)
        assert lines_of(tmp_path) == []
        assert await call(facade, "memory_forget", memory_id=sid) == "forgotten"
    finally:
        app.shutdown()
    assert lines_of(tmp_path) == []

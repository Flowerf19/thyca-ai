"""Rules M4 and M6 of ``.agents/decisions/2026-12-25-memory-rules.md`` for habits.

A habit stands in its day entry, in the ``USER.md`` of its bot and in the shared
profile. Written from the rules through a real app; only the model is scripted.
"""
from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

import pytest
from memory_world import call, card, headings, on_day, open_memory, write_day
from test_memory_rules import Life, new_task

HABIT = "cà phê đen"
MERGE = "NEW FACTS (day, source):"


@pytest.fixture
def life(tmp_path: Path):
    world = Life(tmp_path)
    coder = world.app._bots.require("coder")
    world.app._bots.update_card("coder", replace(coder, tools=(*coder.tools, "memory_forget")))
    yield world
    world.app.shutdown()


def habit(label: str = HABIT, **more) -> tuple[str, dict]:
    return "memory_note", {
        "topic": "Thói quen", "summary": f"nói là {label}", "habit": label, "explicit": True, **more}


def own(life: Life, bot: str = "coder") -> str:
    path = life.root / "bots" / bot / "USER.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def shared(life: Life) -> str:
    return (life.root / "USER.md").read_text(encoding="utf-8")


def forget(life: Life, bot: str = "thyca", **args) -> str:
    return life.answer_of("memory_forget", args or {"memory_id": life.note()}, bot=bot)


def merge_questions(life: Life) -> str:
    return "\n".join(prompt for prompt in life.model.prompts if MERGE in prompt)


@pytest.mark.parametrize("bot", ["coder", "thyca"])
def test_m6_a_forgotten_habit_is_gone_from_every_place(life: Life, bot: str) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.pause()
    assert HABIT in own(life) and HABIT in shared(life)
    assert "forgotten" in forget(life, bot)
    assert HABIT not in own(life) + shared(life) + life.files()
    life.pause()
    life.pause()
    assert HABIT not in own(life) + shared(life)
    assert f"- {HABIT}" not in life.say("chào", bot="coder")


def test_m6_the_line_of_a_forgotten_habit_goes_in_the_words_of_the_merge(life: Life) -> None:
    answer = life.model.answer

    def reworded(prompt: str) -> object:
        said = answer(prompt)
        return said.replace(json.dumps(HABIT), json.dumps("Mỗi sáng một ly đen đá")) if MERGE in prompt else said

    life.model.answer = reworded
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.pause()
    assert "ly đen đá" in shared(life)
    forget(life)
    assert "ly đen đá" not in shared(life)


def test_m6_the_line_stays_while_another_entry_carries_the_habit(life: Life) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.say("mình uống cà phê đen", habit(), bot="thyca")
    life.pause()
    of_coder = next(key for key, meta in headings(life.root).items() if meta.bots == ("coder",))
    forget(life, memory_id=of_coder)
    life.pause()
    assert HABIT not in own(life)
    assert HABIT in own(life, "thyca") and HABIT in shared(life)
    forget(life)
    assert HABIT not in own(life, "thyca") + shared(life)


def test_m6_what_the_user_typed_stays(life: Life) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.pause()
    typed = f"\n## Ghi tay\n- {HABIT}\n"
    for path in (life.root / "USER.md", life.root / "bots" / "coder" / "USER.md"):
        path.write_text(path.read_text(encoding="utf-8") + typed, encoding="utf-8")
    forget(life)
    life.pause()
    assert own(life).count(HABIT) == 1 and own(life).endswith(typed)
    assert shared(life).count(HABIT) == 1 and shared(life).endswith(typed)


@pytest.mark.parametrize("bot", ["coder", "thyca"])
def test_m6_a_habit_whose_entries_expired_can_be_forgotten(life: Life, bot: str) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.pause()
    life.days(100)
    life.say("chào", new_task())
    assert HABIT not in life.files() and HABIT in own(life) and HABIT in shared(life)
    assert "forgotten" in forget(life, bot, habit="Cà phê ĐEN")
    life.pause()
    assert HABIT not in own(life) + shared(life)


def test_m6_forgetting_by_label_takes_no_living_entry(life: Life) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.pause()
    assert life.note() in forget(life, "coder", habit=HABIT)
    assert HABIT in life.files() and HABIT in own(life)
    assert "habit not found" in forget(life, "coder", habit="trà sen")
    assert "either memory_id or habit" in forget(life, "coder", habit=HABIT, memory_id=life.note())


def test_m4_a_private_habit_stays_with_its_bot(life: Life) -> None:
    life.say("chỉ mình bạn biết thôi", habit(about_user=False), bot="coder")
    life.pause()
    assert f"- {HABIT}" in life.say("chào", bot="coder")
    life.days(100)
    life.say("chào", new_task(), bot="coder")
    (life.root / "bots/thyca/workspace/profile_merge.json").unlink(missing_ok=True)
    life.pause()
    assert HABIT not in life.files() and HABIT in own(life)
    assert HABIT not in shared(life) + merge_questions(life)
    assert HABIT not in life.say("chào")


def test_m4_a_private_habit_of_thyca_is_not_merged_either(life: Life) -> None:
    life.say("đừng ghi vào hồ sơ chung", habit(about_user=False))
    life.pause()
    assert HABIT in own(life, "thyca")
    assert HABIT not in shared(life) + merge_questions(life)


@pytest.mark.parametrize("bot", ["coder", "thyca"])
def test_m4_a_private_habit_said_again_after_its_entry_expired_stays_private(life: Life, bot: str) -> None:
    life.say("chỉ mình bạn biết thôi", habit(about_user=False), bot=bot)
    life.pause()
    life.days(100)
    life.say("vẫn uống như cũ", habit(), bot=bot)
    life.pause()
    assert HABIT in own(life, bot)
    assert HABIT not in shared(life) + merge_questions(life)


def test_m4_a_habit_without_the_mark_is_shared_as_before(life: Life) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.pause()
    assert HABIT in shared(life) and HABIT in merge_questions(life)


@pytest.mark.parametrize("again", [False, True])
def test_m4_a_habit_made_private_later_leaves_the_profile(life: Life, again: bool) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    life.pause()
    assert HABIT in shared(life)
    asked = len(life.model.prompts)
    mark = habit(about_user=False) if again else (
        "memory_note", {"memory_id": life.note(), "about_user": False})
    life.say("à, chỉ mình bạn biết thôi", mark, bot="coder")
    assert HABIT not in shared(life) and HABIT in own(life)
    life.days(0)
    life.pause()
    assert HABIT not in shared(life)
    assert not any(MERGE in prompt and HABIT in prompt for prompt in life.model.prompts[asked:])


def test_m4_a_private_habit_may_be_shared_later(life: Life) -> None:
    life.say("chỉ mình bạn biết thôi", habit(about_user=False), bot="coder")
    life.pause()
    life.say("cả đội biết cũng được", habit(about_user=True), bot="coder")
    life.pause()
    assert HABIT in shared(life) and "private" not in own(life)


def test_an_unfinished_auto_block_of_a_user_file_is_left_alone(life: Life) -> None:
    life.say("mình uống cà phê đen", habit(), bot="coder")
    path = life.root / "bots" / "coder" / "USER.md"
    broken = re.sub(r"<!-- habits:auto:end -->\n", "", own(life)) + "chữ của mình\n"
    path.write_text(broken, encoding="utf-8")
    forget(life)
    assert own(life) == broken


async def test_old_day_files_keep_their_words(tmp_path: Path) -> None:
    write_day(tmp_path, on_day(-1), card(
        "09:00", "Cà phê", "uống đen", id="aaaaaaaa", imp=4, bots=["coder"], kind="habit",
        habit=HABIT, habit_explicit=True))
    before = (tmp_path / "memory" / f"{on_day(-1)}.md").read_text(encoding="utf-8")
    facade = open_memory(tmp_path)
    await call(facade, "memory_note", bot="coder", topic="khác", summary="việc khác")
    assert (tmp_path / "memory" / f"{on_day(-1)}.md").read_text(encoding="utf-8") == before
    sid = json.loads(await call(
        facade, "memory_note", bot="coder", topic="r", summary="r", habit="trà", about_user=False)
    )["memory_id"]
    meta = headings(tmp_path)[sid]
    assert (meta.private, meta.about_user) == (True, False)

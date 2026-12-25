"""The rules of ``.agents/decisions/2026-12-25-group-memory.md``, one test group per rule.

Written from the table, not from the code: a real app with two bots in one group.
Only the model is scripted.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from memory_world import Model, two_bots
from seeded_config import seeded_config

from thyca.conversations.runtime.summary import summary_instruction

PLAN = "Kho hàng mở cửa lúc 7 giờ sáng"
ANSWER = "Tôi sẽ mang theo 12 thùng sơn"
SECRET = "Mật khẩu cửa sau là hoa hồng"


class Group:
    """One group with Thyca and Coder; ``failing`` makes the next answers fail."""

    def __init__(self, root: Path) -> None:
        self.root, self.failing, self.reply = root, False, "vâng ạ"
        self.model = Model(self._answer)
        self.app = two_bots(root, self.model)
        self.room = self.app.create(bots=["thyca", "coder"])["conversation_id"]

    def _answer(self, prompt: str) -> object:
        if self.failing:
            return RuntimeError("provider down")
        if prompt.startswith(summary_instruction()):
            return "tóm tắt"
        return self.reply

    def say(self, text: str, reply: str = "vâng ạ", room: str | None = None) -> str:
        """One message of the user. Returns the prompt the answering bot saw."""
        self.reply, seen = reply, len(self.model.prompts)
        self.app.turn(room or self.room, text)
        return self.model.prompts[seen]

    def fail(self, text: str) -> None:
        self.failing = True
        with pytest.raises(RuntimeError, match="provider down"):
            self.app.turn(self.room, text)
        self.failing = False

    def restart(self) -> None:
        self.app.shutdown()
        self.app = two_bots(self.root, self.model)

    def rows(self) -> list[str]:
        found = self.app._conversations.store.load(self.room)
        return [row.content for row in found.messages if row.role != "system"]


@pytest.fixture
def small(monkeypatch) -> None:
    """A model with little room, so that a log of a few messages can be shortened."""
    config = seeded_config()
    config = replace(config, limits=replace(config.limits, contextTokens=32_000))
    monkeypatch.setattr("memory_world.seeded_config", lambda: config)


@pytest.fixture
def group(tmp_path: Path):
    world = Group(tmp_path)
    yield world
    world.app.shutdown()


def test_g1_what_was_read_is_still_known_in_later_turns(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    first = group.say("@coder bạn nghe chưa?")
    assert PLAN in first and ANSWER in first
    for text in ("@coder nhắc lại nhé", "@coder lần nữa"):
        later = group.say(text)
        assert PLAN in later and ANSWER in later


def test_g1_a_restart_changes_nothing(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    group.say("@coder bạn nghe chưa?")
    group.restart()
    later = group.say("@coder nhắc lại nhé")
    assert PLAN in later and ANSWER in later


def test_g2_each_message_reaches_the_bot_once(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    group.say("@coder câu một")
    group.say("@thyca thêm một ý: sơn màu xanh")
    group.say("@coder câu hai")
    last = group.say("@coder câu ba")
    for words in (PLAN, ANSWER, "sơn màu xanh", "câu một", "câu hai", "câu ba"):
        assert last.count(words) == 1, words


def test_g2_a_failed_turn_loses_and_repeats_nothing(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    group.fail("@coder câu hỏng")
    later = group.say("@coder câu sau")
    for words in (PLAN, ANSWER, "câu hỏng", "câu sau"):
        assert later.count(words) == 1, words


def test_g2_a_retry_loses_and_repeats_nothing(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    group.fail("@coder câu hỏng")
    seen, group.reply = len(group.model.prompts), "đã làm lại"
    group.app.turn(group.room, "", retry=True)
    for prompt in (group.model.prompts[seen], group.say("@coder câu sau")):
        for words in (PLAN, ANSWER, "câu hỏng"):
            assert prompt.count(words) == 1, words


def test_g2_a_shortened_log_does_not_bring_old_messages_back(small, group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    for number in range(7):
        group.say(f"@coder câu {number}", "dài " * 2500)
    group.app.compact_conversation(group.room)
    later = group.say("@coder câu cuối")
    assert "tóm tắt" in later and PLAN not in later and ANSWER not in later


def test_g3_the_summary_is_made_from_group_messages_too(small, group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    for number in range(7):
        group.say(f"@coder câu {number}", "dài " * 2500)
    group.app.compact_conversation(group.room)
    summaries = [text for text in group.model.prompts
                 if text.startswith(summary_instruction())]
    told = [text for text in summaries if "câu 0" in text]
    assert told and all(PLAN in text and ANSWER in text for text in told)
    for text in told:
        line = next(line for line in text.splitlines() if ANSWER in line)
        assert not line.startswith("User:")


def test_g4_words_of_others_are_not_words_of_the_user(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    group.say("@coder mình thích trà")
    seen = len(group.model.prompts)
    group.app.sweep_idle_conversations(idle_s=0)
    jobs = [text for text in group.model.prompts[seen:] if "mình thích trà" in text]
    assert jobs
    for text in jobs:
        before = text[:text.index("mình thích trà")]
        assert before[before.rindex("\n["):].startswith("\n[user ")
        if ANSWER in text:
            before = text[:text.index(ANSWER)]
            heads = [line for line in before.splitlines()
                     if line.startswith(("[user ", "[assistant ", "[group "))]
            assert heads[-1].startswith("[group ")


def test_g5_private_chats_and_groups_stay_apart(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    private = group.app.bot_dm("coder")["conversation_id"]
    group.say(SECRET, "đã rõ", room=private)
    for text in ("@coder câu một", "@coder câu hai"):
        assert SECRET not in group.say(text)
    prompt = group.say("chào riêng", room=private)
    assert SECRET in prompt and PLAN not in prompt and ANSWER not in prompt


def test_g6_the_group_chat_and_its_count_stay_the_same(group: Group) -> None:
    group.say(f"@thyca {PLAN}", ANSWER)
    group.say("@coder câu một", "được")
    group.say("@coder câu hai", "xong")
    assert group.rows() == [f"@thyca {PLAN}", ANSWER, "@coder câu một", "được",
                            "@coder câu hai", "xong"]
    row = next(item for item in group.app.list_payload()["conversations"]
               if item["conversation_id"] == group.room)
    assert row["turns"] == 3

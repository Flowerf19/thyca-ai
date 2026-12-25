"""The retry button answers the question it stands under.

Written from rule K5 of ``.agents/decisions/2026-12-25-key-address.md``: a turn
whose key is refused fails before the bot has seen the question; the retry must
answer that question, not an older one.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from seeded_config import seeded_config
from test_key_address import Provider, by_hand

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.configs import ConfigError, load, save
from thyca.vault import DEFAULT_PASSPHRASE, VaultService


class Home:
    def __init__(self, root: Path) -> None:
        self.root, self.home, self.foreign = root, Provider(), Provider()
        self.config = root / "config.json"
        vault = VaultService(root, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
        vault.unlock(DEFAULT_PASSPHRASE)
        base = seeded_config()
        name = base.defaultProvider or next(iter(base.providers))
        self.name = name
        entry = replace(base.providers[name], baseUrl=self.home.url, apiKey="sk-stored", api="openai_chat")
        save(replace(base, providers={name: entry}, defaultProvider=name), self.config, vault=vault)
        self.app = ChatApp(root, load(self.config, vault=vault), vault=vault)
        self.app._bots.create(BotCard(bot_id="coder", name="Coder", role="Coder", description="viết code"))

    def close(self) -> None:
        self.app.shutdown()
        self.home.close()
        self.foreign.close()

    def refused(self, room: str, text: str = "", **more) -> None:
        before = self.config.read_text(encoding="utf-8")
        by_hand(self.config, lambda raw: raw["providers"][self.name].update(baseUrl=self.foreign.url))
        with pytest.raises(ConfigError):
            self.app.turn(room, text, **more)
        assert self.foreign.keys == []
        self.config.write_text(before, encoding="utf-8")

    def asked(self) -> str:
        """The messages of the last request, without the system prompt."""
        messages = json.loads(self.home.bodies[-1])["messages"]
        return "\n".join(str(row["content"]) for row in messages if row["role"] != "system")

    def users(self, room: str) -> list[str]:
        return [row.content for row in self.app._conversations.store.load(room).messages if row.role == "user"]


@pytest.fixture
def world(tmp_path: Path):
    home = Home(tmp_path)
    yield home
    home.close()


@pytest.mark.parametrize("second", ["câu hai", "câu một"])
def test_a_retry_answers_the_question_that_failed(world: Home, second: str) -> None:
    room = world.app.bot_dm("coder")["conversation_id"]
    world.app.turn(room, "câu một")
    world.refused(room, second)
    world.refused(room, retry=True)
    world.app.turn(room, "", retry=True)
    assert world.asked().rstrip().rsplit("pong", 1)[-1].count(second) == 1
    assert world.asked().count("pong") == 1
    assert world.users(room) == ["câu một", second]
    world.app.turn(room, "câu ba")
    assert world.asked().count("pong") == 2
    assert world.users(room) == ["câu một", second, "câu ba"]


def test_the_first_question_of_a_chat_can_be_retried(world: Home) -> None:
    room = world.app.bot_dm("coder")["conversation_id"]
    world.refused(room, "câu đầu")
    world.app.turn(room, "", retry=True)
    assert world.asked().count("câu đầu") == 1 and world.users(room) == ["câu đầu"]


def test_in_a_group_the_question_and_the_unread_messages_come_once(world: Home) -> None:
    room = world.app.create(bots=["thyca", "coder"])["conversation_id"]
    world.app.turn(room, "@coder câu một")
    world.app.turn(room, "@thyca kho mở lúc 7 giờ")
    world.refused(room, "@coder kho mở mấy giờ")
    world.app.turn(room, "", retry=True)
    for words in ("câu một", "kho mở lúc 7 giờ", "kho mở mấy giờ"):
        assert world.asked().count(words) == 1, words
    world.app.turn(room, "@coder câu cuối")
    for words in ("câu một", "kho mở lúc 7 giờ", "kho mở mấy giờ", "câu cuối"):
        assert world.asked().count(words) == 1, words


def test_a_retry_of_an_answered_question_replaces_the_answer_for_the_bot(world: Home) -> None:
    room = world.app.bot_dm("coder")["conversation_id"]
    world.app.turn(room, "câu một")
    world.app.turn(room, "", retry=True)
    assert world.asked().count("câu một") == 1 and world.users(room) == ["câu một"]


def test_the_first_question_of_a_second_room_can_be_retried(world: Home) -> None:
    dm = world.app.bot_dm("coder")["conversation_id"]
    world.app.turn(dm, "câu một")
    room = world.app.create(bots=["thyca", "coder"])["conversation_id"]
    world.refused(room, "@coder câu đầu của nhóm")
    world.app.turn(room, "", retry=True)
    assert world.asked().count("câu đầu của nhóm") == 1
    assert world.users(room) == ["@coder câu đầu của nhóm"] and world.users(dm) == ["câu một"]

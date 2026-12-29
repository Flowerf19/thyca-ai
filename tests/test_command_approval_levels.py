"""Thyca asks before it lets a bot do more with commands.

Rule C8 of ``.agents/decisions/2026-12-29-command-approval.md``.
"""
from __future__ import annotations

import time

import pytest
from approval_world import DENIED_CHANGE, NOBODY_CHANGE, World, edit, until, world

from thyca.bots.card import BotModel

__all__ = ["world"]


@pytest.mark.parametrize("own", ["ask", "allow"])
@pytest.mark.parametrize("target", ["coder", "thyca"])
def test_thyca_asks_before_it_lets_a_bot_run_freely(
    world: World, own: str, target: str
) -> None:
    if own == "allow" and target == "thyca":
        pytest.skip("already at the highest level")
    world.set_card("thyca", bash=own)
    turn = world.start("thyca", [edit(target, bash="allow")])
    card = turn.card()
    assert card == {
        "type": "approval.requested", "request_id": card["request_id"], "bot_id": "thyca",
        "kind": "command_level", "tool": "bot_edit_card", "target_bot_id": target,
        "from_level": "ask", "to_level": "allow", "choices": ["once", "deny"]}
    assert world.level(target) == "ask"
    assert world.answer(card, "always")[0] == 400
    assert turn.closed() == [] and world.level(target) == "ask"
    world.answer(card, "deny")
    turn.done()
    assert world.level(target) == "ask" and world.results("thyca") == [DENIED_CHANGE]
    again = world.start("thyca", [edit(target, bash="allow")])
    world.answer(again.card(), "once")
    again.done()
    assert world.level(target) == "allow"


@pytest.mark.parametrize(("before", "patch", "levels"), [
    ({"bash": "deny"}, {"bash": "ask"}, ("deny", "ask")),
    ({"bash": "allow", "tools": ()}, {"tools": ["bash"]}, ("deny", "allow")),
    ({"bash": "allow", "hidden_tools": ("bash",)}, {"hidden_tools": []}, ("deny", "allow")),
])
def test_every_way_to_raise_the_level_asks(world: World, before, patch, levels) -> None:
    world.set_card("coder", **before)
    turn = world.start("thyca", [edit("coder", **patch)])
    card = turn.card()
    assert (card["from_level"], card["to_level"]) == levels
    unchanged = world.app._bots.require("coder")
    world.answer(card, "deny")
    turn.done()
    assert world.app._bots.require("coder") == unchanged


@pytest.mark.parametrize(("before", "patch"), [
    ({}, {"role": "Người viết"}),
    ({}, {"bash": "ask"}),
    ({}, {"bash": "deny"}),
    ({"bash": "allow"}, {"bash": "ask"}),
    ({"bash": "allow"}, {"tools": []}),
    ({"tools": ()}, {"bash": "allow"}),
])
def test_a_change_that_gives_nothing_more_does_not_ask(world: World, before, patch) -> None:
    world.set_card("coder", **before)
    turn = world.start("thyca", [edit("coder", **patch)]).done()
    assert turn.cards() == [] and '"ok": true' in world.results("thyca")[0]


@pytest.mark.parametrize("patch", [{"bot_id": "khong-co", "bash": "allow"},
                                   {"bot_id": "coder", "bash": "always"}])
def test_a_change_that_would_fail_anyway_does_not_ask(world: World, patch: dict) -> None:
    turn = world.start("thyca", [("bot_edit_card", patch)]).done()
    assert turn.cards() == [] and '"ok"' not in world.results("thyca")[0]


def test_two_changes_at_once_cannot_add_up_to_more_than_was_shown(world: World) -> None:
    world.set_card("coder", bash="ask", tools=())
    turn = world.start("thyca", [edit("coder", tools=["bash"]), edit("coder", bash="allow")])
    for card in (turn.card(),):
        assert card["to_level"] == "ask"
        until(lambda: world.level("coder") == "allow")
        world.answer(card, "once")
    turn.done()
    now = world.app._bots.require("coder")
    assert not (now.bash == "allow" and "bash" in now.tools)
    assert any("card changed while the question was open" in text
               for text in world.results("thyca"))


def test_a_card_that_changed_while_the_question_was_open_is_refused(world: World) -> None:
    turn = world.start("thyca", [edit("coder", bash="allow")])
    card = turn.card()
    world.set_card("coder", bash="deny")
    world.answer(card, "once")
    turn.done()
    assert world.level("coder") == "deny"
    assert world.results("thyca") == [
        "not run: the bot's card changed while the question was open. Ask again."]


def test_a_bot_whose_model_is_gone_is_no_way_around_the_question(world: World) -> None:
    world.set_card("coder", model=BotModel(id="model-da-go"))
    turn = world.start("thyca", [edit("coder", bash="allow")])
    world.answer(turn.card(), "deny")
    turn.done()
    assert world.level("coder") == "ask"


def test_a_new_bot_and_its_raise_in_one_reply_still_need_a_yes(world: World) -> None:
    turn = world.start("thyca", [new_bot(tools=["bash"]), edit("moi", bash="allow")])
    time.sleep(1)
    for card in turn.cards():
        world.answer(card, "deny")
    turn.done()
    assert world.level("moi") == "ask"


@pytest.mark.parametrize("more", [
    {"thinking": "rat-cao"}, {"tint": "khong-co"}, {"schedule": ""}, {"model": "khong-co"},
    {"role": " "}, {"persona": "---"}, {"skills": ["khong-co"]}, {"memory": {}}])
def test_no_other_field_hides_a_free_new_bot(world: World, more: dict) -> None:
    turn = world.start("thyca", [new_bot(bash="allow", tools=["bash"], **more)])
    until(lambda: turn.cards() or not turn.running())
    for card in turn.cards():
        world.answer(card, "deny")
    turn.done()
    assert not world.app._bots.exists("moi")


def new_bot(**more) -> tuple[str, dict]:
    return "bot_create", {"bot_id": "moi", "role": "Mới", "description": "bot mới", **more}


def test_a_new_bot_that_may_run_freely_needs_a_yes(world: World) -> None:
    turn = world.start("thyca", [new_bot(bash="allow", tools=["bash"])])
    card = turn.card()
    assert (card["kind"], card["tool"], card["target_bot_id"], card["from_level"],
            card["to_level"]) == ("command_level", "bot_create", "moi", "deny", "allow")
    assert not world.app._bots.exists("moi")
    world.answer(card, "deny")
    turn.done()
    assert not world.app._bots.exists("moi")
    again = world.start("thyca", [new_bot(bash="allow", tools=["bash"])])
    world.answer(again.card(), "once")
    again.done()
    assert world.level("moi") == "allow"


@pytest.mark.parametrize("more", [{}, {"tools": ["bash"]}, {"bash": "deny"}, {"bash": "allow"}])
def test_any_other_new_bot_is_made_at_once(world: World, more: dict) -> None:
    assert world.start("thyca", [new_bot(**more)]).done().cards() == []
    assert world.app._bots.exists("moi")


def test_nobody_can_raise_a_level_in_a_scheduled_turn(world: World) -> None:
    world.set_card("thyca", bash="allow")
    world.plan("thyca", [edit("coder", bash="allow")], [new_bot(bash="allow", tools=["bash"])])
    world.app.scheduled_turn("thyca", "đến giờ")
    assert world.level("coder") == "ask" and not world.app._bots.exists("moi")
    assert world.results("thyca") == [NOBODY_CHANGE, NOBODY_CHANGE]


def test_a_denied_change_is_not_asked_twice_in_one_turn(world: World) -> None:
    turn = world.start("thyca", [edit("coder", bash="allow")], [edit("coder", bash="allow")])
    world.answer(turn.card(), "deny")
    turn.done()
    assert len(turn.cards()) == 1 and world.results("thyca") == [DENIED_CHANGE] * 2

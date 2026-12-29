"""A bot that asks first waits for the user before it runs a command.

Rules C1, C2, C4 to C7 and C9 of ``.agents/decisions/2026-12-29-command-approval.md``, checked
from the turn stream, over HTTP, and by what a command leaves on the disk.
"""
from __future__ import annotations

import os
import threading
import time

import pytest
from approval_world import (
    DENIED,
    EXPIRED,
    NOBODY,
    World,
    bash,
    mark,
    marks,
    send,
    still_nothing,
    until,
    world,
)
from filelock import FileLock

from thyca.app.chat_app import TurnCancelled

__all__ = ["world"]


@pytest.mark.parametrize("bot", ["thyca", "coder"])
def test_nothing_runs_until_the_user_says_yes(world: World, bot: str) -> None:
    turn = world.start(bot, [bash(mark(world))])
    card = turn.card()
    assert card == {
        "type": "approval.requested", "request_id": card["request_id"], "bot_id": bot,
        "kind": "command", "command": mark(world), "cwd": os.getcwd(),
        "choices": ["once", "always", "deny"]}
    still_nothing(world)
    status, body = world.answer(card, "once")
    assert (status, body) == (200, {"ok": True, "request_id": card["request_id"],
                                    "outcome": "once"})
    turn.done()
    assert marks(world) == ["x"]
    assert [event["outcome"] for event in turn.closed()] == ["once"]
    assert world.rules(bot) == []


def test_once_is_for_this_time_only(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))], [bash(mark(world))])
    world.answer(turn.card(0), "once")
    second = turn.card(1)
    time.sleep(0.2)
    assert marks(world) == ["x"]
    world.answer(second, "once")
    turn.done()
    assert marks(world) == ["x", "x"]


@pytest.mark.parametrize("bot", ["thyca", "coder"])
def test_no_means_that_nothing_runs_and_the_turn_goes_on(world: World, bot: str) -> None:
    turn = world.start(bot, [bash(mark(world))])
    assert world.answer(turn.card(), "deny")[1]["outcome"] == "denied"
    assert turn.done().detail["reply"] == f"{bot} xong"
    assert marks(world) == [] and world.results(bot) == [DENIED]
    assert [event["outcome"] for event in turn.closed()] == ["denied"]
    finished = [event for event in turn.events if event["type"] == "tool.finished"]
    assert [event["ok"] for event in finished] == [False]


@pytest.mark.parametrize(("level", "ran"), [("allow", ["x"]), ("deny", [])])
def test_the_other_two_levels_never_ask(world: World, level: str, ran: list[str]) -> None:
    world.set_card("coder", bash=level)
    turn = world.start("coder", [bash(mark(world))]).done()
    assert turn.cards() == [] and marks(world) == ran


@pytest.mark.parametrize("args", [{}, {"command": 5}, {"command": "ls", "khong_co": 1}])
def test_a_call_with_wrong_arguments_does_not_bother_the_user(world: World, args: dict) -> None:
    turn = world.start("coder", [("bash", args)]).done()
    assert turn.cards() == [] and len(world.results("coder")) == 1


def test_a_background_command_asks_too(world: World) -> None:
    turn = world.start("coder", [bash(mark(world), background=True)])
    card = turn.card()
    still_nothing(world)
    world.answer(card, "once")
    turn.done()
    until(lambda: marks(world) == ["x"])


def test_several_commands_are_answered_in_any_order(world: World) -> None:
    turn = world.start("coder", [bash(mark(world, "a")), bash(mark(world, "b")),
                                 bash(mark(world, "c"))])
    turn.card(2)
    cards = {card["command"]: card for card in turn.cards()}
    assert len({card["request_id"] for card in turn.cards()}) == 3
    world.answer(cards[mark(world, "c")], "once")
    until(lambda: marks(world) == ["c"])
    world.answer(cards[mark(world, "a")], "deny")
    world.answer(cards[mark(world, "b")], "once")
    turn.done()
    assert marks(world) == ["c", "b"]
    assert world.results("coder").count(DENIED) == 1


def test_the_wait_is_not_counted_as_running_time(world: World) -> None:
    turn = world.start("coder", [bash("echo da-chay")])
    card = turn.card()
    time.sleep(1.5)
    world.answer(card, "once")
    turn.done()
    assert "da-chay" in world.results("coder")[0]
    assert "still running" not in world.results("coder")[0]


def test_an_open_card_does_not_hold_up_another_bot(world: World) -> None:
    world.set_card("helper", bash="allow")
    waiting = world.start("coder", [bash(mark(world, "cho"))])
    card = waiting.card()
    world.start("helper", [bash(mark(world, "nhanh"))]).done(5)
    assert marks(world) == ["nhanh"]
    world.answer(card, "deny")
    waiting.done()


def test_a_scheduled_turn_refuses_at_once(world: World) -> None:
    world.plan("coder", [bash(mark(world))])
    begun = time.monotonic()
    world.app.scheduled_turn("coder", "đến giờ")
    assert time.monotonic() - begun < 5
    assert marks(world) == [] and world.results("coder") == [NOBODY]


def test_a_scheduled_turn_runs_what_is_always_allowed(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))])
    world.answer(turn.card(), "always")
    turn.done()
    world.plan("coder", [bash(mark(world))])
    world.app.scheduled_turn("coder", "đến giờ")
    assert marks(world) == ["x", "x"]


def test_a_bot_asked_by_another_bot_shows_its_card_where_the_user_is(world: World) -> None:
    world.plan("helper", [bash(mark(world))])
    turn = world.start("coder", [send("helper")])
    card = turn.card()
    assert card["bot_id"] == "helper"
    still_nothing(world)
    assert world.answer(card, "once", bot="coder")[0] == 404
    assert world.answer(card, "once")[0] == 200
    turn.done()
    assert marks(world) == ["x"]


def test_a_member_of_the_group_shows_its_card_in_the_group(world: World) -> None:
    room = world.group("coder", "helper")
    world.plan("helper", [bash(mark(world))])
    turn = world.start("coder", [send("helper")], room=room, text="@coder làm đi")
    assert turn.card()["bot_id"] == "helper"
    world.answer(turn.card(), "once")
    turn.done()
    assert marks(world) == ["x"]


def test_a_private_exchange_from_a_group_refuses(world: World) -> None:
    room = world.group("coder")
    world.plan("helper", [bash(mark(world))])
    turn = world.start("coder", [send("helper")], room=room, text="@coder làm đi").done()
    assert turn.cards() == [] and marks(world) == []
    assert world.results("helper") == [NOBODY]


def test_a_bot_further_down_a_private_exchange_refuses_too(world: World) -> None:
    room = world.group("coder", "third")
    world.plan("helper", [send("third")])
    world.plan("third", [bash(mark(world))])
    turn = world.start("coder", [send("helper")], room=room, text="@coder làm đi").done()
    assert turn.cards() == [] and marks(world) == []
    assert world.results("third") in ([], [NOBODY])


def test_a_private_exchange_runs_what_is_always_allowed(world: World) -> None:
    turn = world.start("helper", [bash(mark(world))])
    world.answer(turn.card(), "always")
    turn.done()
    world.plan("helper", [bash(mark(world))])
    world.start("coder", [send("helper")], room=world.group("coder"), text="@coder").done()
    assert marks(world) == ["x", "x"]


def test_a_bot_asked_by_a_scheduled_bot_refuses(world: World) -> None:
    world.plan("coder", [send("helper")])
    world.plan("helper", [bash(mark(world))])
    world.app.scheduled_turn("coder", "đến giờ")
    assert marks(world) == [] and world.results("helper") == [NOBODY]


def test_no_answer_is_a_no(world: World, monkeypatch) -> None:
    monkeypatch.setattr("thyca.bots.command_approval.APPROVAL_TIMEOUT_S", 0.4)
    turn = world.start("coder", [bash(mark(world))])
    card = turn.card()
    turn.done()
    assert marks(world) == [] and world.results("coder") == [EXPIRED]
    assert [event["outcome"] for event in turn.closed()] == ["expired"]
    assert world.answer(card, "once")[0] == 404
    still_nothing(world)


def test_the_limit_is_ten_minutes() -> None:
    from thyca.bots import command_approval  # noqa: PLC0415 -- reason: the module under test is read here only

    assert command_approval.APPROVAL_TIMEOUT_S == 600


def test_after_no_answer_the_bot_may_ask_again(world: World, monkeypatch) -> None:
    monkeypatch.setattr("thyca.bots.command_approval.APPROVAL_TIMEOUT_S", 0.4)
    turn = world.start("coder", [bash(mark(world))], [bash(mark(world))]).done()
    assert len(turn.cards()) == 2


def test_a_stop_voids_the_card(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))])
    card = turn.card()
    world.app.cancel(world.dm("coder"))
    assert isinstance(turn.ended(), TurnCancelled)
    assert [event["outcome"] for event in turn.closed()] == ["cancelled"]
    assert world.answer(card, "always")[0] == 404
    still_nothing(world)
    assert world.rules("coder") == []


def test_a_stop_reaches_the_card_of_a_bot_that_was_asked(world: World) -> None:
    world.plan("helper", [bash(mark(world))])
    turn = world.start("coder", [send("helper")])
    card = turn.card()
    world.app.cancel(world.dm("coder"))
    turn.ended()
    assert world.answer(card, "once")[0] == 404
    still_nothing(world)


@pytest.mark.parametrize("end", ["stop", "shutdown"])
def test_an_end_while_always_is_being_saved_voids_the_card(world: World, end: str) -> None:
    turn = world.start("coder", [bash(mark(world))])
    card, answers = turn.card(), []
    lock = FileLock(str(world.rules_file("coder")) + ".lock")
    with lock:
        press = threading.Thread(target=lambda: answers.append(world.answer(card, "always")[0]))
        press.start()
        time.sleep(0.3)
        if end == "stop":
            world.app.cancel(world.dm("coder"))
        else:
            world.app.shutdown()
        until(lambda: turn.closed())
    press.join()
    turn.ended()
    assert answers == [404]
    assert [event["outcome"] for event in turn.closed()] == ["cancelled"]
    assert marks(world) == [] and world.rules("coder") == []


def test_a_command_that_cannot_be_shown_does_not_leave_the_bot_waiting(world: World) -> None:
    turn = world.start("coder", [bash(mark(world) + " # \ud800")])
    turn.ended(5)
    assert turn.cards() == [] and marks(world) == []


def test_shutting_down_runs_nothing(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))])
    turn.card()
    world.restart()
    still_nothing(world)


def test_a_denied_command_is_not_asked_twice_in_one_turn(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))], [bash(mark(world))],
                       [bash(mark(world, "khac"))])
    world.answer(turn.card(0), "deny")
    other = turn.card(1)
    assert other["command"] == mark(world, "khac")
    world.answer(other, "once")
    turn.done()
    assert world.results("coder")[:2] == [DENIED, DENIED] and marks(world) == ["khac"]
    again = world.start("coder", [bash(mark(world))])
    world.answer(again.card(), "deny")
    again.done()


def test_a_no_to_one_bot_is_not_a_no_to_another(world: World) -> None:
    world.plan("helper", [bash(mark(world))])
    turn = world.start("coder", [bash(mark(world))], [send("helper")])
    world.answer(turn.card(0), "deny")
    assert turn.card(1)["bot_id"] == "helper"
    world.answer(turn.card(1), "once")
    turn.done()
    assert marks(world) == ["x"]


def described(world: World, bot: str) -> str:
    world.start(bot).done()
    return next((tool["function"]["description"] for tool in world.model.offers[bot]
                 if tool["function"]["name"] == "bash"), "")


@pytest.mark.parametrize("bot", ["thyca", "coder"])
def test_only_a_bot_that_must_ask_reads_so(world: World, bot: str) -> None:
    note = "Commands need the user's approval before they run, unless already allowed."
    asking = described(world, bot)
    assert asking.count(note) == 1 and "In scheduled runs" in asking
    world.set_card(bot, bash="allow")
    assert note not in described(world, bot) and described(world, bot)
    assert described(world, "helper").count(note) == 1


def test_the_bot_is_waiting_only_while_a_card_is_open(world: World) -> None:
    def state() -> str:
        return world.app._agent_status.snapshot("coder")["state"]

    turn = world.start("coder", [bash("echo mot"), bash("sleep 0.8")])
    turn.card(1)
    first, second = sorted(turn.cards(), key=lambda card: card["command"])
    until(lambda: state() == "waiting")
    world.answer(first, "once")
    time.sleep(0.2)
    assert state() == "waiting"
    world.answer(second, "once")
    until(lambda: state() in ("running", "thinking"))
    turn.done()
    assert state() == "done"

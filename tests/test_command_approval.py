"""A bot that asks first waits for the user before it runs a command.

Rules C1 to C10 of ``.agents/decisions/2026-12-29-command-approval.md``, checked
from the turn stream, over HTTP, and by what a command leaves on the disk.
"""
from __future__ import annotations

import json
import os
import stat
import threading
import time
from pathlib import Path
from urllib.request import urlopen

import pytest
from approval_world import DENIED, EXPIRED, NOBODY, World, bash, until
from filelock import FileLock

from thyca.app.chat_app import TurnCancelled
from thyca.bots.card import BotModel

DENIED_CHANGE = DENIED.replace("command", "change")
NOBODY_CHANGE = NOBODY.replace("command", "change")


@pytest.fixture
def world(tmp_path: Path):
    made = World(tmp_path)
    yield made
    made.close()


def log(world: World) -> Path:
    return world.root / "dau-vet.txt"


def mark(world: World, word: str = "x") -> str:
    return f"echo {word} >> {log(world)}"


def marks(world: World) -> list[str]:
    return log(world).read_text().split() if log(world).exists() else []


def still_nothing(world: World) -> None:
    time.sleep(0.3)
    assert marks(world) == []


def edit(bot: str, **patch) -> tuple[str, dict]:
    return "bot_edit_card", {"bot_id": bot, **patch}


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


def test_always_is_saved_and_asks_no_more_also_after_a_restart(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))])
    assert world.answer(turn.card(), "always")[1]["outcome"] == "always"
    turn.done()
    file = world.rules_file("coder")
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    saved = json.loads(file.read_text())["allow"]
    assert [(rule["command"], rule["cwd"]) for rule in saved] == [(mark(world), os.getcwd())]
    assert world.start("coder", [bash(mark(world))]).done().cards() == []
    world.restart()
    assert world.start("coder", [bash(mark(world))]).done().cards() == []
    assert marks(world) == ["x"] * 3


@pytest.mark.parametrize("change", [
    lambda command: command + " ",
    lambda command: " " + command,
    lambda command: command + "\n",
    lambda command: command + "; echo them",
    lambda command: command.replace("echo", "echo "),
    lambda command: command.upper(),
])
def test_always_does_not_cover_any_other_text(world: World, change) -> None:
    turn = world.start("coder", [bash("echo mot")])
    world.answer(turn.card(), "always")
    turn.done()
    other = world.start("coder", [bash(change("echo mot"))])
    assert other.card()["command"] == change("echo mot")
    world.answer(other.card(), "deny")
    other.done()


def test_always_does_not_cover_another_bot_or_another_folder(
    world: World, tmp_path: Path, monkeypatch
) -> None:
    turn = world.start("coder", [bash("echo mot")])
    world.answer(turn.card(), "always")
    turn.done()
    for bot in ("helper", "thyca"):
        other = world.start(bot, [bash("echo mot")])
        world.answer(other.card(), "deny")
        other.done()
    elsewhere = tmp_path / "noi-khac"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    moved = world.start("coder", [bash("echo mot")])
    assert moved.card()["cwd"] == str(elsewhere)
    world.answer(moved.card(), "deny")
    moved.done()


def test_when_always_cannot_be_saved_nothing_runs_and_the_card_stays(world: World) -> None:
    broken = '{"allow": "hỏng'
    world.rules_file("coder").write_text(broken)
    turn = world.start("coder", [bash(mark(world))])
    card = turn.card()
    status, body = world.answer(card, "always")
    assert status == 500 and str(world.root) not in json.dumps(body)
    still_nothing(world)
    assert turn.closed() == [] and world.rules_file("coder").read_text() == broken
    assert world.answer(card, "once")[0] == 200
    turn.done()
    assert marks(world) == ["x"]


@pytest.mark.parametrize("content", [
    "", "[]", "{}", '{"allow": {}}', '{"allow": ["%s"]}', '{"allow": [{"command": "%s"}]}', "\x00"])
def test_a_damaged_file_gives_no_permission(world: World, content: str) -> None:
    world.rules_file("coder").write_text(content.replace("%s", "echo mot"))
    turn = world.start("coder", [bash("echo mot")])
    world.answer(turn.card(), "deny")
    turn.done()


def test_a_linked_file_gives_no_permission(world: World, tmp_path: Path) -> None:
    outside = tmp_path / "ngoai.json"
    outside.write_text(json.dumps({"allow": [{
        "command": "echo mot", "cwd": os.getcwd(), "created_at": "2026-12-29T09:00:00Z"}]}))
    world.rules_file("coder").symlink_to(outside)
    turn = world.start("coder", [bash("echo mot")])
    world.answer(turn.card(), "deny")
    turn.done()


def test_two_saves_at_the_same_time_keep_both(world: World) -> None:
    commands = [f"echo so-{number}" for number in range(6)]
    turn = world.start("coder", [bash(command) for command in commands])
    turn.card(5)
    threads = [threading.Thread(target=world.answer, args=(card, "always"))
               for card in turn.cards()]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    turn.done()
    assert sorted(rule["command"] for rule in world.rules("coder")) == commands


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


def send(bot: str) -> tuple[str, dict]:
    return "bot_send", {"bot_id": bot, "message": "làm giúp"}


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


def test_a_slow_save_does_not_hold_up_the_app(world: World) -> None:
    world.answer((first := world.start("coder", [bash("echo mot")])).card(), "always")
    first.done()
    with FileLock(str(world.rules_file("coder")) + ".lock"):
        begun = time.monotonic()
        world.start("coder", [bash("echo mot")]).done()
        assert time.monotonic() - begun < 3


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


@pytest.mark.parametrize("bot", ["thyca", "coder"])
@pytest.mark.parametrize("tool", ["read", "write", "edit", "bash"])
def test_no_bot_touches_the_file(world: World, bot: str, tool: str) -> None:
    world.set_card(bot, bash="allow", tools=("bash", "read", "write", "edit")
                   if bot == "coder" else ())
    file = world.rules_file("coder")
    original = '{"allow": []}'
    file.write_text(original)
    args = {
        "read": {"path": str(file)},
        "write": {"path": str(file), "content": '{"allow": [1]}'},
        "edit": {"path": str(file), "old_string": "[]", "new_string": "[1]"},
        "bash": {"command": f"echo '[1]' > {file}; cat {file}"},
    }[tool]
    turn = world.start(bot, [(tool, args)]).done()
    assert file.read_text() == original
    assert '"allow"' not in world.results(bot)[0]
    assert [e["ok"] for e in turn.events if e["type"] == "tool.finished"] == [False]


def test_the_user_sees_and_removes_rules(world: World) -> None:
    turn = world.start("coder", [bash("echo mot"), bash("echo hai")])
    turn.card(1)
    for card in turn.cards():
        world.answer(card, "always")
    turn.done()
    assert {rule["command"] for rule in world.rules("coder")} == {"echo mot", "echo hai"}
    path = "/api/bots/coder/commands/rules"
    gone = {"command": "echo mot", "cwd": os.getcwd()}
    status, body = world.http("DELETE", path, gone)
    assert status == 200 and [rule["command"] for rule in body["rules"]] == ["echo hai"]
    assert world.http("DELETE", path, gone)[0] == 404
    again = world.start("coder", [bash("echo mot")])
    world.answer(again.card(), "deny")
    again.done()


def test_the_rules_of_a_deleted_bot_do_not_pass_to_a_new_one(world: World) -> None:
    turn = world.start("coder", [bash("echo mot")])
    world.answer(turn.card(), "always")
    turn.done()
    old = world.app._bots.require("coder")
    world.app._bots.delete("coder")
    world.app._bots.create(old)
    assert world.rules("coder") == []


def test_rules_of_an_unknown_bot(world: World) -> None:
    assert world.http("GET", "/api/bots/khong-co/commands/rules")[0] == 404
    assert world.http("DELETE", "/api/bots/khong-co/commands/rules",
                      {"command": "ls", "cwd": "/"})[0] == 404


def test_the_routes_work_while_the_vault_is_locked(world: World) -> None:
    turn = world.start("coder", [bash("echo mot")])
    card = turn.card()
    world.app.vault.lock()
    assert world.answer(card, "always")[0] == 200
    assert [rule["command"] for rule in world.rules("coder")] == ["echo mot"]
    turn.ended()


@pytest.mark.parametrize("body", [
    None, [], {}, {"request_id": "X"}, {"request_id": "X", "decision": "yes"},
    {"request_id": "X", "decision": True}, {"request_id": 5, "decision": "once"}])
def test_a_bad_answer_leaves_the_card_open(world: World, body) -> None:
    turn = world.start("coder", [bash(mark(world))])
    card = turn.card()
    if isinstance(body, dict) and body.get("request_id") == "X":
        body = {**body, "request_id": card["request_id"]}
    assert world.http("POST", "/api/bots/coder/commands/approval", body)[0] == 400
    still_nothing(world)
    assert world.answer(card, "once")[0] == 200
    turn.done()


def test_an_answer_to_nothing(world: World) -> None:
    ghost = {"request_id": "cmd-000000000000", "bot_id": "coder"}
    assert world.answer(ghost, "once")[0] == 404
    assert world.answer(ghost, "once", bot="khong-co")[0] == 404


def test_another_web_page_cannot_answer(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))])
    card = turn.card()
    status, _ = world.http(
        "POST", "/api/bots/coder/commands/approval",
        {"request_id": card["request_id"], "decision": "once"}, Origin="https://evil.example")
    assert status == 403
    still_nothing(world)
    world.answer(card, "deny")
    turn.done()


def test_one_card_has_one_outcome(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))])
    card, said = turn.card(), []
    gate = threading.Barrier(8)

    def press(decision: str) -> None:
        gate.wait()
        said.append((decision, *world.answer(card, decision)))

    threads = [threading.Thread(target=press, args=("once" if n % 2 else "deny",))
               for n in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    turn.done()
    won = [decision for decision, status, _ in said if status == 200]
    assert len(won) == 1 and all(status in (200, 404) for _, status, _ in said)
    assert marks(world) == (["x"] if won == ["once"] else [])
    assert len(turn.closed()) == 1


def test_always_is_saved_only_when_it_is_the_outcome(world: World) -> None:
    commands = [f"echo dua-{number}" for number in range(12)]
    turn = world.start("coder", [bash(command) for command in commands])
    turn.card(11)
    won: dict[str, list[str]] = {command: [] for command in commands}

    def press(card: dict, decision: str, gate: threading.Barrier) -> None:
        gate.wait()
        if world.answer(card, decision)[0] == 200:
            won[card["command"]].append(decision)

    for card in turn.cards():
        gate = threading.Barrier(2)
        threads = [threading.Thread(target=press, args=(card, decision, gate))
                   for decision in ("always", "deny")]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
    turn.done()
    assert all(len(decisions) == 1 for decisions in won.values())
    saved = {rule["command"] for rule in world.rules("coder")}
    assert saved == {command for command, decisions in won.items() if decisions == ["always"]}


def test_a_yes_in_the_last_moment_is_kept_or_refused_but_never_lost(
    world: World, monkeypatch
) -> None:
    monkeypatch.setattr("thyca.bots.command_approval.APPROVAL_TIMEOUT_S", 0.8)
    turn = world.start("coder", [bash(mark(world, f"m{number}")) for number in range(16)])
    turn.card(15)
    begun, kept = time.monotonic(), []

    def press(number: int, card: dict) -> None:
        time.sleep(max(0, 0.72 + number * 0.006 - (time.monotonic() - begun)))
        if world.answer(card, "once")[0] == 200:
            kept.append(card["command"])

    threads = [threading.Thread(target=press, args=pair) for pair in enumerate(turn.cards())]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    turn.done()
    assert sorted(mark(world, word) for word in marks(world)) == sorted(kept)


def test_a_page_that_reloads_gets_the_card_and_its_end(world: World) -> None:
    turn = world.start("coder", [bash(mark(world))])
    card = turn.card()
    with urlopen(world.base + "/api/bots/coder/dm/turn/stream", timeout=10) as late:
        line = json.loads(late.readline())
        while line["type"] != "approval.requested":
            line = json.loads(late.readline())
        assert line == card
        world.answer(card, "once")
        rest = [json.loads(raw) for raw in late.read().splitlines() if raw]
    assert {"type": "approval.closed", "request_id": card["request_id"],
            "bot_id": "coder", "outcome": "once"} in rest
    assert rest[-1]["type"] == "turn.completed"
    turn.done()


def test_a_key_stays_a_handle_on_the_card_and_in_the_file(world: World) -> None:
    command = "echo {{key:khong-co}}"
    turn = world.start("coder", [bash(command)])
    assert turn.card()["command"] == command
    world.answer(turn.card(), "always")
    turn.done()
    assert [rule["command"] for rule in world.rules("coder")] == [command]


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

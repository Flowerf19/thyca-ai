"""Commands that the user always allows: what they cover, and who may touch the file.

Rules C3 and C10 of ``.agents/decisions/2026-12-29-command-approval.md``.
"""
from __future__ import annotations

import json
import os
import stat
import threading
import time
from pathlib import Path

import pytest
from approval_world import World, bash, mark, marks, still_nothing, world
from filelock import FileLock

__all__ = ["world"]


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


def test_a_slow_save_does_not_hold_up_the_app(world: World) -> None:
    world.answer((first := world.start("coder", [bash("echo mot")])).card(), "always")
    first.done()
    with FileLock(str(world.rules_file("coder")) + ".lock"):
        begun = time.monotonic()
        world.start("coder", [bash("echo mot")]).done()
        assert time.monotonic() - begun < 3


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


def test_a_key_stays_a_handle_on_the_card_and_in_the_file(world: World) -> None:
    command = "echo {{key:khong-co}}"
    turn = world.start("coder", [bash(command)])
    assert turn.card()["command"] == command
    world.answer(turn.card(), "always")
    turn.done()
    assert [rule["command"] for rule in world.rules("coder")] == [command]

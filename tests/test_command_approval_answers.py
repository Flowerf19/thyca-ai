"""The answers over HTTP: bad ones, late ones, and several at the same moment.

Rules C2, C3 and C5 of ``.agents/decisions/2026-12-29-command-approval.md``.
"""
from __future__ import annotations

import json
import threading
import time
from urllib.request import urlopen

import pytest
from approval_world import World, bash, mark, marks, still_nothing, world

__all__ = ["world"]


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

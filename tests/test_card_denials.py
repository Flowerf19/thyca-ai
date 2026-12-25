"""What a card denies is refused at the tool gate, for every bot and for Thyca."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from memory_world import Model, two_bots

from thyca.bots.card import BotMemoryPolicy


def run_tool(root: Path, bot: str, tool: str, args: dict, **card) -> tuple[str, list[str]]:
    """The model calls ``tool`` although it was not offered. Returns its answer and the offer."""
    todo = [{"tool": tool, "args": args}]
    model = Model(lambda prompt: todo.pop(0) if todo else "xong")
    app = two_bots(root, model)
    try:
        old = app._bots.require(bot)
        app._bots.update_card(bot, replace(old, **card))
        app.turn(app.bot_dm(bot)["conversation_id"], "chào")
        assert len(model.prompts) == 2
        return model.prompts[1].removeprefix(model.prompts[0]), model.tools[0]
    finally:
        app.shutdown()


@pytest.mark.parametrize("bot", ["thyca", "coder"])
def test_a_denied_command_does_not_run(tmp_path: Path, bot: str) -> None:
    trace = tmp_path / "dau-vet"
    answer, offered = run_tool(
        tmp_path, bot, "bash", {"command": f"echo x > {trace}"}, bash="deny",
        tools=("bash",) if bot == "coder" else ())
    assert "bash" not in offered and "bot card" in answer
    assert not trace.exists()


@pytest.mark.parametrize("bot", ["thyca", "coder"])
@pytest.mark.parametrize("mode", ["ask", "allow"])
def test_other_command_modes_run_as_before(tmp_path: Path, bot: str, mode: str) -> None:
    trace = tmp_path / "dau-vet"
    run_tool(tmp_path, bot, "bash", {"command": f"echo x > {trace}"}, bash=mode,
             tools=("bash",) if bot == "coder" else ())
    assert trace.exists()


@pytest.mark.parametrize("card", [
    {"memory": BotMemoryPolicy(read=True, write=False)},
    {"hidden_tools": ("memory_note",)},
    {"tools": ("memory_search",)},
])
def test_every_way_to_deny_a_tool_holds_for_thyca(tmp_path: Path, card: dict) -> None:
    answer, offered = run_tool(
        tmp_path, "thyca", "memory_note", {"topic": "t", "summary": "chuyện bí mật"}, **card)
    assert "memory_note" not in offered and "bot card" in answer
    assert not any("chuyện bí mật" in path.read_text(encoding="utf-8")
                   for path in (tmp_path / "memory").glob("*.md"))

"""A real app and server, scripted bots, and a user who answers the cards over HTTP."""
from __future__ import annotations

import json
import threading
import time
from dataclasses import replace
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from seeded_config import seeded_config

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.configs import load, save
from thyca.conversations.store import AdminStore
from thyca.core.protocol import ToolCall
from thyca.llms.llm_base import ChatReply
from thyca.memories.facade import MemoryFacade
from thyca.serve import make_server

ROOT = Path(__file__).resolve().parents[1]
DENIED = ("not run: the user denied this command. Do not retry it or work around it; "
          "ask the user what they prefer.")
EXPIRED = "not run: no answer to the approval request."
NOBODY = ("not run: this command needs approval and nobody can approve it here. "
          "Report it to the user.")
DENIED_CHANGE = DENIED.replace("command", "change")
NOBODY_CHANGE = NOBODY.replace("command", "change")


def bash(command: str, **more) -> tuple[str, dict]:
    return "bash", {"command": command, **more}


def until(ready, seconds: float = 10):
    end = time.monotonic() + seconds
    while not (value := ready()):
        assert time.monotonic() < end, "waited too long"
        time.sleep(0.01)
    return value


class Script:
    """``plans[bot]`` is a list of rounds; a round is a list of tool calls."""

    def __init__(self) -> None:
        self.plans: dict[str, list[list[tuple[str, dict]]]] = {}
        self.results: dict[str, list[str]] = {}
        self.offers: dict[str, list[dict]] = {}
        self._seen: set[str] = set()
        self._count = 0

    async def chat(self, messages, tools=None) -> ChatReply:
        system = messages[0].content or ""
        who = next((name for name in ("coder", "helper", "third")
                    if f"PERSONA-{name.upper()}" in system), "thyca")
        self.offers[who] = list(tools or [])
        for message in messages:
            if message.role == "tool" and message.tool_call_id not in self._seen:
                self._seen.add(message.tool_call_id)
                self.results.setdefault(who, []).append(message.content or "")
        rounds = self.plans.get(who, [])
        if not rounds:
            return ChatReply(content=f"{who} xong", model="m")
        calls = []
        for name, args in rounds.pop(0):
            self._count += 1
            calls.append(ToolCall(id=f"call-{self._count}", name=name, arguments=args))
        return ChatReply(content=None, model="m", tool_calls=calls)


class Turn:
    """One turn in the background; what its stream says, and how it ends."""

    def __init__(self, run) -> None:
        self.events: list[dict] = []
        self.detail: dict | None = None
        self.error: BaseException | None = None

        def work() -> None:
            try:
                self.detail = run(lambda event: self.events.append(event.to_dict()))
            except BaseException as exc:
                self.error = exc

        self._thread = threading.Thread(target=work, daemon=True)
        self._thread.start()

    def _of(self, kind: str) -> list[dict]:
        return [event for event in list(self.events) if event["type"] == kind]

    def cards(self) -> list[dict]:
        return self._of("approval.requested")

    def closed(self) -> list[dict]:
        return self._of("approval.closed")

    def card(self, number: int = 0) -> dict:
        until(lambda: len(self.cards()) > number or not self._thread.is_alive())
        assert len(self.cards()) > number, f"no card came: {self.events} {self.error!r}"
        return self.cards()[number]

    def running(self) -> bool:
        return self._thread.is_alive()

    def done(self, seconds: float = 15) -> Turn:
        self._thread.join(seconds)
        assert not self._thread.is_alive(), "the turn did not end"
        if self.error is not None:
            raise self.error
        return self

    def ended(self, seconds: float = 15) -> BaseException | None:
        self._thread.join(seconds)
        assert not self._thread.is_alive(), "the turn did not end"
        return self.error


class World:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.model = Script()
        config = seeded_config()
        save(replace(config, limits=replace(config.limits, softTimeoutS=1)), root / "config.json")
        self.app = self._app()
        for name in ("coder", "helper", "third"):
            self.app._bots.create(BotCard(
                bot_id=name, name=name, role=name, description=name, tools=("bash",),
                persona=f"PERSONA-{name.upper()}"))
        self._serve()

    def _app(self) -> ChatApp:
        return ChatApp(self.root, load(self.root / "config.json"), connect=self.model)

    def _serve(self) -> None:
        self._httpd = make_server(
            host="127.0.0.1", port=0, webui=ROOT / "thyca" / "webui",
            facade=MemoryFacade(self.root, timezone_name="Asia/Ho_Chi_Minh"), chat=self.app,
            config_file=self.root / "config.json")
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        self.base = f"http://127.0.0.1:{self._httpd.server_address[1]}"

    def close(self) -> None:
        self._httpd.shutdown()
        self._thread.join(timeout=2)
        self._httpd.server_close()
        self.app.shutdown()

    def restart(self) -> None:
        self.close()
        self.app = self._app()
        self._serve()

    def set_card(self, bot: str, **fields) -> None:
        self.app._bots.update_card(bot, replace(self.app._bots.require(bot), **fields))

    def level(self, bot: str) -> str:
        return self.app._bots.require(bot).bash

    def dm(self, bot: str) -> str:
        return self.app.bot_dm(bot)["conversation_id"]

    def group(self, *bots: str) -> str:
        return AdminStore(self.root).create_group(list(bots), title="Đội").ref.id

    def plan(self, bot: str, *rounds: list[tuple[str, dict]]) -> None:
        self.model.plans[bot] = [list(round_) for round_ in rounds]

    def start(self, bot: str, *rounds: list[tuple[str, dict]], room: str | None = None,
              text: str = "làm đi") -> Turn:
        if rounds:
            self.plan(bot, *rounds)
        where = room or self.dm(bot)
        return Turn(lambda sink: self.app.turn(where, text, event_sink=sink))

    def results(self, bot: str) -> list[str]:
        return self.model.results.get(bot, [])

    def http(self, method: str, path: str, body: object = None, **headers) -> tuple[int, dict]:
        data = None if body is None else json.dumps(body).encode()
        request = Request(self.base + path, data=data, method=method,
                          headers={"Content-Type": "application/json", **headers})
        try:
            with urlopen(request, timeout=10) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            return error.code, json.loads(error.read() or b"{}")

    def answer(self, card: dict, decision: str, bot: str | None = None) -> tuple[int, dict]:
        return self.http("POST", f"/api/bots/{bot or card['bot_id']}/commands/approval",
                         {"request_id": card["request_id"], "decision": decision})

    def rules(self, bot: str) -> list[dict]:
        status, body = self.http("GET", f"/api/bots/{bot}/commands/rules")
        assert status == 200, body
        return body["rules"]

    def rules_file(self, bot: str) -> Path:
        return self.root / "bots" / bot / "command_rules.json"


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


def send(bot: str) -> tuple[str, dict]:
    return "bot_send", {"bot_id": bot, "message": "làm giúp"}

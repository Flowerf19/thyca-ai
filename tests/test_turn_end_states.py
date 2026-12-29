"""How a turn ends when something around the model call fails."""
from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import httpx
import pytest
from approval_world import World, world
from seeded_config import seeded_config

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotModel
from thyca.configs import ModelCfg, load, save
from thyca.llms.llm_base import LLMError

__all__ = ["world"]


def _model_allows_only(world: World, effort: str) -> None:
    path = world.root / "config.json"
    cfg = load(path)
    only = ModelCfg(provider=cfg.defaultProvider, reasoningEfforts=(effort,))
    save(replace(cfg, models={**cfg.models, cfg.defaultModel: only}), path)
    world.restart()


def test_a_bot_whose_saved_thinking_is_no_longer_allowed_does_not_stay_running(world: World) -> None:
    model = load(world.root / "config.json").defaultModel
    world.set_card("helper", model=BotModel(id=model, thinking="high"))
    _model_allows_only(world, "low")

    world.start("thyca", [("bot_send", {"bot_id": "helper", "message": "chào"})]).done()

    assert "invalid effort 'high'" in world.results("thyca")[-1]
    status = world.app._agent_status.snapshot("helper")
    assert status["state"] == "error"
    assert status["last_result"]["code"] == "InvalidTurnOption"


class _Model(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        body = json.dumps({"model": "m", "choices": [{"index": 0, "finish_reason": "stop", "message": {
            "role": "assistant", "content": "xong rồi"}}]}).encode()
        self.send_response(self.server.answer_status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args: object) -> None:
        return


@pytest.fixture
def model_server() -> Iterator[HTTPServer]:
    server = HTTPServer(("127.0.0.1", 0), _Model)
    server.answer_status = 200
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    thread.join(timeout=5)
    server.server_close()


@pytest.fixture
def app(tmp_path: Path, model_server: HTTPServer, monkeypatch: pytest.MonkeyPatch) -> Iterator[ChatApp]:
    """An app with a real connection to a local model; closing that connection fails."""
    really_close = httpx.AsyncClient.aclose

    async def close_and_fail(client: httpx.AsyncClient) -> None:
        await really_close(client)
        raise httpx.CloseError("the line broke")

    monkeypatch.setattr(httpx.AsyncClient, "aclose", close_and_fail)
    monkeypatch.setenv("THYCA_TOKEN", "test-key")
    save(seeded_config(base_url=f"http://127.0.0.1:{model_server.server_port}/v1"), tmp_path / "config.json")
    chat = ChatApp(tmp_path, load(tmp_path / "config.json"))
    yield chat
    chat.shutdown()


def test_an_answered_turn_stays_answered_when_the_connection_does_not_close(
    app: ChatApp, capsys: pytest.CaptureFixture[str]
) -> None:
    room = app.bot_dm("thyca")["conversation_id"]

    assert app.turn(room, "chào")["reply"] == "xong rồi"

    assert app._agent_status.snapshot("thyca")["state"] == "done"
    assert "model connection did not close: CloseError" in capsys.readouterr().err


def test_the_first_error_is_reported_when_the_connection_does_not_close_either(
    app: ChatApp, model_server: HTTPServer
) -> None:
    model_server.answer_status = 401
    room = app.bot_dm("thyca")["conversation_id"]

    with pytest.raises(LLMError, match="401"):
        app.turn(room, "chào")

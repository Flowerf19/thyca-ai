"""What a failed turn tells the user and the server log.

A locked vault is named as the cause, and the log names the model and provider
the bot called. Every turn goes over real sockets.
"""
from __future__ import annotations

import json
import threading
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

import pytest
from test_key_address import Provider
from test_serve_config import _call, _stop
from test_serve_errors import _start

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard, BotModel
from thyca.configs import Config, ModelCfg, ProviderEntry, default_config, load, save
from thyca.vault import VaultService

NO_KEY = "THYCA_NO_SUCH_KEY"
PASSWORD = "mat-khau-rieng"
LOCKED = (
    "Két bảo mật đang khóa nên chưa dùng được API key. Tải lại trang, "
    "nhập mật khẩu két để mở khóa rồi gửi lại"
)
KDF = {"n": 1024, "r": 8, "p": 1, "dklen": 32}


class Down:
    """A provider that answers every call with HTTP 400."""

    def __init__(self) -> None:
        self.models: list[str] = []
        models = self.models

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                models.append(json.loads(body)["model"])
                self.send_response(400)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_args) -> None:
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def config(url: str, key: str | None = "sk-stored") -> Config:
    price = {"input": 0, "cache": 0, "output": 0}
    entry = ProviderEntry(baseUrl=url, apiKeyEnv=NO_KEY, apiKey=key)
    return replace(
        default_config(),
        providers={"main": entry, "other": replace(entry)},
        defaultProvider="main",
        defaultModel="m-default",
        models={
            "m-default": ModelCfg(provider="main", **price),
            "m-own": ModelCfg(provider="other", **price),
            "m-asked": ModelCfg(provider="main", **price),
        },
    )


def restarted(root: Path, cfg: Config) -> tuple[ChatApp, VaultService]:
    """The app after a restart: the vault has its own password and is locked."""
    before = VaultService(root, kdf_params=KDF)
    before.unlock("thyca")
    save(cfg, root / "config.json", vault=before)
    before.change_passphrase("thyca", PASSWORD)
    vault = VaultService(root, kdf_params=KDF)
    assert vault.is_locked()
    return ChatApp(root, load(root / "config.json", vault=vault), vault=vault), vault


def stream(httpd, path: str, body: dict) -> list[dict]:
    request = Request(
        f"http://127.0.0.1:{httpd.server_address[1]}{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=10) as answer:
        return [json.loads(line) for line in answer]


@pytest.fixture
def provider():
    server = Provider()
    yield server
    server.close()


@pytest.fixture
def down():
    server = Down()
    yield server
    server.close()


def test_a_locked_vault_is_named_and_the_same_question_works_after_unlocking(
    tmp_path: Path, provider: Provider, capsys, monkeypatch
) -> None:
    monkeypatch.delenv(NO_KEY, raising=False)
    app, vault = restarted(tmp_path, config(provider.url))
    httpd, thread = _start(tmp_path, app)
    try:
        last = stream(httpd, "/api/bots/thyca/dm/turn/stream", {"text": "chào"})[-1]
        assert last == {"type": "turn.failed", "code": "vault_locked", "message": LOCKED}
        status, body = _call(httpd, "/api/bots/thyca/dm/turn", method="POST", data={"text": "chào"})
        assert (status, body) == (503, {"error": LOCKED})
        assert provider.keys == []
        room = app.bot_dm("thyca")["conversation_id"]
        errors = [
            row.meta["error"] for row in app._conversations.store.load(room).messages
            if (row.meta or {}).get("error")
        ]
        assert errors and errors[-1] == {"code": "vault_locked", "message": LOCKED}

        vault.unlock(PASSWORD)
        assert stream(
            httpd, "/api/bots/thyca/dm/turn/stream", {"text": "", "retry": True}
        )[-1]["type"] == "turn.completed"
        assert provider.keys and set(provider.keys) == {"Bearer sk-stored"}
    finally:
        _stop(httpd, thread)
        app.shutdown()
    log = capsys.readouterr().err
    assert "code=vault_locked" in log
    assert "sk-stored" not in log and PASSWORD not in log


def test_a_missing_key_is_not_called_a_locked_vault(
    tmp_path: Path, provider: Provider, monkeypatch
) -> None:
    monkeypatch.delenv(NO_KEY, raising=False)
    app, _vault = restarted(tmp_path, config(provider.url, key=None))
    httpd, thread = _start(tmp_path, app)
    try:
        last = stream(httpd, "/api/bots/thyca/dm/turn/stream", {"text": "chào"})[-1]
        assert last == {
            "type": "turn.failed", "code": "chat_unavailable", "message": "chat unavailable"}
    finally:
        _stop(httpd, thread)
        app.shutdown()


def test_an_environment_key_still_works_while_the_vault_is_locked(
    tmp_path: Path, provider: Provider, monkeypatch
) -> None:
    monkeypatch.setenv(NO_KEY, "sk-env")
    app, _vault = restarted(tmp_path, config(provider.url))
    try:
        app.turn(app.bot_dm("thyca")["conversation_id"], "chào")
        assert provider.keys and set(provider.keys) == {"Bearer sk-env"}
    finally:
        app.shutdown()


def test_the_lock_mark_is_never_written_to_the_config_file(tmp_path: Path, provider: Provider) -> None:
    app, vault = restarted(tmp_path, config(provider.url))
    app.shutdown()
    marked = load(tmp_path / "config.json", vault=vault)
    assert marked.providers["main"].keyLocked is True
    assert "keyLocked" not in json.dumps(marked.to_dict())


@pytest.mark.parametrize(
    ("body", "model", "provider_id"),
    [({}, "m-own", "other"), ({"model": "m-asked"}, "m-asked", "main")],
)
@pytest.mark.parametrize("streamed", [True, False])
def test_the_log_names_the_model_and_provider_the_bot_called(
    tmp_path: Path, down: Down, capsys, body: dict, model: str, provider_id: str, streamed: bool
) -> None:
    vault = VaultService(tmp_path, kdf_params=KDF)
    vault.unlock("thyca")
    save(config(down.url), tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, load(tmp_path / "config.json", vault=vault), vault=vault)
    app._bots.create(BotCard(
        bot_id="march", name="March", role="Coder", description="viết code",
        model=BotModel(id="m-own"),
    ))
    httpd, thread = _start(tmp_path, app)
    try:
        path = "/api/bots/march/dm/turn"
        if streamed:
            last = stream(httpd, f"{path}/stream", {"text": "chào", **body})[-1]
            assert (last["type"], last["code"]) == ("turn.failed", "llm_error")
        else:
            assert _call(httpd, path, method="POST", data={"text": "chào", **body})[0] == 503
    finally:
        _stop(httpd, thread)
        app.shutdown()
    assert down.models and set(down.models) == {model}
    log = capsys.readouterr().err
    assert f"model={model} provider={provider_id} code=llm_error" in log
    assert "model=m-default" not in log

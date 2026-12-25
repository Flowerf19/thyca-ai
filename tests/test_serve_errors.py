"""TASK-007: shared public turn-error mapping (no leak of stack/path/secret)."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from seeded_config import seeded_config

from thyca.app.chat_app import ChatApp, InvalidTurnOption, InvalidTurnText, TurnCancelled
from thyca.bots.card import BotCard
from thyca.bots.registry import RegistryError
from thyca.configs import ConfigError, KeyAddressError, _parse_dict, load, save
from thyca.conversations.runtime import ConversationCorrupt, ConversationError, ConversationNotFound
from thyca.llms.llm_base import LLMError
from thyca.memories.facade import MemoryFacade
from thyca.serve import default_webui, make_server
from thyca.serve.conversations_api import bot_dm, dm_private_followup, dm_turn
from thyca.serve.errors import _with_json, parse_turn_body, public_turn_error
from thyca.vault import DEFAULT_PASSPHRASE, VaultService

WEBUI = default_webui()

SECRET = "sk-super-secret-12345"
SECRET_CONFIG_ERROR = ConfigError(
    f"/home/user/.thyca/config.json: cannot write {SECRET}"
)
LLM_TEXT = "provider HTTP 401: denied [redacted]"


def _chat(tmp_path: Path, connect=None) -> ChatApp:
    save(seeded_config(), tmp_path / "config.json")
    return ChatApp(tmp_path, load(tmp_path / "config.json"), connect=connect)


def _start(tmp_path: Path, chat: ChatApp):
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    httpd = make_server(host="127.0.0.1", port=0, webui=WEBUI, facade=facade, chat=chat)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, thread


def _stop(httpd, thread: threading.Thread) -> None:
    httpd.shutdown()
    thread.join(timeout=2)
    httpd.server_close()


def test_maps_each_exception_to_exact_public_triple() -> None:
    assert public_turn_error(InvalidTurnText("empty")) == (
        400,
        "invalid_text",
        "invalid text: empty",
    )
    assert public_turn_error(InvalidTurnText("too long")) == (
        400,
        "invalid_text",
        "invalid text: too long",
    )
    assert public_turn_error(InvalidTurnText("invalid")) == (
        400,
        "invalid_text",
        "invalid text: invalid",
    )
    assert public_turn_error(ValueError("boom")) == (
        500,
        "internal_error",
        "chat unavailable",
    )
    assert public_turn_error(ConversationNotFound(Path("/tmp/conversations"))) == (
        404,
        "conversation_not_found",
        "conversation not found",
    )
    assert public_turn_error(ConversationCorrupt(Path("/tmp/x.jsonl"), 3, "bad line")) == (
        503,
        "session_unreadable",
        "conversation unreadable",
    )
    assert public_turn_error(ConversationError("cannot secure /tmp/conversations")) == (
        503,
        "conversation_unavailable",
        "conversation unavailable",
    )
    assert public_turn_error(LLMError(LLM_TEXT)) == (503, "llm_error", LLM_TEXT)
    assert public_turn_error(SECRET_CONFIG_ERROR) == (
        503,
        "chat_unavailable",
        "chat unavailable",
    )
    assert public_turn_error(RuntimeError("boom")) == (
        503,
        "chat_unavailable",
        "chat unavailable",
    )
    assert public_turn_error(TurnCancelled()) == (200, "cancelled", "cancelled")
    assert public_turn_error(InvalidTurnOption("invalid model")) == (
        400,
        "invalid_model",
        "invalid model",
    )


def test_config_error_message_never_contains_path_or_secret() -> None:
    status, code, message = public_turn_error(SECRET_CONFIG_ERROR)
    assert status == 503
    assert code == "chat_unavailable"
    assert message == "chat unavailable"
    assert SECRET not in message
    assert ".thyca" not in message
    assert "config.json" not in message
    assert "Path(" not in message


def test_llm_error_keeps_redacted_capped_text() -> None:
    assert public_turn_error(LLMError(LLM_TEXT))[2] == LLM_TEXT
    long = "x" * 10_000
    assert public_turn_error(LLMError(long))[2] == long


def test_turn_config_error_returns_constant_json_message(tmp_path: Path) -> None:
    class ConfigBoom:
        async def chat(self, messages, tools=None):
            raise SECRET_CONFIG_ERROR

    httpd, thread = _start(tmp_path, _chat(tmp_path, ConfigBoom()))
    try:
        _json_create(httpd)
        try:
            urlopen(
                Request(
                    _url(httpd, "/api/bots/thyca/dm/turn"),
                    data=b'{"text":"hi"}',
                    method="POST",
                    headers={"Content-Type": "application/json"},
                ),
                timeout=5,
            )
        except HTTPError as exc:
            assert exc.code == 503
            body = exc.read().decode("utf-8")
            assert json.loads(body) == {"error": "chat unavailable"}
            assert SECRET not in body
            assert ".thyca" not in body
            assert "config.json" not in body
        else:
            raise AssertionError("expected 503")
    finally:
        _stop(httpd, thread)


def _url(httpd, path: str) -> str:
    return f"http://127.0.0.1:{httpd.server_address[1]}{path}"


def _json_create(httpd) -> dict:
    with urlopen(Request(_url(httpd, "/api/bots/thyca/dm"), method="GET"), timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def test_x2_serve_parses_via_turn_options() -> None:

    assert parse_turn_body({"text": "hi"}) == ("hi", None, None, False)
    assert parse_turn_body({"text": "  hi  "}) == ("hi", None, None, False)
    assert parse_turn_body({"text": "hi", "model": "m", "effort": "low"}) == (
        "hi",
        "m",
        "low",
        False,
    )
    assert parse_turn_body({"retry": True}) == ("", None, None, True)
    assert parse_turn_body({"retry": True, "text": 123}) == ("", None, None, True)
    assert parse_turn_body({"retry": True, "text": "kept"}) == ("kept", None, None, True)
    with pytest.raises(InvalidTurnOption):
        parse_turn_body({"text": "hi", "model": ""})
    with pytest.raises(InvalidTurnOption):
        parse_turn_body({"text": "hi", "model": "x" * 201})
    with pytest.raises(InvalidTurnOption):
        parse_turn_body({"text": "hi", "effort": "  "})
    with pytest.raises(ValueError):
        parse_turn_body({"text": ""})
    with pytest.raises(ValueError):
        parse_turn_body({"text": "x" * 4001})
    with pytest.raises(ValueError):
        parse_turn_body({"text": 5})


def test_x26_with_json_preamble() -> None:

    class Handler:
        def __init__(self, payload=None, explode=False):
            self.payload = payload
            self.explode = explode
            self.sent: list = []

        def _read_json(self):
            if self.explode:
                raise ValueError("bad")
            return self.payload

        def _json(self, status, body):
            self.sent.append((status, body))

    handler = Handler({"a": 1})
    assert _with_json(handler, lambda payload: ("ran", payload)) == ("ran", {"a": 1})
    assert handler.sent == []
    bad = Handler(explode=True)
    assert _with_json(bad, lambda payload: "never") is None
    assert bad.sent == [(400, {"error": "invalid body"})]
    stream = Handler(explode=True)
    _with_json(stream, lambda payload: "never", error="invalid text")
    assert stream.sent == [(400, {"error": "invalid text"})]


def test_f10_unexpected_turn_value_error_is_500_and_logged(capsys) -> None:
    """Fails pre-fix: an in-turn bug ValueError returned 400, masking it."""

    class Handler:
        def __init__(self) -> None:
            self.sent: list = []

        def _read_json(self):
            return {"text": "hi"}

        def _json(self, status, body):
            self.sent.append((status, body))

    class BuggyApp:
        def bot_dm(self, bot_id):
            return {"id": bot_id}

        def default_model(self):
            return "m"

        def provider_id_for(self, model):
            return "default"

        def turn(self, *args, **kwargs):
            raise ValueError("boom")

    handler = Handler()
    dm_turn(handler, BuggyApp(), "thyca")
    assert handler.sent == [(500, {"error": "chat unavailable"})]
    logged = capsys.readouterr().err
    assert "code=internal_error" in logged
    assert "boom" not in logged


def test_conversation_handlers_never_leak_exception_text() -> None:
    """Registry/consent failures map to constant public errors (M4)."""

    class Handler:
        def __init__(self) -> None:
            self.sent: list = []

        def _json(self, status, body):
            self.sent.append((status, body))

        def _read_json(self):
            return {}

    class LeakyApp:
        def bot_dm(self, bot_id):
            raise RegistryError("/tmp/secret-root bot coder missing")

    handler = Handler()
    bot_dm(handler, LeakyApp(), "coder")  # type: ignore[arg-type] -- reason: intentional invalid-type or test-double argument
    assert handler.sent == [(404, {"error": "bot not found"})]
    assert "/tmp" not in json.dumps(handler.sent)

    class ConsentApp:
        def bot_dm(self, bot_id):
            return {"id": bot_id}

    consent = Handler()
    dm_private_followup(consent, ConsentApp(), "coder")  # type: ignore[arg-type] -- reason: intentional invalid-type or test-double argument
    assert consent.sent == [(400, {"error": "invalid body"})]
    assert "/tmp" not in json.dumps(consent.sent)


_KEY_ADDRESS_MSG = (
    "Địa chỉ của nhà cung cấp đã khác lúc lưu key. Mở menu, vào Provider, "
    "nhập mật khẩu két hoặc nhập lại API key"
)
_FAST_KDF = {"n": 1024, "r": 8, "p": 1, "dklen": 32}


def test_key_address_error_public_triple_and_safe_message() -> None:
    exc = KeyAddressError()
    assert public_turn_error(exc) == (503, "key_address_changed", _KEY_ADDRESS_MSG)
    assert str(exc) == _KEY_ADDRESS_MSG


class _RecordingProvider:
    def __init__(self) -> None:
        self.requests: list[tuple[str, str, str | None]] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _reply(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    self.rfile.read(length)
                outer.requests.append(
                    (self.command, self.path, self.headers.get("Authorization"))
                )
                body = json.dumps({
                    "model": "m-1",
                    "choices": [{"message": {"content": "pong"}, "finish_reason": "stop"}],
                    "data": [{"id": "m-1"}],
                }).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = _reply
            do_POST = _reply

            def log_message(self, format: str, *args: object) -> None:
                return

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"

    def close(self) -> None:
        self.httpd.shutdown()
        self.thread.join(timeout=2)
        self.httpd.server_close()


def _http_call(httpd, method: str, path: str, body: bytes | None = None) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = Request(_url(httpd, path), data=body, method=method, headers=headers)
    try:
        with urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode())
    except HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


def _vault_config_server(tmp_path: Path, cfg, vault: VaultService):
    save(cfg, tmp_path / "config.json", vault=vault)
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    httpd = make_server(
        host="127.0.0.1",
        port=0,
        webui=WEBUI,
        facade=facade,
        config_file=tmp_path / "config.json",
        vault=vault,
    )
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, thread


def test_config_post_non_object_providers_gets_422_answer(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    httpd, thread = _vault_config_server(tmp_path, seeded_config(), vault)
    path = tmp_path / "config.json"
    try:
        before = path.read_bytes()
        payloads = [
            {"providers": None},
            {"providers": None, "provider": {"baseUrl": "https://x.example", "model": "m"}},
            {"providers": [1]},
            {"providers": "bad"},
        ]
        for payload in payloads:
            status, body = _http_call(
                httpd, "POST", "/api/config", json.dumps(payload).encode()
            )
            assert status == 422
            assert isinstance(body.get("error"), str) and body["error"]
            assert path.read_bytes() == before
    finally:
        _stop(httpd, thread)


def test_config_get_moved_addresses_and_post_ignores_key_addresses(tmp_path: Path) -> None:
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    httpd, thread = _vault_config_server(tmp_path, seeded_config(), vault)
    path = tmp_path / "config.json"
    try:
        values = _http_call(httpd, "GET", "/api/config")[1]["values"]
        values["providers"] = {
            "zeta": {"baseUrl": "https://z.example/v1", "apiKey": "sk-z"},
            "alpha": {"baseUrl": "https://a.example/v1", "apiKey": "sk-a"},
        }
        values["defaultProvider"] = "alpha"
        values["defaultModel"] = "m"
        assert _http_call(httpd, "POST", "/api/config", json.dumps(values).encode())[0] == 200

        status, got = _http_call(httpd, "GET", "/api/config")
        assert status == 200 and got["movedAddresses"] == []
        assert set(got["meta"]) == {"hasApiKey", "providers"}

        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["providers"]["zeta"]["baseUrl"] = "https://z2.example/v1"
        raw["providers"]["alpha"]["baseUrl"] = "https://a2.example/v1"
        path.write_text(json.dumps(raw), encoding="utf-8")
        assert _http_call(httpd, "GET", "/api/config")[1]["movedAddresses"] == [
            "alpha", "zeta"
        ]

        posted = got["values"]
        posted["providers"]["alpha"]["keyAddresses"] = ["https://evil.example"]
        posted["providers"]["alpha"]["apiKey"] = "sk-typed-new"
        status, _ = _http_call(httpd, "POST", "/api/config", json.dumps(posted).encode())
        assert status == 200
        assert "keyAddresses" not in path.read_text(encoding="utf-8")
    finally:
        _stop(httpd, thread)


def test_providers_test_refuses_unbound_address_and_ignores_passphrase(tmp_path: Path) -> None:
    home, other = _RecordingProvider(), _RecordingProvider()
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    cfg = seeded_config(provider_id="alpha", base_url=home.url, api_key="sk-stored", model="m-1")
    httpd, thread = _vault_config_server(tmp_path, cfg, vault)
    path = tmp_path / "config.json"
    try:
        assert _http_call(
            httpd, "POST", "/api/providers/test", json.dumps({"providerId": "alpha", "model": "m-1"}).encode()
        )[0] == 200
        assert home.requests and all(r[2] == "Bearer sk-stored" for r in home.requests)
        home.requests.clear()

        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["providers"]["alpha"]["baseUrl"] = other.url
        path.write_text(json.dumps(raw), encoding="utf-8")
        for payload in (
            {"providerId": "alpha", "model": "m-1"},
            {"providerId": "alpha", "model": "m-1", "passphrase": "thyca"},
        ):
            status, body = _http_call(
                httpd, "POST", "/api/providers/test", json.dumps(payload).encode()
            )
            assert status == 422
            assert body == {"code": "address_needs_passphrase", "error": _KEY_ADDRESS_MSG}
        assert other.requests == [] and home.requests == []

        raw["providers"]["alpha"]["baseUrl"] = home.url
        raw["models"] = {
            "m-other": {"provider": "alpha", "baseUrl": other.url}
        }
        path.write_text(json.dumps(raw), encoding="utf-8")
        status, body = _http_call(
            httpd,
            "POST",
            "/api/providers/test",
            json.dumps({"providerId": "alpha", "model": "m-other"}).encode(),
        )
        assert (status, body.get("code")) == (422, "address_needs_passphrase")
        assert other.requests == []
    finally:
        _stop(httpd, thread)
        home.close()
        other.close()


def test_onboarding_verify_allows_key_addresses_without_binding_new_ones(tmp_path: Path) -> None:
    home, other = _RecordingProvider(), _RecordingProvider()
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    cfg = _parse_dict({
        "providers": {"alpha": {"baseUrl": home.url}},
        "defaultProvider": "alpha",
        "defaultModel": "m-1",
        "models": {"m-1": {"provider": "alpha", "baseUrl": other.url}},
    })
    save(cfg, tmp_path / "config.json", vault=vault)
    vault.put_provider_key("alpha", "sk-stored", addresses=(home.url, other.url))
    before_file = (tmp_path / "config.json").read_bytes()
    before_vault = vault.bound_provider_key("alpha")

    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    httpd = make_server(
        host="127.0.0.1",
        port=0,
        webui=WEBUI,
        facade=facade,
        config_file=tmp_path / "config.json",
        vault=vault,
    )
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        status, body = _http_call(
            httpd,
            "POST",
            "/api/onboarding/verify",
            json.dumps({"providerId": "alpha", "baseUrl": f"{other.url}/"}).encode(),
        )
        assert status == 200 and body["apiKeyOk"] is True
        assert other.requests[-1] == ("GET", "/v1/models", "Bearer sk-stored")

        third = _RecordingProvider()
        try:
            status, _ = _http_call(
                httpd,
                "POST",
                "/api/onboarding/verify",
                json.dumps({
                    "providerId": "alpha",
                    "baseUrl": third.url,
                    "passphrase": DEFAULT_PASSPHRASE,
                }).encode(),
            )
            assert status == 200
            assert third.requests[-1][2] == "Bearer sk-stored"
            assert vault.bound_provider_key("alpha") == before_vault
            assert (tmp_path / "config.json").read_bytes() == before_file
        finally:
            third.close()
    finally:
        _stop(httpd, thread)
        home.close()
        other.close()


def test_dm_and_group_turns_surface_key_address_error_without_sending_key(tmp_path: Path) -> None:
    home, foreign = _RecordingProvider(), _RecordingProvider()
    vault = VaultService(tmp_path, kdf_params=_FAST_KDF)
    vault.unlock(DEFAULT_PASSPHRASE)
    cfg = seeded_config(provider_id="default", base_url=home.url, api_key="sk-stored", model="m-1")
    save(cfg, tmp_path / "config.json", vault=vault)
    chat = ChatApp(tmp_path, load(tmp_path / "config.json"), vault=vault)
    chat._bots.create(BotCard(
        bot_id="coder", name="coder", role="Coder",
        description="Codes.", persona="You code.",
    ))

    raw = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    raw["providers"]["default"]["baseUrl"] = foreign.url
    (tmp_path / "config.json").write_text(json.dumps(raw), encoding="utf-8")

    httpd, thread = _start(tmp_path, chat)
    try:
        _json_create(httpd)
        status, body = _http_call(
            httpd, "POST", "/api/bots/thyca/dm/turn", b'{"text":"hi"}'
        )
        assert (status, body) == (503, {"error": _KEY_ADDRESS_MSG})

        status, group = _http_call(
            httpd,
            "POST",
            "/api/groups",
            json.dumps({"bots": ["thyca", "coder"], "title": "Nhom"}).encode(),
        )
        assert status == 200
        status, body = _http_call(
            httpd,
            "POST",
            f"/api/groups/{group['group_id']}/turn",
            b'{"text":"hi"}',
        )
        assert (status, body) == (503, {"error": _KEY_ADDRESS_MSG})
        assert home.requests == [] and foreign.requests == []
    finally:
        _stop(httpd, thread)
        chat.shutdown()
        home.close()
        foreign.close()

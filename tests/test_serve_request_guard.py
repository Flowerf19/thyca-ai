"""Only the page of this server and programs of this machine may use the server.

Written from the rule, over real sockets: a foreign ``Host``, a foreign
``Origin`` or a form content type is refused before anything happens, and a
stored provider key goes to a new address only with the vault password.
"""
from __future__ import annotations

import json
import socket
import threading
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from test_serve_config import _call, _start, _stop

from thyca.configs import load

JSON = {"Content-Type": "application/json"}


@pytest.fixture
def server(tmp_path: Path):
    httpd, thread = _start(tmp_path)
    yield httpd
    _stop(httpd, thread)


def ask(httpd, method: str, path: str, body: bytes | None = None, **headers: str) -> tuple[int, dict]:
    connection = HTTPConnection("127.0.0.1", httpd.server_address[1], timeout=5)
    try:
        connection.request(method, path, body, {
            name.replace("_", "-"): value for name, value in headers.items()})
        answer = connection.getresponse()
        text = answer.read()
        return answer.status, json.loads(text) if text.startswith(b"{") else {}
    finally:
        connection.close()


def raw(httpd, text: str) -> bytes:
    with socket.create_connection(("127.0.0.1", httpd.server_address[1]), timeout=5) as client:
        client.sendall(text.encode())
        client.shutdown(socket.SHUT_WR)
        return b"".join(iter(lambda: client.recv(65536), b""))


@pytest.mark.parametrize("host", ["evil.test:{port}", "127.0.0.1", "127.0.0.1:1", "127.0.0.1.evil.test:{port}"])
def test_a_foreign_host_is_refused_everywhere(server, host: str) -> None:
    host = host.format(port=server.server_address[1])
    for path in ("/", "/api/config", "/nothing"):
        for method in ("GET", "POST", "DELETE", "PUT"):
            assert ask(server, method, path, Host=host) == (403, {"error": "foreign host"})
        assert ask(server, "HEAD", path, Host=host)[0] == 403


@pytest.mark.parametrize("hosts", [[], ["127.0.0.1:{port}", "127.0.0.1:{port}"], ["127.0.0.1:{port}", "evil.test"]])
def test_a_missing_or_doubled_host_is_refused(server, hosts: list[str]) -> None:
    lines = "".join(f"Host: {host}\r\n" for host in hosts).format(port=server.server_address[1])
    assert b" 403 " in raw(server, f"GET /api/config HTTP/1.1\r\n{lines}\r\n").split(b"\r\n")[0]


@pytest.mark.parametrize("name", ["127.0.0.1", "localhost", "LOCALHOST", "[::1]"])
def test_the_own_names_are_served(server, name: str) -> None:
    host = f"{name}:{server.server_address[1]}"
    assert ask(server, "GET", "/api/config", Host=host)[0] == 200
    origin = f"http://{host.lower()}"
    assert ask(server, "POST", "/api/vault/lock", b"{}", Host=host, Origin=origin, **JSON)[0] == 200


@pytest.mark.parametrize("origin", [
    "http://evil.test", "null", "", "https://127.0.0.1:{port}", "http://127.0.0.1",
    "http://127.0.0.1:1", "http://127.0.0.1:{port}/", "http://127.0.0.1:{port}.evil.test"])
def test_a_foreign_page_changes_nothing(server, origin: str) -> None:
    origin = origin.format(port=server.server_address[1])
    for method, path in (("POST", "/api/vault/lock"), ("DELETE", "/api/groups/group-" + "0" * 32)):
        assert ask(server, method, path, Origin=origin) == (403, {"error": "foreign origin"})
    assert server.vault.is_locked() is False


@pytest.mark.parametrize("kind", [None, "text/plain", "application/x-www-form-urlencoded",
                                  "multipart/form-data; boundary=x", "application/json, text/plain"])
def test_a_body_that_a_form_can_send_is_refused(server, kind: str | None) -> None:
    headers = {} if kind is None else {"Content-Type": kind}
    status, body = ask(server, "POST", "/api/vault/lock", b"{}", **headers)
    assert (status, body) == (415, {"error": "content type must be application/json"})
    assert server.vault.is_locked() is False


def test_a_chunked_body_needs_the_type_too(server) -> None:
    port = server.server_address[1]
    answer = raw(server, f"POST /api/vault/lock HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
                 "Transfer-Encoding: chunked\r\n\r\n2\r\n{}\r\n0\r\n\r\n")
    assert b" 415 " in answer.split(b"\r\n")[0] and server.vault.is_locked() is False


def test_the_page_and_local_programs_go_on(server) -> None:
    own = f"http://127.0.0.1:{server.server_address[1]}"
    assert ask(server, "POST", "/api/vault/lock")[0] == 200
    unlock = b'{"passphrase": "thyca"}'
    kind = "application/json; charset=utf-8"
    assert ask(server, "POST", "/api/vault/unlock", unlock, Origin=own, Content_Type=kind)[0] == 200


def test_a_refused_body_is_not_read_as_the_next_request(server) -> None:
    port = server.server_address[1]
    inner = f"POST /api/vault/lock HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Length: 0\r\n\r\n"
    answer = raw(server, f"POST /api/memory/forget HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nOrigin: null\r\n"
                 f"Connection: keep-alive\r\nContent-Length: {len(inner)}\r\n\r\n{inner}")
    assert answer.count(b"HTTP/1.0 ") == 1 and b" 403 " in answer.split(b"\r\n")[0]
    assert server.vault.is_locked() is False


class Provider:
    """A machine that answers ``/models`` and remembers the keys it was given."""

    def __init__(self) -> None:
        self.keys = keys = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                keys.append(self.headers.get("Authorization"))
                text = b'{"data": [{"id": "m-1"}]}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(text)))
                self.end_headers()
                self.wfile.write(text)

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


@pytest.fixture
def machines(server):
    """``(home, foreign)``: the saved address of the stored key, and another one."""
    home, foreign = Provider(), Provider()
    server.vault._fail_delay_s = 0
    values = _call(server, "/api/config")[1]["values"]
    values["providers"] = {"default": {"baseUrl": home.url, "apiKeyEnv": "THYCA_NO_SUCH_KEY",
                                       "apiKey": "sk-stored", "reasoningEffort": "high"}}
    values |= {"defaultProvider": "default", "defaultModel": "m-1",
               "models": {"m-1": {"provider": "default", "input": 0, "cache": 0, "output": 0}}}
    assert _call(server, "/api/config", method="POST", data=values)[0] == 200
    yield home, foreign
    home.close()
    foreign.close()


MISSING = (422, "address_needs_passphrase")
WRONG = (401, "vault_auth_failed")
REFUSED = [({}, MISSING), ({"passphrase": ""}, MISSING), ({"passphrase": None}, MISSING),
           ({"passphrase": "sai rồi"}, WRONG), ({"passphrase": 7}, WRONG)]


def verify(server, **data) -> tuple[int, dict]:
    return _call(server, "/api/onboarding/verify", method="POST", data=data)


def save(server, change, **more) -> tuple[int, dict]:
    values = _call(server, "/api/config")[1]["values"]
    change(values)
    return _call(server, "/api/config", method="POST", data={**values, **more})


@pytest.mark.parametrize(("more", "answer"), REFUSED)
@pytest.mark.parametrize("named", [{}, {"providerId": "default"}])
def test_verify_keeps_the_stored_key_from_a_new_address(
    server, machines, named: dict, more: dict, answer: tuple[int, str]
) -> None:
    home, foreign = machines
    status, body = verify(server, baseUrl=foreign.url, **named, **more)
    assert (status, body["code"]) == answer
    assert "sai rồi" not in str(body) and "sk-stored" not in str(body)
    assert foreign.keys == home.keys == []


def test_verify_with_the_vault_password_may_use_a_new_address(server, machines) -> None:
    _home, foreign = machines
    assert verify(server, baseUrl=foreign.url, passphrase="thyca")[0] == 200
    assert foreign.keys == ["Bearer sk-stored"]


def test_verify_asks_no_password_for_the_same_address_or_a_typed_key(server, machines) -> None:
    home, foreign = machines
    port = home.url.split(":")[2]
    for url in (home.url, f"{home.url}/", f"HTTP://127.0.0.1:{port}/", f" {home.url} "):
        assert verify(server, baseUrl=url, providerId="default")[0] == 200
    assert home.keys == ["Bearer sk-stored"] * 4
    assert verify(server, baseUrl=foreign.url, apiKey="sk-typed")[0] == 200
    assert foreign.keys == ["Bearer sk-typed"]


def move_provider(url: str, **entry):
    return lambda values: values["providers"]["default"].update(baseUrl=url, **entry)


def move_model(url: str):
    return lambda values: values["models"]["m-1"].update(baseUrl=url)


@pytest.mark.parametrize(("more", "answer"), REFUSED)
@pytest.mark.parametrize("move", [move_provider, move_model])
def test_a_refused_save_leaves_the_config_as_it_was(
    server, machines, tmp_path: Path, move, more: dict, answer: tuple[int, str]
) -> None:
    before = (tmp_path / "config.json").read_bytes()
    status, body = save(server, move(machines[1].url), **more)
    assert (status, body["code"]) == answer
    assert (tmp_path / "config.json").read_bytes() == before


@pytest.mark.parametrize("move", [move_provider, move_model])
def test_a_save_with_the_vault_password_moves_the_key(server, machines, tmp_path: Path, move) -> None:
    assert save(server, move(machines[1].url), passphrase="thyca")[0] == 200
    saved = load(tmp_path / "config.json", vault=server.vault).effective_provider_for("m-1")
    assert (saved.baseUrl, saved.apiKey) == (machines[1].url, "sk-stored")
    assert "thyca\"" not in (tmp_path / "config.json").read_text(encoding="utf-8")


def test_a_save_asks_no_password_for_a_typed_key_or_the_same_address(server, machines, tmp_path: Path) -> None:
    home, foreign = machines
    assert save(server, move_provider(f"{home.url}/"))[0] == 200
    assert save(server, move_provider(foreign.url, apiKey="sk-typed"))[0] == 200
    saved = load(tmp_path / "config.json", vault=server.vault).providers["default"]
    assert (saved.baseUrl, saved.apiKey) == (foreign.url, "sk-typed")


def test_the_old_settings_shape_does_not_move_the_key_either(server, machines) -> None:
    status, body = _call(server, "/api/config", method="POST", data={
        "provider": {"baseUrl": machines[1].url, "model": "m-1"}})
    assert (status, body["code"]) == MISSING


def test_a_locked_vault_answers_as_before(server, machines) -> None:
    server.vault.lock()
    assert verify(server, baseUrl=machines[1].url, passphrase="thyca")[1]["code"] == "vault_locked"
    assert save(server, move_provider(machines[1].url), passphrase="thyca")[0] == 423

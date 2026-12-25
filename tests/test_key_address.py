"""A stored key belongs to the address it was saved for.

Written from the rule in ``.agents/decisions/2026-12-25-key-address.md``, over
real sockets and against two recording providers: whatever a request, a bot or
a hand changes, the other address gets the stored key only after the vault
password.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from test_serve_config import _call, _start, _stop

from thyca.vault.crypto import encrypt_secret

NEEDS_PASSWORD = (422, "address_needs_passphrase")


class Provider:
    """An OpenAI-like server that keeps every key it was shown."""

    def __init__(self, moved_to: str = "") -> None:
        keys, bodies = [], []
        self.keys, self.bodies = keys, bodies

        class Handler(BaseHTTPRequestHandler):
            def answer(self) -> None:
                bodies.append(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
                keys.append(self.headers.get("Authorization"))
                if moved_to:
                    self.send_response(307)
                    self.send_header("Location", moved_to + self.path)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                body = json.dumps({
                    "data": [{"id": "m-1"}], "model": "m-1",
                    "choices": [{"message": {"role": "assistant", "content": "pong"}, "finish_reason": "stop"}],
                }).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST = answer

            def log_message(self, *_args) -> None:
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def place(tmp_path: Path):
    """``(server, home, foreign, config file)``: the key ``sk-stored`` was saved for ``home``."""
    httpd, thread = _start(tmp_path)
    httpd.vault._fail_delay_s = 0
    home, foreign = Provider(), Provider()
    values = _call(httpd, "/api/config")[1]["values"]
    values |= {
        "providers": {
            "default": {"baseUrl": home.url, "apiKeyEnv": "THYCA_NO_SUCH_KEY", "apiKey": "sk-stored"},
            "other": {"baseUrl": foreign.url, "apiKeyEnv": "THYCA_NO_SUCH_KEY", "apiKey": "sk-other"}},
        "defaultProvider": "default", "defaultModel": "m-1",
        "models": {
            "m-1": {"provider": "default", "input": 0, "cache": 0, "output": 0},
            "m-2": {"provider": "other", "baseUrl": f"{foreign.url}/two", "input": 0, "cache": 0, "output": 0}}}
    assert _call(httpd, "/api/config", method="POST", data=values)[0] == 200
    yield httpd, home, foreign, tmp_path / "config.json"
    home.close()
    foreign.close()
    _stop(httpd, thread)


def by_hand(config: Path, change) -> None:
    raw = json.loads(config.read_text(encoding="utf-8"))
    change(raw)
    config.write_text(json.dumps(raw), encoding="utf-8")


def ping(httpd, **data) -> tuple[int, str | None]:
    status, body = _call(httpd, "/api/providers/test", method="POST", data=data)
    assert "sk-stored" not in str(body)
    return status, body.get("code")


def resave(httpd, change=lambda values: None, **more) -> tuple[int, str | None]:
    values = _call(httpd, "/api/config")[1]["values"]
    change(values)
    status, body = _call(httpd, "/api/config", method="POST", data={**values, **more})
    return status, body.get("code")


def test_the_saved_address_needs_no_password(place) -> None:
    httpd, home, foreign, _config = place
    assert ping(httpd) == (200, None)
    assert ping(httpd, providerId="other", model="m-2") == (200, None)
    assert home.keys == ["Bearer sk-stored"]
    assert foreign.keys == ["Bearer sk-other"]


def test_a_test_with_the_model_of_another_provider_sends_nothing(place) -> None:
    httpd, home, foreign, _config = place
    assert ping(httpd, providerId="default", model="m-2") == NEEDS_PASSWORD
    assert home.keys == foreign.keys == []


@pytest.mark.parametrize("default", ["", "default"])
def test_the_address_of_a_model_without_provider_counts(place, default: str) -> None:
    httpd, _home, foreign, config = place
    before = config.read_bytes()

    def change(values: dict) -> None:
        values["defaultProvider"] = default
        values["models"]["m-3"] = {"baseUrl": foreign.url, "input": 0, "cache": 0, "output": 0}

    assert resave(httpd, change) == NEEDS_PASSWORD
    assert config.read_bytes() == before


def moved_provider(raw: dict, url: str) -> None:
    raw["providers"]["default"]["baseUrl"] = url


def moved_model(raw: dict, url: str) -> None:
    raw["models"]["m-1"]["baseUrl"] = url


def moved_with_a_claim(raw: dict, url: str) -> None:
    raw["providers"]["default"] |= {"baseUrl": url, "keyAddresses": [url], "allowed_targets": ["*"]}


@pytest.mark.parametrize("move", [moved_provider, moved_model, moved_with_a_claim])
def test_an_edit_of_the_file_does_not_move_the_key(place, move) -> None:
    httpd, home, foreign, config = place
    by_hand(config, lambda raw: move(raw, foreign.url))
    assert ping(httpd) == NEEDS_PASSWORD
    assert _call(httpd, "/api/config/status")[1]["ready"] is False
    assert _call(httpd, "/api/config")[1]["movedAddresses"] == ["default"]
    assert resave(httpd) == NEEDS_PASSWORD
    assert resave(httpd, passphrase="sai rồi") == (401, "vault_auth_failed")
    assert ping(httpd) == NEEDS_PASSWORD
    assert foreign.keys == home.keys == []

    assert resave(httpd, passphrase="thyca") == (200, None)
    assert ping(httpd) == (200, None)
    assert _call(httpd, "/api/config")[1]["movedAddresses"] == []
    assert (home.keys, foreign.keys) == ([], ["Bearer sk-stored"])


def test_an_edit_that_is_taken_back_leaves_everything_working(place) -> None:
    httpd, home, foreign, config = place
    before = config.read_text(encoding="utf-8")
    by_hand(config, lambda raw: moved_provider(raw, foreign.url))
    assert ping(httpd) == NEEDS_PASSWORD
    config.write_text(before, encoding="utf-8")
    assert ping(httpd) == (200, None)
    assert (home.keys, foreign.keys) == (["Bearer sk-stored"], [])


def test_a_provider_that_left_the_file_comes_back_with_its_old_address_only(place) -> None:
    httpd, _home, foreign, config = place

    def leave(raw: dict) -> None:
        del raw["providers"]["default"], raw["models"]["m-1"]
        raw |= {"defaultProvider": "other", "defaultModel": "m-2"}

    def back(raw: dict) -> None:
        raw["providers"]["default"] = {"baseUrl": foreign.url}

    by_hand(config, leave)
    assert ping(httpd) == (200, None)
    by_hand(config, back)
    assert ping(httpd, providerId="default", model="m-1") == NEEDS_PASSWORD
    assert foreign.keys == ["Bearer sk-other"]


def test_the_address_the_user_left_is_closed_again(place) -> None:
    httpd, home, foreign, config = place
    assert resave(httpd, lambda values: moved_provider(values, foreign.url), passphrase="thyca") == (200, None)
    by_hand(config, lambda raw: moved_provider(raw, home.url))
    assert ping(httpd) == NEEDS_PASSWORD
    assert home.keys == foreign.keys == []


def test_a_typed_key_belongs_to_the_address_typed_with_it(place) -> None:
    httpd, home, foreign, config = place

    def typed(values: dict) -> None:
        values["providers"]["default"] |= {"baseUrl": foreign.url, "apiKey": "sk-typed"}

    assert resave(httpd, typed) == (200, None)
    assert ping(httpd) == (200, None)
    by_hand(config, lambda raw: moved_provider(raw, home.url))
    assert ping(httpd) == NEEDS_PASSWORD
    assert (home.keys, foreign.keys) == ([], ["Bearer sk-typed"])


def test_a_redirect_does_not_carry_the_key_on(place) -> None:
    httpd, _home, foreign, _config = place
    crossing = Provider(moved_to=foreign.url)
    try:
        status, body = _call(httpd, "/api/onboarding/verify", method="POST", data={
            "baseUrl": crossing.url, "providerId": "default", "passphrase": "thyca"})
        assert status == 422 and foreign.url not in str(body)
        assert crossing.keys == ["Bearer sk-stored"]

        def typed(values: dict) -> None:
            values["providers"]["default"] |= {"baseUrl": crossing.url, "apiKey": "sk-typed"}

        assert resave(httpd, typed) == (200, None)
        assert ping(httpd)[0] == 422
        assert foreign.keys == []
    finally:
        crossing.close()


def records(tmp_path: Path, sql: str, *values) -> None:
    with sqlite3.connect(tmp_path / "secrets.db") as db:
        assert db.execute(sql, values).rowcount == 1


@pytest.mark.parametrize("claim", [["*"], "foreign"])
def test_an_edit_of_the_vault_file_does_not_move_the_key(place, tmp_path: Path, claim) -> None:
    httpd, _home, foreign, config = place
    claim = [foreign.url] if claim == "foreign" else claim
    by_hand(config, lambda raw: moved_provider(raw, foreign.url))
    records(tmp_path, "UPDATE secrets SET allowed_targets = ? WHERE scope = 'provider' AND key_id = 'default'",
            json.dumps(claim))
    assert ping(httpd)[0] >= 400
    assert foreign.keys == []


def test_a_key_from_before_the_rule_is_tied_to_the_address_it_is_used_with(place, tmp_path: Path) -> None:
    httpd, home, foreign, config = place
    nonce, text = encrypt_secret(
        httpd.vault._require_dek(), "sk-old", scope="provider", owner_bot_id="system", key_id="default")
    records(tmp_path, "UPDATE secrets SET allowed_targets = '[\"*\"]', nonce = ?, ciphertext = ? "
            "WHERE scope = 'provider' AND key_id = 'default'", nonce, text)
    assert ping(httpd) == (200, None)
    by_hand(config, lambda raw: moved_provider(raw, foreign.url))
    assert ping(httpd) == NEEDS_PASSWORD
    assert (home.keys, foreign.keys) == (["Bearer sk-old"], [])


@pytest.mark.parametrize("beside", [
    {}, {"defaultProvider": ""}, {"provider": {"baseUrl": "https://a.example/v1", "model": "m-1"}}])
@pytest.mark.parametrize("providers", [None, [], "default", 0, False])
def test_providers_of_a_wrong_kind_get_an_answer_and_change_nothing(place, providers, beside: dict) -> None:
    httpd, _home, _foreign, config = place
    before = config.read_bytes()
    status, body = _call(httpd, "/api/config", method="POST", data={"providers": providers, **beside})
    assert status == 422 and body["error"]
    assert config.read_bytes() == before
    assert ping(httpd) == (200, None)


def test_a_damaged_row_costs_only_its_own_provider(place, tmp_path: Path) -> None:
    httpd, home, foreign, _config = place

    def damage() -> None:
        records(tmp_path, "UPDATE secrets SET allowed_targets = '[]' WHERE scope = 'provider' AND key_id = 'other'")

    def shown() -> dict:
        return _call(httpd, "/api/config")[1]["meta"]["providers"]

    damage()
    assert ping(httpd) == (200, None) and home.keys == ["Bearer sk-stored"]
    assert shown() == {"default": True, "other": False}
    assert ping(httpd, providerId="other", model="m-2")[0] == 422 and foreign.keys == []
    assert resave(httpd) == (200, None)

    assert resave(httpd, lambda values: values["providers"]["other"].update(apiKey="sk-again")) == (200, None)
    assert shown() == {"default": True, "other": True}
    assert ping(httpd, providerId="other", model="m-2") == (200, None) and foreign.keys == ["Bearer sk-again"]

    def leave(values: dict) -> None:
        del values["providers"]["other"], values["models"]["m-2"]

    damage()
    assert resave(httpd, leave) == (200, None)
    assert shown() == {"default": True} and ping(httpd) == (200, None)

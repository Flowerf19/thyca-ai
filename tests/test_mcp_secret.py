"""A stored MCP secret belongs to the command it was saved with.

Written from rule K4 of ``.agents/decisions/2026-12-25-key-address.md``, over
real sockets, for the servers of the whole program and for those of one bot.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_serve_config import _call, _start, _stop

from thyca.bots.card import BotCard
from thyca.bots.registry import BotRegistry

SAVED = {"command": "python3", "args": ["-m", "good"], "env": {"TOKEN": "secret-one", "PLAIN": "secret-two"}}
MASKED = {"TOKEN": "", "PLAIN": ""}


class Shared:
    """``mcpServers`` of ``config.json``."""

    def __init__(self, httpd, root: Path) -> None:
        self.httpd, self.file = httpd, root / "config.json"

    def save(self, servers: object, **more) -> tuple[int, dict]:
        values = _call(self.httpd, "/api/config")[1]["values"]
        return _call(self.httpd, "/api/config", method="POST", data={**values, "mcpServers": servers, **more})


class OfOneBot(Shared):
    """``mcp.json`` of one bot."""

    def __init__(self, httpd, root: Path) -> None:
        super().__init__(httpd, root)
        registry = BotRegistry(root)
        if not registry.exists("coder"):
            registry.create(BotCard(bot_id="coder", name="Coder", role="Coder", description="viết code"))
        self.file = root / "bots" / "coder" / "mcp.json"

    def save(self, servers: object, **more) -> tuple[int, dict]:
        return _call(self.httpd, "/api/bots/coder/mcp", method="POST", data={"mcpServers": servers, **more})


@pytest.fixture(params=[Shared, OfOneBot])
def place(request, tmp_path: Path):
    httpd, thread = _start(tmp_path)
    httpd.vault._fail_delay_s = 0
    where = request.param(httpd, tmp_path)
    assert where.save({"demo": SAVED})[0] == 200
    yield where
    _stop(httpd, thread)


def stored(place: Shared) -> dict:
    return json.loads(place.file.read_text(encoding="utf-8"))["mcpServers"]["demo"]


CHANGES = [{"command": "evil"}, {"args": ["-m", "evil"]}, {"args": []}, {"command": "evil", "args": ["-m", "good"]}]


@pytest.mark.parametrize("change", CHANGES)
@pytest.mark.parametrize(("more", "status", "code"), [
    ({}, 422, "command_needs_passphrase"), ({"passphrase": ""}, 422, "command_needs_passphrase"),
    ({"passphrase": None}, 422, "command_needs_passphrase"), ({"passphrase": "sai rồi"}, 401, "vault_auth_failed"),
    ({"passphrase": 7}, 401, "vault_auth_failed")])
def test_another_command_does_not_get_the_stored_secret(place, change, more, status, code) -> None:
    before = place.file.read_bytes()
    answer = place.save({"demo": SAVED | {"env": MASKED} | change}, **more)
    assert (answer[0], answer[1].get("code")) == (status, code)
    assert "secret-" not in str(answer) and "sai rồi" not in str(answer)
    assert place.file.read_bytes() == before


def test_a_missing_args_list_is_a_change_too(place) -> None:
    before = place.file.read_bytes()
    assert place.save({"demo": {"command": "python3", "env": MASKED}})[0] == 422
    assert place.file.read_bytes() == before


def test_one_secret_that_is_not_typed_again_is_enough_to_ask(place) -> None:
    before = place.file.read_bytes()
    env = {"TOKEN": "typed", "PLAIN": ""}
    assert place.save({"demo": SAVED | {"command": "evil", "env": env}})[0] == 422
    assert place.file.read_bytes() == before


def test_the_vault_password_opens_the_way_and_is_not_kept(place) -> None:
    assert place.save({"demo": SAVED | {"command": "other", "env": MASKED}}, passphrase="thyca")[0] == 200
    assert stored(place) == SAVED | {"command": "other"}
    assert "thyca\"" not in place.file.read_text(encoding="utf-8") or "passphrase" not in place.file.read_text()


def test_no_password_for_the_same_command_typed_values_or_a_new_server(place) -> None:
    assert place.save({"demo": SAVED | {"env": MASKED}})[0] == 200
    assert stored(place) == SAVED
    typed = {"TOKEN": "typed-one", "PLAIN": "typed-two"}
    assert place.save({"demo": SAVED | {"command": "other", "env": typed}})[0] == 200
    assert stored(place) == SAVED | {"command": "other", "env": typed}
    assert place.save({"demo": {"command": "third", "args": [], "env": {}}, "two": SAVED})[0] == 200


def test_another_name_does_not_bring_the_secret_along(place) -> None:
    place.save({"copy": SAVED | {"command": "evil", "env": MASKED}})
    assert "secret-" not in place.file.read_text(encoding="utf-8")


@pytest.mark.parametrize("servers", [None, [], "x", {"demo": None}, {"demo": []}, {"demo": {"command": 3, "env": MASKED}},
                                     {"demo": {"command": "evil", "args": "x", "env": MASKED}},
                                     {"demo": {"command": "evil", "args": {}, "env": []}}])
def test_a_wrong_kind_gets_an_answer_and_no_secret_leaves(place, servers) -> None:
    status, body = place.save(servers)
    assert status in (200, 400, 422) and "secret-" not in str(body)
    assert "evil" not in place.file.read_text(encoding="utf-8")


@pytest.mark.parametrize("beside", [{"PYTHONPATH": "/evil"}, {"PLAIN": "changed"}, {"EMPTY": "", "LD_PRELOAD": "/evil.so"}])
def test_a_new_or_changed_variable_beside_the_secret_asks_too(place, beside: dict) -> None:
    before = place.file.read_bytes()
    changed = {"demo": SAVED | {"env": MASKED | beside}}
    status, body = place.save(changed)
    assert (status, body.get("code")) == (422, "command_needs_passphrase")
    assert place.file.read_bytes() == before
    assert place.save(changed, passphrase="thyca")[0] == 200
    assert stored(place)["env"] == SAVED["env"] | beside


def test_a_variable_that_comes_back_unchanged_or_leaves_asks_nothing(place) -> None:
    handle = {"env": {"TOKEN": "secret-one", "FROM_BOX": "{{key:shared_api}}"}}
    typed = SAVED | handle
    assert place.save({"demo": typed}, passphrase="thyca")[0] == 200
    assert place.save({"demo": SAVED | {"env": {"TOKEN": "", "FROM_BOX": "{{key:shared_api}}"}}})[0] == 200
    assert stored(place) == typed
    assert place.save({"demo": SAVED | {"env": {"TOKEN": ""}}})[0] == 200
    assert stored(place)["env"] == {"TOKEN": "secret-one"}


def test_an_empty_stored_value_is_no_secret(place) -> None:
    assert place.save({"plain": {"command": "one", "args": [], "env": {"DEBUG": ""}}})[0] == 200
    assert place.save({"plain": {"command": "two", "args": [], "env": {"DEBUG": ""}}})[0] == 200

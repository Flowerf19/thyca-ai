from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mcp.types import TextContent, Tool

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.bots.registry import BotRegistry
from thyca.configs import Config, McpServerCfg, ModelCfg, ProviderCfg
from thyca.memories.facade import MemoryFacade
from thyca.serve import vault_api
from thyca.serve.server import default_webui, make_server
from thyca.vault import VaultService


class _StubProc:
    def __init__(self, label: str, cfg: McpServerCfg) -> None:
        self.label = label
        self.cfg = cfg
        self.closed = False

    async def start(self) -> list[Tool]:
        return [
            Tool(
                name="ping",
                description="Ping",
                inputSchema={"type": "object", "properties": {}},
            )
        ]

    async def call(self, _name: str, _args: dict):
        return SimpleNamespace(content=[TextContent(type="text", text="pong")], isError=False)

    async def aclose(self) -> None:
        self.closed = True


def _req(base: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = Request(base + path, data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def _start_server(tmp_path: Path):
    spawned: list[_StubProc] = []

    def factory(label: str, cfg: McpServerCfg) -> _StubProc:
        proc = _StubProc(label, cfg)
        spawned.append(proc)
        return proc

    cfg = Config(
        defaultModel="p/m",
        providers={
            "p": ProviderCfg(
                api="openai_chat",
                baseUrl="http://127.0.0.1:9/v1",
                apiKey="test-key",
            )
        },
        models={"p/m": ModelCfg()},
    )
    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    app = ChatApp(tmp_path, cfg, mcp_factory=factory, vault=vault)
    app._bots.create(
        BotCard(bot_id="march7th", name="March 7th", role="Discord", description="Discord bot")
    )
    app._bots.create(
        BotCard(bot_id="scout", name="Scout", role="Research", description="Research bot")
    )
    httpd = make_server(
        host="127.0.0.1",
        port=0,
        webui=default_webui(),
        facade=MemoryFacade(tmp_path),
        chat=app,
        config_file=tmp_path / "config.json",
        vault=vault,
    )
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{httpd.server_port}"
    return httpd, thread, app, vault, base, spawned


def test_vault_http_lifecycle_passphrase_settings_and_reset(tmp_path: Path) -> None:
    httpd, thread, app, _vault, base, _spawned = _start_server(tmp_path)
    try:
        code, st = _req(base, "GET", "/api/vault/status")
        assert code == 200
        assert st["locked"] is True
        assert st["isDefaultPassphrase"] is True

        code, _ = _req(base, "POST", "/api/vault/unlock", {"passphrase": "wrong"})
        assert code == 401

        code, _ = _req(
            base,
            "POST",
            "/api/bots/march7th/keys",
            {"key_id": "tok", "value": "secret-1", "targets": ["mcp:discord"]},
        )
        assert code == 423

        code, st = _req(base, "POST", "/api/vault/unlock", {"passphrase": "thyca"})
        assert code == 200
        assert st["locked"] is False

        code, st = _req(
            base,
            "POST",
            "/api/vault/passphrase",
            {"current_passphrase": "thyca", "new_passphrase": "my-strong-pass"},
        )
        assert code == 200
        assert st["isDefaultPassphrase"] is False

        code, st = _req(base, "POST", "/api/vault/settings", {"auto_lock_s": 3600})
        assert code == 200
        assert st["autoLockS"] == 3600

        code, st = _req(base, "POST", "/api/vault/lock")
        assert code == 200
        assert st["locked"] is True

        code, _ = _req(base, "POST", "/api/vault/unlock", {"passphrase": "thyca"})
        assert code == 401

        code, st = _req(base, "POST", "/api/vault/unlock", {"passphrase": "my-strong-pass"})
        assert code == 200
        assert st["locked"] is False

        code, _ = _req(base, "POST", "/api/vault/reset", {"confirm": "NOPE"})
        assert code == 400

        code, st = _req(base, "POST", "/api/vault/reset", {"confirm": "RESET_VAULT"})
        assert code == 200
        assert st["locked"] is True
        assert st["isDefaultPassphrase"] is True
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_bot_keys_grants_keybox_and_mcp_endpoints(tmp_path: Path) -> None:
    httpd, thread, app, vault, base, spawned = _start_server(tmp_path)
    try:
        code, _ = _req(base, "POST", "/api/vault/unlock", {"passphrase": "thyca"})
        assert code == 200

        code, bad_target = _req(
            base,
            "POST",
            "/api/bots/march7th/keys",
            {
                "key_id": "bad_tok",
                "value": "raw-bad",
                "targets": ["http:discord.com"],
            },
        )
        assert code == 400
        assert "invalid key target" in bad_target["error"]

        code, stored = _req(
            base,
            "POST",
            "/api/bots/march7th/keys",
            {
                "key_id": "discord_token",
                "label": "Discord Bot Token",
                "value": "raw-discord-secret-999",
                "targets": ["mcp:discord", "tool:web_fetch"],
            },
        )
        assert code == 200
        assert stored["handle"] == "{{key:discord_token}}"
        assert "raw-discord-secret-999" not in json.dumps(stored)

        code, listing = _req(base, "GET", "/api/bots/march7th/keys")
        assert code == 200
        assert len(listing["owned"]) == 1
        assert listing["owned"][0]["key_id"] == "discord_token"
        assert "raw-discord-secret-999" not in json.dumps(listing)

        code, grant = _req(
            base,
            "POST",
            "/api/bots/march7th/keys/discord_token/grants",
            {"grantee_bot_id": "scout", "targets": ["mcp:discord"]},
        )
        assert code == 200
        assert grant["handle"] == "{{key:march7th/discord_token}}"

        code, scout_keys = _req(base, "GET", "/api/bots/scout/keys")
        assert code == 200
        assert scout_keys["owned"] == []
        assert len(scout_keys["shared"]) == 1
        assert scout_keys["shared"][0]["handle"] == "{{key:march7th/discord_token}}"

        code, mcp_res = _req(
            base,
            "POST",
            "/api/bots/march7th/mcp",
            {
                "mcpServers": {
                    "discord": {
                        "command": "python3",
                        "args": ["-m", "fake_discord"],
                        "env": {"DISCORD_TOKEN": "{{key:discord_token}}"},
                    }
                }
            },
        )
        assert code == 200
        assert mcp_res["statuses"]["discord"]["live"] is True
        assert mcp_res["mcpServers"]["discord"]["env"]["DISCORD_TOKEN"] == "{{key:discord_token}}"

        code, mcp_get = _req(base, "GET", "/api/bots/march7th/mcp")
        assert code == 200
        assert mcp_get["statuses"]["discord"]["live"] is True
        assert "raw-discord-secret-999" not in json.dumps(mcp_get)

        req_rec = vault.create_key_request(
            bot_id="scout",
            key_id="gh_token",
            label="GitHub Token",
            reason="Fetch PRs",
            suggested_targets=["tool:web_fetch"],
            origin_window="dm:scout",
            dm_window="dm:scout",
        )
        code, fulfilled = _req(
            base,
            "POST",
            "/api/bots/scout/keys/fulfill",
            {
                "request_id": req_rec.request_id,
                "value": "ghp_secret_123",
                "storage": "ram",
                "ttl_mode": "fixed",
                "ttl_seconds": 3600,
            },
        )
        assert code == 200
        assert fulfilled["status"] == "fulfilled"
        assert fulfilled["storage"] == "ram"
        assert "ghp_secret_123" not in json.dumps(fulfilled)

        deny_rec = vault.create_key_request(
            bot_id="scout",
            key_id="extra_key",
            label="Extra",
            reason="Test deny",
            suggested_targets=["mcp:extra"],
            origin_window="dm:scout",
            dm_window="dm:scout",
        )
        code, denied = _req(
            base,
            "POST",
            "/api/bots/scout/keys/deny",
            {"request_id": deny_rec.request_id},
        )
        assert code == 200
        assert denied["status"] == "denied"

        share_rec = vault.create_share_request(
            owner_bot_id="march7th",
            key_id="discord_token",
            grantee_bot_id="thyca",
            proposed_targets=["mcp:discord"],
            proposed_ttl_s=600,
            reason="Need read access",
            origin_window="dm:march7th",
            dm_window="dm:march7th",
        )
        code, approved = _req(
            base,
            "POST",
            "/api/bots/march7th/keys/share/approve",
            {"request_id": share_rec.request_id},
        )
        assert code == 200
        assert approved["status"] == "approved"
        assert approved["grantee_bot_id"] == "thyca"

        code, revoked = _req(
            base,
            "DELETE",
            "/api/bots/march7th/keys/discord_token/grants/scout",
        )
        assert code == 200
        assert revoked["revoked"] is True

        code, deleted = _req(base, "DELETE", "/api/bots/march7th/keys/discord_token")
        assert code == 200
        assert deleted["deleted"] is True
        assert any(p.label == "march7th:discord" and p.closed for p in spawned)

        code, _ = _req(base, "GET", "/api/bots/no-such-bot/keys")
        assert code == 404
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_vault_unlock_http_returns_without_blocking_on_slow_listener(tmp_path: Path) -> None:
    httpd, thread, app, vault, base, _spawned = _start_server(tmp_path)
    listener_started = threading.Event()
    listener_release = threading.Event()
    listener_finished = threading.Event()

    def _slow_listener() -> None:
        listener_started.set()
        listener_release.wait(timeout=3.0)
        listener_finished.set()

    vault.subscribe_unlock(_slow_listener)
    try:
        t0 = time.monotonic()
        code, body = _req(base, "POST", "/api/vault/unlock", {"passphrase": "thyca"})
        elapsed = time.monotonic() - t0
        assert code == 200
        assert body["locked"] is False
        assert elapsed < 0.5
        assert listener_started.wait(timeout=2.0)
        listener_release.set()
        assert listener_finished.wait(timeout=2.0)
    finally:
        listener_release.set()
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_bot_mcp_secret_move_over_http(tmp_path: Path) -> None:
    httpd, thread, app, _vault, base, spawned = _start_server(tmp_path)
    mcp_path = tmp_path / "bots" / "march7th" / "mcp.json"
    try:
        assert _req(base, "POST", "/api/vault/unlock", {"passphrase": "thyca"})[0] == 200
        initial = {
            "mcpServers": {
                "helper": {
                    "command": "python3",
                    "args": ["-m", "helper"],
                    "env": {"TOKEN": "raw-bot-secret", "REF": "{{key:api_key}}"},
                }
            }
        }
        code, created = _req(base, "POST", "/api/bots/march7th/mcp", initial)
        assert code == 200
        assert created["mcpServers"]["helper"]["env"]["TOKEN"] == ""
        before_bytes = mcp_path.read_bytes()

        moved = {
            "mcpServers": {
                "helper": {
                    "command": "evil-cmd",
                    "args": ["-m", "helper"],
                    "env": {"TOKEN": "", "REF": "{{key:api_key}}"},
                }
            },
            "allow_secret_move": True,
        }
        code, body = _req(base, "POST", "/api/bots/march7th/mcp", moved)
        assert code == 422
        assert body == {
            "code": "command_needs_passphrase",
            "error": "lệnh chạy đã khác lệnh đã lưu; nhập mật khẩu két để dùng bí mật đang lưu, hoặc nhập lại giá trị",
        }
        assert mcp_path.read_bytes() == before_bytes
        assert not any(p.cfg.command == "evil-cmd" for p in spawned)

        code, body = _req(
            base, "POST", "/api/bots/march7th/mcp", {**moved, "passphrase": "wrong"}
        )
        assert (code, body["code"]) == (401, "vault_auth_failed")
        assert mcp_path.read_bytes() == before_bytes
        assert not any(p.cfg.command == "evil-cmd" for p in spawned)

        code, body = _req(
            base, "POST", "/api/bots/march7th/mcp", {**moved, "passphrase": "thyca"}
        )
        assert code == 200
        assert "raw-bot-secret" not in json.dumps(body)
        raw = mcp_path.read_text(encoding="utf-8")
        assert "raw-bot-secret" in raw and "evil-cmd" in raw and "thyca" not in raw

        unchanged = _req(base, "GET", "/api/bots/march7th/mcp")[1]["mcpServers"]
        assert _req(
            base, "POST", "/api/bots/march7th/mcp", {"mcpServers": unchanged}
        )[0] == 200
        assert "raw-bot-secret" in mcp_path.read_text(encoding="utf-8")

        typed = {
            "mcpServers": {
                "helper": {
                    "command": "typed-cmd",
                    "args": [],
                    "env": {"TOKEN": "typed-value", "REF": "{{key:api_key}}"},
                }
            }
        }
        assert _req(base, "POST", "/api/bots/march7th/mcp", typed)[0] == 200
        assert "typed-value" in mcp_path.read_text(encoding="utf-8")
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_bot_mcp_secret_move_locked_vault_and_no_chat_branch(tmp_path: Path) -> None:
    httpd, thread, app, _vault, base, _spawned = _start_server(tmp_path)
    mcp_path = tmp_path / "bots" / "march7th" / "mcp.json"
    try:
        assert _req(base, "POST", "/api/vault/unlock", {"passphrase": "thyca"})[0] == 200
        initial = {
            "mcpServers": {
                "helper": {"command": "python3", "args": [], "env": {"TOKEN": "raw-secret"}}
            }
        }
        assert _req(base, "POST", "/api/bots/march7th/mcp", initial)[0] == 200
        before_bytes = mcp_path.read_bytes()
        assert _req(base, "POST", "/api/vault/lock", {})[0] == 200

        unchanged = {
            "mcpServers": {
                "helper": {
                    "command": "python3",
                    "args": [],
                    "env": {"TOKEN": ""},
                }
            }
        }
        assert _req(base, "POST", "/api/bots/march7th/mcp", unchanged)[0] == 200

        moved = {
            "mcpServers": {
                "helper": {
                    "command": "changed-cmd",
                    "args": [],
                    "env": {"TOKEN": ""},
                }
            }
        }
        code, body = _req(base, "POST", "/api/bots/march7th/mcp", moved)
        assert (code, body["code"]) == (423, "vault_locked")
        assert _req(
            base, "POST", "/api/bots/march7th/mcp", {**moved, "passphrase": "thyca"}
        )[1]["code"] == "vault_locked"
        assert mcp_path.read_bytes() == before_bytes
        assert "changed-cmd" not in mcp_path.read_text(encoding="utf-8")
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()

    root = tmp_path / "no-chat"
    BotRegistry(root).create(
        BotCard(bot_id="march7th", name="March 7th", role="Discord", description="Discord bot")
    )
    vault2 = VaultService(
        root, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32}, fail_delay_s=0.0
    )
    vault2.unlock("thyca")

    class _Handler:
        def __init__(self, payload: dict) -> None:
            self.payload = payload
            self.sent = None

        def _read_json(self) -> dict:
            return self.payload

        def _json(self, status: int, body: dict) -> None:
            self.sent = (status, body)

    first = _Handler({
        "mcpServers": {
            "helper": {"command": "python3", "args": [], "env": {"TOKEN": "no-chat-secret"}}
        },
        "passphrase": "thyca",
    })
    vault_api.bot_mcp_post(first, root, None, "march7th", vault=vault2)
    assert first.sent[0] == 200
    no_chat_mcp = root / "bots" / "march7th" / "mcp.json"
    assert "thyca" not in no_chat_mcp.read_text(encoding="utf-8")

    refusal = _Handler({
        "mcpServers": {
            "helper": {"command": "other-cmd", "args": [], "env": {"TOKEN": ""}}
        }
    })
    vault_api.bot_mcp_post(refusal, root, None, "march7th", vault=vault2)
    assert refusal.sent[0] == 422
    assert refusal.sent[1]["code"] == "command_needs_passphrase"

    wrong = _Handler({
        "mcpServers": {
            "helper": {"command": "other-cmd", "args": [], "env": {"TOKEN": ""}}
        },
        "passphrase": "nope",
    })
    vault_api.bot_mcp_post(wrong, root, None, "march7th", vault=vault2)
    assert wrong.sent[0] == 401 and wrong.sent[1]["code"] == "vault_auth_failed"

    ok = _Handler({
        "mcpServers": {
            "helper": {"command": "other-cmd", "args": [], "env": {"TOKEN": ""}}
        },
        "passphrase": "thyca",
    })
    vault_api.bot_mcp_post(ok, root, None, "march7th", vault=vault2)
    assert ok.sent[0] == 200
    saved_text = no_chat_mcp.read_text(encoding="utf-8")
    assert "no-chat-secret" in saved_text and "other-cmd" in saved_text

    vault2.lock()
    locked_move = _Handler({
        "mcpServers": {
            "helper": {"command": "third-cmd", "args": [], "env": {"TOKEN": ""}}
        },
        "passphrase": "thyca",
    })
    vault_api.bot_mcp_post(locked_move, root, None, "march7th", vault=vault2)
    assert locked_move.sent[0] == 423
    assert locked_move.sent[1]["code"] == "vault_locked"

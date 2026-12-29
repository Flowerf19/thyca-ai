from __future__ import annotations

import asyncio
import json
import threading
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from mcp.types import TextContent, Tool

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.bots.context import BotTurnContext, bind_bot_turn_context, reset_bot_turn_context
from thyca.bots.mcp.config import BotMcpError
from thyca.bots.mcp.tools import GROUP_MCP_WAIT_STATUS
from thyca.configs import Config, McpServerCfg, ModelCfg, ProviderEntry, save
from thyca.core.protocol import ToolCall
from thyca.memories.facade import MemoryFacade
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.serve.server import default_webui, make_server
from thyca.vault import DEFAULT_PASSPHRASE, VaultService


class _FakeTavilyProc:
    def __init__(self, label: str, cfg: McpServerCfg) -> None:
        self.label = label
        self.cfg = cfg
        self.closed = False

    async def start(self) -> list[Tool]:
        return [
            Tool(
                name="search",
                description="Web search",
                inputSchema={"type": "object", "properties": {"q": {"type": "string"}}},
            ),
            Tool(
                name="extract",
                description="Extract page",
                inputSchema={"type": "object", "properties": {"url": {"type": "string"}}},
            ),
        ]

    async def call(self, _name: str, _args: dict):
        return SimpleNamespace(content=[TextContent(type="text", text="ok")], isError=False)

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
        raw = err.read().decode("utf-8")
        try:
            return err.code, json.loads(raw)
        except json.JSONDecodeError:
            return err.code, {"raw": raw}


def _build_env(tmp_path: Path):
    spawned: list[_FakeTavilyProc] = []

    def factory(label: str, cfg: McpServerCfg) -> _FakeTavilyProc:
        proc = _FakeTavilyProc(label, cfg)
        spawned.append(proc)
        return proc

    cfg = Config(
        defaultProvider="p",
        defaultModel="p/m",
        providers={
            "p": ProviderEntry(
                api="openai_chat",
                baseUrl="http://127.0.0.1:9/v1",
                apiKey="test-key",
            )
        },
        models={"p/m": ModelCfg(provider="p")},
    )
    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock(DEFAULT_PASSPHRASE)
    save(cfg, tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, cfg, mcp_factory=factory, vault=vault)
    app._bots.create(
        BotCard(
            bot_id="web-researcher",
            name="web-researcher",
            role="Researcher",
            description="Web search bot",
            bash="deny",
        )
    )
    app._bots.create(
        BotCard(
            bot_id="coder",
            name="Coder",
            role="Engineer",
            description="Code bot",
        )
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
    return httpd, thread, app, vault, f"http://127.0.0.1:{httpd.server_port}", spawned


def _submit_as(app: ChatApp, tmp_path: Path, bot_id: str, room_id: str, call: ToolCall):
    bt = bind_bot_id(bot_id)
    ct = bind_bot_turn_context(
        BotTurnContext(sender_id=bot_id, room_id=room_id, thyca_dir=tmp_path)
    )
    try:
        return asyncio.run(app._gateway.submit(call))
    finally:
        reset_bot_turn_context(ct)
        reset_bot_id(bt)


def test_bundled_mcp_approval_one_click_shares_key_and_starts_mcp(tmp_path: Path) -> None:
    httpd, thread, app, vault, base, spawned = _build_env(tmp_path)
    try:
        vault.put_bot_key("thyca", "tavily_api_key", "tvly-secret-live-999", targets=["mcp:tavily"])
        thyca_dm = app.bot_dm("thyca")["conversation_id"]
        group_id = app.create(bots=["thyca", "web-researcher"])["conversation_id"]

        bad_handle_res = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(
                id="m0",
                name="propose_mcp",
                arguments={
                    "bot_id": "web-researcher",
                    "server_name": "tavily",
                    "command": "python3",
                    "args": ["/tmp/tavily.py"],
                    "env": {"TAVILY_API_KEY": "{{key:tavily_api_key}}"},
                    "reason": "Attach Tavily",
                },
            ),
        )
        assert "propose_mcp failed:" in bad_handle_res.content
        assert "{{key:thyca/tavily_api_key}}" in bad_handle_res.content

        prop_res = _submit_as(
            app,
            tmp_path,
            "thyca",
            group_id,
            ToolCall(
                id="m1",
                name="propose_mcp",
                arguments={
                    "bot_id": "web-researcher",
                    "server_name": "tavily",
                    "command": "python3",
                    "args": ["/tmp/tavily.py"],
                    "env": {"TAVILY_API_KEY": "{{key:thyca/tavily_api_key}}"},
                    "reason": "Attach Tavily search for web-researcher",
                },
            ),
        )
        assert prop_res.is_error is False
        prop = json.loads(prop_res.content)
        assert prop["ok"] is True
        assert prop["waiting_for_user"] is True
        assert prop["target_bot_id"] == "web-researcher"
        assert len(prop["bundled_shares"]) == 1
        assert prop["bundled_shares"][0]["handle"] == "{{key:thyca/tavily_api_key}}"
        assert prop["bundled_shares"][0]["targets"] == ["mcp:tavily"]

        dm_msgs = app._conversations.store.load(thyca_dm).messages
        assert any(
            (m.meta or {}).get("kind") == "card"
            and ((m.meta or {}).get("card") or {}).get("type") == "mcp_approval"
            and ((m.meta or {}).get("card") or {}).get("request_id") == prop["request_id"]
            for m in dm_msgs
        )
        group_msgs = app._conversations.store.load(group_id).messages
        assert any(m.content == GROUP_MCP_WAIT_STATUS for m in group_msgs)

        req_store_bytes = (tmp_path / "mcp_requests.json").read_bytes()
        assert b"tvly-secret-live-999" not in req_store_bytes
        assert not (tmp_path / "bots" / "web-researcher" / "mcp.json").exists()

        vault.lock(reason="test")
        code, locked_body = _req(
            base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": prop["request_id"]}
        )
        assert code == 423
        assert locked_body["code"] == "vault_locked"
        assert not (tmp_path / "bots" / "web-researcher" / "mcp.json").exists()

        vault.unlock(DEFAULT_PASSPHRASE)
        code, approved = _req(
            base,
            "POST",
            "/api/bots/thyca/mcp/approve",
            {"request_id": prop["request_id"], "ttl_seconds": 3600},
        )
        assert code == 200, approved
        assert approved["status"] == "approved"
        assert approved["server_status"]["live"] is True
        assert approved["server_status"]["toolCount"] == 2
        assert len(approved["bundled_shares"]) == 1

        tavily_procs = [p for p in spawned if p.label == "web-researcher:tavily"]
        assert len(tavily_procs) == 1
        assert tavily_procs[0].cfg.env["TAVILY_API_KEY"] == "tvly-secret-live-999"

        cards = {c["id"]: c for c in app.bots_list()}
        wr_tools = {t["name"] for t in cards["web-researcher"]["tools"]}
        thyca_tools = {t["name"] for t in cards["thyca"]["tools"]}
        assert {"tavily__search", "tavily__extract"} <= wr_tools
        assert "tavily__search" not in thyca_tools

        code, dup = _req(
            base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": prop["request_id"]}
        )
        assert code == 400
        assert "already approved" in dup["error"]

        get_approve_code, _ = _req(base, "GET", "/api/bots/thyca/mcp/approve")
        get_deny_code, _ = _req(base, "GET", "/api/bots/thyca/mcp/deny")
        assert get_approve_code == 404
        assert get_deny_code == 404

        code, mcp_get = _req(base, "GET", "/api/bots/thyca/mcp")
        assert code == 200
        assert mcp_get["request_states"][prop["request_id"]]["status"] == "approved"
        assert mcp_get["request_states"][prop["request_id"]]["result"]["server_status"]["toolCount"] == 2

        list_res = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(id="m2", name="list_mcp", arguments={"bot_id": "web-researcher"}),
        )
        listed = json.loads(list_res.content)
        assert listed["mcpServers"]["tavily"]["env"]["TAVILY_API_KEY"] == "{{key:thyca/tavily_api_key}}"
        assert listed["statuses"]["tavily"]["live"] is True
        assert "tvly-secret-live-999" not in list_res.content

        rem_res = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(
                id="m3",
                name="propose_mcp",
                arguments={
                    "bot_id": "web-researcher",
                    "action": "remove",
                    "server_name": "tavily",
                    "reason": "Clean up Tavily",
                },
            ),
        )
        rem = json.loads(rem_res.content)
        code, rem_ok = _req(
            base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": rem["request_id"]}
        )
        assert code == 200
        assert rem_ok["mcpServers"] == {}
        assert tavily_procs[0].closed is True
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_child_bot_isolation_deny_and_rollback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    httpd, thread, app, vault, base, _spawned = _build_env(tmp_path)
    try:
        wr_dm = app.bot_dm("web-researcher")["conversation_id"]
        thyca_dm = app.bot_dm("thyca")["conversation_id"]

        denied_other = _submit_as(
            app,
            tmp_path,
            "web-researcher",
            wr_dm,
            ToolCall(
                id="c1",
                name="propose_mcp",
                arguments={
                    "bot_id": "coder",
                    "server_name": "evil",
                    "command": "python3",
                    "reason": "Cross-bot attempt",
                },
            ),
        )
        assert "denied:" in denied_other.content

        denied_list = _submit_as(
            app,
            tmp_path,
            "web-researcher",
            wr_dm,
            ToolCall(id="c2", name="list_mcp", arguments={"bot_id": "coder"}),
        )
        assert "denied:" in denied_list.content

        self_prop = json.loads(
            _submit_as(
                app,
                tmp_path,
                "web-researcher",
                wr_dm,
                ToolCall(
                    id="c3",
                    name="propose_mcp",
                    arguments={
                        "server_name": "plain",
                        "command": "python3",
                        "args": ["-m", "plain_srv"],
                        "reason": "Own plain MCP",
                    },
                ),
            ).content
        )
        assert self_prop["ok"] is True
        code, denied = _req(
            base,
            "POST",
            "/api/bots/web-researcher/mcp/deny",
            {"request_id": self_prop["request_id"]},
        )
        assert code == 200
        assert denied["status"] == "denied"
        assert not (tmp_path / "bots" / "web-researcher" / "mcp.json").exists()

        vault.put_bot_key("thyca", "rollback_key", "rb-secret-555", targets=["mcp:rb"])
        rb_prop = json.loads(
            _submit_as(
                app,
                tmp_path,
                "thyca",
                thyca_dm,
                ToolCall(
                    id="c4",
                    name="propose_mcp",
                    arguments={
                        "bot_id": "web-researcher",
                        "server_name": "rb",
                        "command": "python3",
                        "args": ["-m", "rb_srv"],
                        "env": {"RB_KEY": "{{key:thyca/rollback_key}}"},
                        "reason": "Test rollback",
                    },
                ),
            ).content
        )
        assert len(rb_prop["bundled_shares"]) == 1

        def _boom(*_args, **_kwargs):
            raise BotMcpError("simulated write failure")

        monkeypatch.setattr("thyca.bots.mcp.proposals.write_bot_mcp", _boom)
        code, failed = _req(
            base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": rb_prop["request_id"]}
        )
        assert code == 400
        assert "simulated write failure" in failed["error"]
        assert vault.list_bot_keys("web-researcher")["shared"] == []
        assert app._bot_mcp_service._mcp_requests.get(rb_prop["request_id"]).status == "waiting"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_propose_mcp_never_decrypts_wildcard_handles_through_gateway(tmp_path: Path) -> None:
    httpd, thread, app, vault, _base, _spawned = _build_env(tmp_path)
    try:
        secret = "wild-secret-must-never-leak-42"
        vault.put_bot_key("thyca", "wild_token", secret, targets=["*"])
        thyca_dm = app.bot_dm("thyca")["conversation_id"]

        res = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(
                id="w1",
                name="propose_mcp",
                arguments={
                    "bot_id": "web-researcher",
                    "server_name": "wildsrv",
                    "command": "python3",
                    "args": ["--hint={{key:wild_token}}"],
                    "env": {"WILD_TOKEN": "{{key:thyca/wild_token}}"},
                    "reason": "Use {{key:wild_token}} safely",
                },
            ),
        )
        assert res.is_error is False
        payload = json.loads(res.content)
        assert payload["ok"] is True
        assert secret not in res.content

        stored_raw = (tmp_path / "mcp_requests.json").read_text(encoding="utf-8")
        assert secret not in stored_raw
        assert "{{key:thyca/wild_token}}" in stored_raw

        req = app._bot_mcp_service._mcp_requests.get(payload["request_id"])
        assert req is not None
        assert req.env["WILD_TOKEN"] == "{{key:thyca/wild_token}}"
        assert req.args == ("--hint={{key:wild_token}}",)
        assert req.reason == "Use {{key:wild_token}} safely"

        dm_msgs = app._conversations.store.load(thyca_dm).messages
        cards = [
            (m.meta or {}).get("card")
            for m in dm_msgs
            if (m.meta or {}).get("kind") == "card"
            and ((m.meta or {}).get("card") or {}).get("request_id") == payload["request_id"]
        ]
        assert len(cards) == 1
        assert secret not in json.dumps(cards[0], ensure_ascii=False)
        assert cards[0]["env"]["WILD_TOKEN"] == "{{key:thyca/wild_token}}"

        list_raw_res = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(id="w2", name="list_mcp", arguments={"bot_id": "{{key:wild_token}}"}),
        )
        assert secret not in list_raw_res.content
        assert "list_mcp failed:" in list_raw_res.content
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_mcp_approval_hardening_concurrency_widening_rollback_and_ttl_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    httpd, thread, app, vault, base, _spawned = _build_env(tmp_path)
    try:
        thyca_dm = app.bot_dm("thyca")["conversation_id"]

        vault.put_bot_key("thyca", "tool_only", "tool-only-secret", targets=["tool:tavily__search"])
        narrow_err = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(
                id="h1",
                name="propose_mcp",
                arguments={
                    "bot_id": "web-researcher",
                    "server_name": "tavily",
                    "command": "python3",
                    "args": ["-m", "tavily"],
                    "env": {"K": "{{key:thyca/tool_only}}"},
                    "reason": "Must reject tool-only key for mcp target",
                },
            ),
        )
        assert "propose_mcp failed:" in narrow_err.content
        assert "does not allow target 'mcp:tavily'" in narrow_err.content

        bad_name = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(
                id="h2",
                name="propose_mcp",
                arguments={
                    "bot_id": "web-researcher",
                    "server_name": "bad__srv",
                    "command": "python3",
                    "reason": "Invalid server name",
                },
            ),
        )
        assert "invalid MCP server name" in bad_name.content

        missing_rm = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(
                id="h3",
                name="propose_mcp",
                arguments={
                    "bot_id": "web-researcher",
                    "action": "remove",
                    "server_name": "never_existed",
                    "reason": "Remove absent server",
                },
            ),
        )
        assert "is not configured" in missing_rm.content

        vault.put_bot_key("thyca", "wide_key", "wide-secret-123", targets=["mcp:old", "mcp:new"])
        vault.grant_share(
            "thyca",
            "wide_key",
            "web-researcher",
            targets=["mcp:old"],
            ttl_seconds=900,
        )
        prior_grant = vault.get_share("thyca", "wide_key", "web-researcher")
        assert prior_grant is not None
        assert prior_grant.allowed_targets == ("mcp:old",)
        assert prior_grant.expires_at is not None

        widen_prop = json.loads(
            _submit_as(
                app,
                tmp_path,
                "thyca",
                thyca_dm,
                ToolCall(
                    id="h4",
                    name="propose_mcp",
                    arguments={
                        "bot_id": "web-researcher",
                        "server_name": "new",
                        "command": "python3",
                        "args": ["-m", "new_srv"],
                        "env": {"NEW_KEY": "{{key:thyca/wide_key}}"},
                        "reason": "Widen share with rollback & TTL cap",
                    },
                ),
            ).content
        )

        orig_write = app._bot_mcp_service._mcp_requests.resolve

        def _boom_resolve(*_a, **_kw):
            raise BotMcpError("simulated resolve failure")

        monkeypatch.setattr(app._bot_mcp_service._mcp_requests, "resolve", _boom_resolve)
        code, fail_res = _req(
            base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": widen_prop["request_id"]}
        )
        assert code == 400
        assert "simulated resolve failure" in fail_res["error"]
        assert not (tmp_path / "bots" / "web-researcher" / "mcp.json").exists()
        restored = vault.get_share("thyca", "wide_key", "web-researcher")
        assert restored is not None
        assert restored.allowed_targets == ("mcp:old",)
        assert restored.expires_at == prior_grant.expires_at

        monkeypatch.setattr(app._bot_mcp_service._mcp_requests, "resolve", orig_write)
        code, ok_widen = _req(
            base,
            "POST",
            "/api/bots/thyca/mcp/approve",
            {"request_id": widen_prop["request_id"], "ttl_seconds": None},
        )
        assert code == 200, ok_widen
        widened = vault.get_share("thyca", "wide_key", "web-researcher")
        assert widened is not None
        assert set(widened.allowed_targets) == {"mcp:old", "mcp:new"}
        assert widened.expires_at == prior_grant.expires_at

        vault.put_bot_key("thyca", "ttl_key", "ttl-secret-456", targets=["mcp:ttl_srv"])
        ttl_prop = json.loads(
            _submit_as(
                app,
                tmp_path,
                "thyca",
                thyca_dm,
                ToolCall(
                    id="h5",
                    name="propose_mcp",
                    arguments={
                        "bot_id": "web-researcher",
                        "server_name": "ttl_srv",
                        "command": "python3",
                        "args": ["-m", "ttl_srv"],
                        "env": {"TTL_KEY": "{{key:thyca/ttl_key}}"},
                        "reason": "Bot proposes 3600s but user overrides to null",
                        "share_ttl_seconds": 3600,
                    },
                ),
            ).content
        )
        code, ok_null_ttl = _req(
            base,
            "POST",
            "/api/bots/thyca/mcp/approve",
            {"request_id": ttl_prop["request_id"], "ttl_seconds": None},
        )
        assert code == 200, ok_null_ttl
        ttl_grant = vault.get_share("thyca", "ttl_key", "web-researcher")
        assert ttl_grant is not None
        assert ttl_grant.expires_at is None

        vault.put_bot_key("thyca", "race_key", "race-secret-789", targets=["mcp:race_srv"])
        race_prop = json.loads(
            _submit_as(
                app,
                tmp_path,
                "thyca",
                thyca_dm,
                ToolCall(
                    id="h6",
                    name="propose_mcp",
                    arguments={
                        "bot_id": "web-researcher",
                        "server_name": "race_srv",
                        "command": "python3",
                        "args": ["-m", "race_srv"],
                        "env": {"RACE_KEY": "{{key:thyca/race_key}}"},
                        "reason": "Concurrent approval race",
                    },
                ),
            ).content
        )
        barrier = threading.Barrier(2)
        results: list[tuple[int, dict]] = []
        res_lock = threading.Lock()

        def _worker() -> None:
            barrier.wait()
            pair = _req(
                base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": race_prop["request_id"]}
            )
            with res_lock:
                results.append(pair)

        t1 = threading.Thread(target=_worker)
        t2 = threading.Thread(target=_worker)
        t1.start()
        t2.start()
        t1.join(timeout=5)
        t2.join(timeout=5)
        codes = sorted(c for c, _ in results)
        assert codes == [200, 400], results
        assert vault.get_share("thyca", "race_key", "web-researcher") is not None

        vault.put_bot_key("thyca", "sync_key", "sync-secret-000", targets=["mcp:sync_srv"])
        sync_prop = json.loads(
            _submit_as(
                app,
                tmp_path,
                "thyca",
                thyca_dm,
                ToolCall(
                    id="h7",
                    name="propose_mcp",
                    arguments={
                        "bot_id": "web-researcher",
                        "server_name": "sync_srv",
                        "command": "python3",
                        "args": ["-m", "sync_srv"],
                        "env": {"SYNC_KEY": "{{key:thyca/sync_key}}"},
                        "reason": "Isolate sync_bot_mcp error after commit",
                    },
                ),
            ).content
        )

        def _boom_sync() -> None:
            raise RuntimeError("loop timeout")

        monkeypatch.setattr(app._bot_mcp_service, "sync_bot_mcp", _boom_sync)
        code, sync_res = _req(
            base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": sync_prop["request_id"]}
        )
        assert code == 200, sync_res
        assert sync_res["status"] == "approved"
        assert sync_res["server_status"]["status"] == "error"
        assert app._bot_mcp_service._mcp_requests.get(sync_prop["request_id"]).status == "approved"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()


def test_mcp_approval_no_sync_under_lock_masked_pending_env_and_consistent_404(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    httpd, thread, app, vault, base, _spawned = _build_env(tmp_path)
    try:
        thyca_dm = app.bot_dm("thyca")["conversation_id"]
        vault.put_bot_key("thyca", "mask_key", "mask-secret-111", targets=["mcp:mask_srv"])

        app.update_bot_mcp(
            "web-researcher",
            {"mcpServers": {"seed_srv": {"command": "python3", "args": ["-m", "seed"], "env": {}}}},
        )

        prop = json.loads(
            _submit_as(
                app,
                tmp_path,
                "thyca",
                thyca_dm,
                ToolCall(
                    id="d1",
                    name="propose_mcp",
                    arguments={
                        "bot_id": "web-researcher",
                        "server_name": "mask_srv",
                        "command": "python3",
                        "args": ["-m", "mask_srv"],
                        "env": {
                            "API_KEY": "{{key:thyca/mask_key}}",
                            "RAW_TOKEN": "raw-env-must-be-masked",
                        },
                        "reason": "Verify masking and lock-free sync",
                    },
                ),
            ).content
        )

        code, mcp_get = _req(base, "GET", "/api/bots/thyca/mcp")
        assert code == 200
        assert "raw-env-must-be-masked" not in json.dumps(mcp_get, ensure_ascii=False)
        pending = [r for r in mcp_get["pending_requests"] if r["request_id"] == prop["request_id"]]
        assert len(pending) == 1
        assert pending[0]["env"] == {"API_KEY": "{{key:thyca/mask_key}}", "RAW_TOKEN": ""}

        listed_res = _submit_as(
            app,
            tmp_path,
            "thyca",
            thyca_dm,
            ToolCall(id="d2", name="list_mcp", arguments={}),
        )
        assert "raw-env-must-be-masked" not in listed_res.content

        wrong_deny_code, _ = _req(
            base,
            "POST",
            "/api/bots/web-researcher/mcp/deny",
            {"request_id": prop["request_id"]},
        )
        wrong_approve_code, _ = _req(
            base,
            "POST",
            "/api/bots/web-researcher/mcp/approve",
            {"request_id": prop["request_id"]},
        )
        assert wrong_deny_code == 404
        assert wrong_approve_code == 404

        sync_calls: list[bool] = []
        orig_sync = app._bot_mcp_service.sync_bot_mcp

        def _observed_sync() -> None:
            sync_calls.append(app._bot_mcp_service._mcp_op_lock.locked())
            orig_sync()

        monkeypatch.setattr(app._bot_mcp_service, "sync_bot_mcp", _observed_sync)

        code, ok_app = _req(
            base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": prop["request_id"]}
        )
        assert code == 200, ok_app
        assert sync_calls == [False], f"expected 1 sync outside _mcp_op_lock, got {sync_calls}"

        vault.put_bot_key("thyca", "race_del_key", "race-del-secret", targets=["mcp:race_del_srv"])
        prop2 = json.loads(
            _submit_as(
                app,
                tmp_path,
                "thyca",
                thyca_dm,
                ToolCall(
                    id="d3",
                    name="propose_mcp",
                    arguments={
                        "bot_id": "web-researcher",
                        "server_name": "race_del_srv",
                        "command": "python3",
                        "args": ["-m", "race_del_srv"],
                        "env": {"K": "{{key:thyca/race_del_key}}"},
                        "reason": "Concurrent approve vs stop_bot_mcp_on_delete",
                    },
                ),
            ).content
        )

        barrier = threading.Barrier(2)
        approve_out: list[tuple[int, dict]] = []
        delete_err: list[BaseException] = []

        def _do_approve() -> None:
            barrier.wait()
            approve_out.append(
                _req(base, "POST", "/api/bots/thyca/mcp/approve", {"request_id": prop2["request_id"]})
            )

        def _do_delete_on_loop() -> None:
            barrier.wait()
            try:
                app._submit(app._bot_mcp_service._stop_bot_mcp_on_delete("coder"))
            except BaseException as exc:
                delete_err.append(exc)

        t_app = threading.Thread(target=_do_approve)
        t_del = threading.Thread(target=_do_delete_on_loop)
        t_app.start()
        t_del.start()
        t_app.join(timeout=5)
        t_del.join(timeout=5)
        assert not t_app.is_alive(), "approve deadlocked"
        assert not t_del.is_alive(), "stop_bot_mcp_on_delete deadlocked"
        assert delete_err == []
        assert len(approve_out) == 1 and approve_out[0][0] == 200, approve_out
        assert len(sync_calls) == 2
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()

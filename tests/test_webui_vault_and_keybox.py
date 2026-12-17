from __future__ import annotations

import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import chromium_binary
from mcp.types import TextContent, Tool
from test_webui_setup_gate_source_e2e import _browser_e2e

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.configs import Config, McpServerCfg, ModelCfg, ProviderEntry, save
from thyca.memories.facade import MemoryFacade
from thyca.serve.server import default_webui, make_server
from thyca.vault import VaultService


class _E2EMcpProc:
    def __init__(self, label: str, cfg: McpServerCfg) -> None:
        self.label = label
        self.cfg = cfg
        self.closed = False

    async def start(self) -> list[Tool]:
        return [
            Tool(
                name="send",
                description="Send",
                inputSchema={"type": "object", "properties": {}},
            )
        ]

    async def call(self, _name: str, _args: dict):
        return SimpleNamespace(content=[TextContent(type="text", text="ok")], isError=False)

    async def aclose(self) -> None:
        self.closed = True


BROWSER_VAULT_E2E = r"""
(() => {
  window.__e2eErrors = [];
  window.addEventListener('error', e => window.__e2eErrors.push(String(e.message)));
  window.addEventListener('unhandledrejection', e => window.__e2eErrors.push(String(e.reason)));
  const wait = async (pred, label = '') => {
    const until = Date.now() + 15000;
    while (Date.now() < until) {
      if (pred()) return;
      await new Promise(r => setTimeout(r, 30));
    }
    throw new Error('timeout ' + label + ' state=' + window.ThycaRouter?.setupState() + ' page=' + window.ThycaRouter?.currentPage());
  };
  const finish = obj => {
    obj.browserErrors = window.__e2eErrors;
    document.body.dataset.sourceE2eResult = JSON.stringify(obj);
  };
  (async () => {
    try {
      await wait(() => window.ThycaRouter?.setupState() === 'vault_locked' && !document.querySelector('#vault-unlock-gate').hidden, 'vault_locked');
      const gateInitial = {
        setup: window.ThycaRouter.setupState(),
        gateVisible: !document.querySelector('#vault-unlock-gate').hidden,
        defaultHintVisible: !document.querySelector('#vault-default-hint').hidden,
        chatHidden: document.querySelector('#chat-workspace').hidden,
        providerHidden: !document.querySelector('[data-page-workspace="provider"]') || document.querySelector('[data-page-workspace="provider"]').hidden,
      };
      const passEl = document.querySelector('#vault-passphrase');
      passEl.value = 'wrong-pass';
      document.querySelector('#vault-unlock-form').requestSubmit();
      await wait(() => !document.querySelector('#vault-unlock-error').hidden, 'wrong_pass_err');
      const wrongErr = document.querySelector('#vault-unlock-error').textContent;

      passEl.value = 'thyca';
      document.querySelector('#vault-unlock-form').requestSubmit();
      await wait(() => window.ThycaRouter?.setupState() === 'ready' && document.querySelector('#vault-unlock-gate').hidden, 'unlocked_ready');
      const vaultBtnVisible = !document.querySelector('#vault-open-btn').hidden;

      await window.ThycaRouter.navigate('chat', { search: '?bot=thyca', hash: '' });
      await wait(() => !!document.querySelector('[data-mcp-approval-form]'), 'mcp_approval_form');
      const mcpForm = document.querySelector('[data-mcp-approval-form]');
      const mcpHasBundledText = document.querySelector('.card-mcp-approval')?.textContent.includes('{{key:thyca/tavily_key}}');
      mcpForm.requestSubmit();
      await wait(() => !!document.querySelector('.card-mcp-approval.is-resolved .is-ok'), 'mcp_approved');
      const mcpResolvedText = document.querySelector('.card-mcp-approval .is-ok').textContent;
      const mcpSecretLeakedInChat = document.body.innerHTML.includes('tvly-e2e-secret-777');

      await window.ThycaRouter.navigate('chat', { search: '?bot=march7th', hash: '' });
      await wait(() => !!document.querySelector('[data-key-box-form]'), 'key_box_form');
      await window.ThycaRouter.navigate('chat', { search: '?bot=thyca', hash: '' });
      await wait(() => !!document.querySelector('.card-mcp-approval.is-resolved .is-ok'), 'mcp_hydrated_after_nav');

      await window.ThycaRouter.navigate('chat', { search: '?bot=march7th', hash: '' });
      await wait(() => !!document.querySelector('[data-key-box-form]'), 'key_box_form_2');
      const kbForm = document.querySelector('[data-key-box-form]');
      const kbInput = kbForm.querySelector('[data-key-value]');
      kbInput.value = 'e2e-discord-tok-42';
      kbForm.requestSubmit();
      await wait(() => !!document.querySelector('.card-key-box.is-resolved .is-ok'), 'key_box_fulfilled');
      const secretLeakedInChat = document.body.innerHTML.includes('e2e-discord-tok-42');

      await wait(() => !!document.querySelector('[data-share-approval-form]'), 'share_form');
      document.querySelector('[data-share-approval-form]').requestSubmit();
      await wait(() => !!document.querySelector('.card-key-share.is-resolved .is-ok'), 'share_approved');

      await window.ThycaRouter.navigate('profile', { search: '?bot=march7th', hash: '' });
      await wait(() => !!document.querySelector('#bot-keys-panel'), 'profile_march');
      document.querySelector('#bot-keys-panel').open = true;
      await wait(() => document.querySelector('#bot-keys-body').textContent.includes('discord_token'), 'march_owned_key');
      const marchKeysText = document.querySelector('#bot-keys-body').textContent;
      const secretLeakedInProfile = document.body.innerHTML.includes('e2e-discord-tok-42');

      document.querySelector('#bot-mcp-panel').open = true;
      document.querySelector('#bot-add-mcp-box').open = true;
      document.querySelector('#bot-mcp-name').value = 'discord';
      document.querySelector('#bot-mcp-cmd').value = 'python3';
      document.querySelector('#bot-mcp-args').value = '-m fake_discord';
      document.querySelector('#bot-mcp-env').value = '{"DISCORD_TOKEN":"{{key:discord_token}}"}';
      document.querySelector('#bot-add-mcp-form').requestSubmit();
      await wait(() => document.querySelector('#bot-mcp-body').textContent.includes('Đang chạy'), 'mcp_live');
      const mcpText = document.querySelector('#bot-mcp-body').textContent;

      await window.ThycaRouter.navigate('profile', { search: '?bot=scout', hash: '' });
      await wait(() => document.querySelector('#bot-keys-body')?.textContent.includes('{{key:march7th/shared_api}}'), 'scout_shared_key');
      const scoutKeysText = document.querySelector('#bot-keys-body').textContent;
      const scoutHasDeleteOnShared = !!document.querySelector('.bot-key-row.is-shared [data-delete-key]');
      const mcpSecretLeakedInProfile = document.body.innerHTML.includes('tvly-e2e-secret-777');

      document.querySelector('#vault-open-btn').click();
      await wait(() => document.querySelector('#vault-dialog').open, 'vault_dialog_open');
      document.querySelector('#vault-lock-now').click();
      await wait(() => window.ThycaRouter?.setupState() === 'vault_locked' && !document.querySelector('#vault-unlock-gate').hidden, 'relocked');

      finish({
        passed: true,
        gateInitial,
        wrongErr,
        vaultBtnVisible,
        secretLeakedInChat,
        secretLeakedInProfile,
        mcpSecretLeakedInChat,
        mcpSecretLeakedInProfile,
        marchKeysText,
        mcpText,
        scoutKeysText,
        scoutHasDeleteOnShared,
        mcpHasBundledText,
        mcpResolvedText,
        finalSetup: window.ThycaRouter.setupState(),
      });
    } catch (err) {
      finish({ passed: false, error: String(err), stack: err?.stack || '' });
    }
  })();
})();
"""

BROWSER_COLD_HYDRATION_E2E = """
(() => {
  window.__e2eErrors = [];
  window.addEventListener('error', e => window.__e2eErrors.push(String(e.message || e.error)));
  window.addEventListener('unhandledrejection', e => window.__e2eErrors.push(String(e.reason)));
  const wait = async (pred, label, ms = 10000) => {
    const start = Date.now();
    while (Date.now() - start < ms) {
      if (pred()) return;
      await new Promise(r => setTimeout(r, 30));
    }
    throw new Error('timeout ' + label);
  };
  const finish = obj => {
    obj.browserErrors = window.__e2eErrors;
    document.body.dataset.sourceE2eResult = JSON.stringify(obj);
  };
  (async () => {
    try {
      await wait(() => window.ThycaRouter?.setupState() === 'ready', 'cold_ready');
      await wait(() => !!document.querySelector('.card-mcp-approval.is-resolved .is-ok'), 'cold_mcp_hydrated');
      finish({
        passed: true,
        resolvedText: document.querySelector('.card-mcp-approval .is-ok').textContent,
        hasPendingForm: !!document.querySelector('[data-mcp-approval-form]'),
        secretLeaked: document.body.innerHTML.includes('tvly-e2e-secret-777'),
      });
    } catch (err) {
      finish({ passed: false, error: String(err), stack: err?.stack || '' });
    }
  })();
})();
"""


@pytest.mark.skipif(not chromium_binary(), reason="Chromium/Chrome is required for WebUI E2E")
def test_webui_vault_gate_keybox_share_profile_and_lock_e2e(tmp_path: Path) -> None:
    spawned: list[_E2EMcpProc] = []

    def factory(label: str, cfg: McpServerCfg) -> _E2EMcpProc:
        proc = _E2EMcpProc(label, cfg)
        spawned.append(proc)
        return proc

    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock("thyca")
    cfg = Config(
        defaultProvider="local",
        defaultModel="fixture-model",
        providers={
            "local": ProviderEntry(
                api="openai_chat",
                baseUrl="http://127.0.0.1:9/v1",
                apiKey="provider-secret-e2e-key",
            )
        },
        models={"fixture-model": ModelCfg(provider="local")},
    )
    save(cfg, tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, cfg, mcp_factory=factory, vault=vault)
    app._bots.create(
        BotCard(bot_id="march7th", name="March 7th", role="Discord", description="Discord assistant")
    )
    app._bots.create(
        BotCard(bot_id="scout", name="Scout", role="Research", description="Research assistant")
    )
    vault.put_bot_key("march7th", "shared_api", "shared-secret-888", targets=["tool:web_fetch"])
    vault.put_bot_key("thyca", "tavily_key", "tvly-e2e-secret-777", targets=["mcp:tavily"])
    thyca_dm = app.bot_dm("thyca")
    mcp_req = app.propose_bot_mcp(
        proposer_bot_id="thyca",
        target_bot_id="scout",
        action="upsert",
        server_name="tavily",
        command="python3",
        args=["-m", "fake_tavily"],
        env={"TAVILY_API_KEY": "{{key:thyca/tavily_key}}"},
        reason="Attach Tavily search for Scout",
        origin_window=thyca_dm["conversation_id"],
        dm_window=thyca_dm["conversation_id"],
    )
    app.post_bot_dm_card(
        "thyca",
        {
            "type": "mcp_approval",
            "request_id": mcp_req.request_id,
            "proposer_bot_id": "thyca",
            "target_bot_id": "scout",
            "action": "upsert",
            "server_name": "tavily",
            "command": "python3",
            "args": ["-m", "fake_tavily"],
            "env": {"TAVILY_API_KEY": "{{key:thyca/tavily_key}}"},
            "bundled_shares": list(mcp_req.bundled_shares),
            "reason": mcp_req.reason,
            "title": "Gắn MCP riêng tavily cho scout?",
        },
    )
    dm = app.bot_dm("march7th")
    req = vault.create_key_request(
        bot_id="march7th",
        key_id="discord_token",
        label="Discord Bot Token",
        reason="Kết nối máy chủ Discord",
        suggested_targets=["mcp:discord"],
        origin_window=dm["conversation_id"],
        dm_window=dm["conversation_id"],
    )
    app.post_bot_dm_card(
        "march7th",
        {
            "type": "key_box",
            "request_id": req.request_id,
            "bot_id": "march7th",
            "key_id": req.key_id,
            "label": req.label,
            "reason": req.reason,
            "targets": list(req.suggested_targets),
            "title": f"Cấp chìa khóa: {req.label}",
        },
    )
    share_req = vault.create_share_request(
        owner_bot_id="march7th",
        key_id="shared_api",
        grantee_bot_id="scout",
        proposed_targets=["tool:web_fetch"],
        proposed_ttl_s=3600,
        reason="Scout cần đọc dữ liệu web",
        origin_window=dm["conversation_id"],
        dm_window=dm["conversation_id"],
    )
    app.post_bot_dm_card(
        "march7th",
        {
            "type": "key_share_approval",
            "request_id": share_req.request_id,
            "owner_bot_id": "march7th",
            "key_id": share_req.key_id,
            "grantee_bot_id": "scout",
            "targets": list(share_req.proposed_targets),
            "ttl_seconds": 3600,
            "reason": share_req.reason,
            "title": "Cho phép chia sẻ shared_api cho scout?",
        },
    )
    vault.lock(reason="startup")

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
    try:
        chrome = chromium_binary()
        assert chrome is not None
        result = _browser_e2e(
            chrome,
            f"http://127.0.0.1:{httpd.server_port}/",
            tmp_path / "chrome-vault",
            BROWSER_VAULT_E2E,
            None,
        )
        assert result.get("passed") is True, result
        assert result["browserErrors"] == []
        assert result["gateInitial"]["setup"] == "vault_locked"
        assert result["gateInitial"]["gateVisible"] is True
        assert result["gateInitial"]["defaultHintVisible"] is True
        assert result["gateInitial"]["chatHidden"] is True
        assert result["gateInitial"]["providerHidden"] is True
        assert "chưa đúng" in result["wrongErr"]
        assert result["vaultBtnVisible"] is True
        assert result["secretLeakedInChat"] is False
        assert result["secretLeakedInProfile"] is False
        assert result["mcpSecretLeakedInChat"] is False
        assert result["mcpSecretLeakedInProfile"] is False
        assert "{{key:discord_token}}" in result["marchKeysText"]
        assert "Đang chạy" in result["mcpText"]
        assert "{{key:march7th/shared_api}}" in result["scoutKeysText"]
        assert result["scoutHasDeleteOnShared"] is False
        assert result["mcpHasBundledText"] is True
        assert "1 tool" in result["mcpResolvedText"]
        assert result["finalSetup"] == "vault_locked"
        assert any(p.label == "march7th:discord" and p.closed for p in spawned)
        assert any(
            p.label == "scout:tavily"
            and p.cfg.env.get("TAVILY_API_KEY") == "tvly-e2e-secret-777"
            and p.closed
            for p in spawned
        )

        vault.unlock("thyca")
        cold = _browser_e2e(
            chrome,
            f"http://127.0.0.1:{httpd.server_port}/?bot=thyca",
            tmp_path / "chrome-vault-cold",
            BROWSER_COLD_HYDRATION_E2E,
            None,
        )
        assert cold.get("passed") is True, cold
        assert cold["browserErrors"] == []
        assert "1 tool" in cold["resolvedText"]
        assert cold["hasPendingForm"] is False
        assert cold["secretLeaked"] is False
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()

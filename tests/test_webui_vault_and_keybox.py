from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import chromium_binary
from mcp.types import TextContent, Tool
from test_webui_setup_gate_source_e2e import _browser_e2e

from thyca.app.chat_app import ChatApp
from thyca.bots.card import BotCard
from thyca.bots.mcp_config import write_bot_mcp
from thyca.configs import Config, McpServerCfg, ModelCfg, ProviderEntry, save
from thyca.core.protocol import Message
from thyca.llms.llm_base import ChatReply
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
  const strokes = async (selector, ms = 700) => {
    let count = 0;
    const watch = new MutationObserver(list => { count += list.filter(({ target }) => target.closest('svg')).length; });
    watch.observe(document.querySelector(selector), { subtree: true, childList: true, attributes: true });
    await new Promise(r => setTimeout(r, ms));
    watch.disconnect();
    return count;
  };
  (async () => {
    try {
      await wait(() => window.ThycaRouter?.setupState() === 'vault_locked' && !document.querySelector('#vault-unlock-gate').hidden, 'vault_locked');
      await wait(() => !!document.querySelector('#vault-gate-mascot svg.planet25d'), 'gate_mascot');
      const gateInitial = {
        setup: window.ThycaRouter.setupState(),
        gateVisible: !document.querySelector('#vault-unlock-gate').hidden,
        defaultHintVisible: !document.querySelector('#vault-default-hint').hidden,
        defaultHintText: (document.querySelector('#vault-default-hint')?.textContent || '').trim(),
        gateWarnBanners: document.querySelectorAll('#vault-unlock-gate .vault-banner-warn').length,
        hasLegacyWarning: !!document.querySelector('#vault-legacy-warning'),
        mascotVisible: document.querySelector('#vault-gate-mascot svg.planet25d').getBoundingClientRect().width > 100,
        chatHidden: document.querySelector('#chat-workspace').hidden,
        providerHidden: !document.querySelector('[data-page-workspace="provider"]') || document.querySelector('[data-page-workspace="provider"]').hidden,
      };
      const themeBefore = document.documentElement.dataset.theme;
      document.querySelector('#vault-gate-theme-toggle').click();
      await wait(() => document.documentElement.dataset.theme !== themeBefore, 'theme_changed');
      const themeAfterToggle = document.documentElement.dataset.theme;
      document.querySelector('#vault-gate-theme-toggle').click();
      await wait(() => document.documentElement.dataset.theme === themeBefore, 'theme_restored');
      const themeRestored = document.documentElement.dataset.theme;
      const passEl = document.querySelector('#vault-passphrase');
      const revealBtn = document.querySelector('#vault-passphrase-toggle');
      const mascot = document.querySelector('#vault-gate-mascot');
      const moods = [mascot.dataset.expression];
      for (const ch of ['t', 'h', 'y', 'c', 'a', '1']) {
        passEl.value += ch;
        passEl.dispatchEvent(new Event('input', { bubbles: true }));
        if (mascot.dataset.expression !== moods.at(-1)) moods.push(mascot.dataset.expression);
      }
      passEl.value = '';
      passEl.dispatchEvent(new Event('input', { bubbles: true }));
      revealBtn.click();
      const revealedType = passEl.type;
      revealBtn.click();
      const maskedType = passEl.type;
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
      const mcpPendingHasHeaderBadge = !!document.querySelector('.card-mcp-approval .key-handle-badge');
      mcpForm.requestSubmit();
      await wait(() => !!document.querySelector('.card-mcp-approval.is-resolved .is-ok'), 'mcp_approved');
      const mcpResolvedText = document.querySelector('.card-mcp-approval .is-ok').textContent;
      const mcpResolvedCardText = document.querySelector('.card-mcp-approval.is-resolved')?.textContent || '';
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
      const keyBoxResolvedText = document.querySelector('.card-key-box.is-resolved')?.textContent || '';
      const secretLeakedInChat = document.body.innerHTML.includes('e2e-discord-tok-42');

      await wait(() => !!document.querySelector('[data-share-approval-form]'), 'share_form');
      document.querySelector('[data-share-approval-form]').requestSubmit();
      await wait(() => !!document.querySelector('.card-key-share.is-resolved .is-ok'), 'share_approved');
      const shareResolvedCardText = document.querySelector('.card-key-share.is-resolved')?.textContent || '';

      await window.ThycaRouter.navigate('chat', { search: '?bot=march7th', hash: '' });
      await wait(() => !!document.querySelector('#chat-workspace:not([hidden])'), 'chat_before_mcp_add');
      const mcpAddRes = await fetch('/api/bots/march7th/mcp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mcpServers: {
            discord: {
              command: 'python3',
              args: ['-m', 'fake_discord'],
              env: { DISCORD_TOKEN: '{{key:discord_token}}' },
            },
          },
        }),
      });
      if (!mcpAddRes.ok) throw new Error('mcp API add failed: ' + mcpAddRes.status + ' ' + await mcpAddRes.text());

      await window.ThycaRouter.navigate('profile', { search: '?bot=march7th', hash: '' });
      await wait(() => !!document.querySelector('#bot-access') && !document.querySelector('#bot-access').hidden, 'profile_march');
      document.querySelector('#bot-access').open = true;
      await wait(() => document.querySelector('#bot-access-body').textContent.includes('discord_token'), 'march_owned_key');
      await wait(() => document.querySelector('#bot-access-body').textContent.includes('Đang chạy'), 'mcp_live');
      const marchKeysText = document.querySelector('#bot-access-body').textContent;
      const mcpText = document.querySelector('#bot-access-body').textContent;
      const profileHasSecretForm = !!document.querySelector('#bot-key-val, #bot-add-key-form, #bot-add-mcp-form, #bot-access input, #bot-access textarea');
      const secretLeakedInProfile = document.body.innerHTML.includes('e2e-discord-tok-42');

      await window.ThycaRouter.navigate('profile', { search: '?bot=scout', hash: '' });
      await wait(() => document.querySelector('#bot-access-body')?.textContent.includes('{{key:march7th/shared_api}}'), 'scout_shared_key');
      const scoutKeysText = document.querySelector('#bot-access-body').textContent;
      const scoutKeyRows = [...document.querySelectorAll('#bot-access-body .bot-key-row')].filter(r => !r.querySelector('[data-delete-mcp]')).length;
      const scoutHasDeleteOnShared = !!document.querySelector('#bot-access-body [data-delete-key]');
      const mcpSecretLeakedInProfile = document.body.innerHTML.includes('tvly-e2e-secret-777');

      window.ThycaShell.playScene('flare');
      const strokesInScene = await strokes('#dock');
      document.querySelector('#vault-open-btn').click();
      await wait(() => document.querySelector('#vault-dialog').open, 'vault_dialog_open');
      document.querySelector('#vault-lock-now').click();
      await wait(() => window.ThycaRouter?.setupState() === 'vault_locked' && !document.querySelector('#vault-unlock-gate').hidden, 'relocked');
      await new Promise(r => setTimeout(r, 200));
      window.ThycaShell.playScene('flare');
      let drawn = await strokes('#app');
      for (let again = 0; drawn && again < 4; again += 1) drawn = await strokes('#app');
      const behindGate = { cats: document.querySelectorAll('#dock svg.planet25d').length, strokes: drawn, mascot: await strokes('#vault-gate-mascot') };

      finish({
        passed: true,
        gateInitial,
        moods,
        strokesInScene,
        behindGate,
        themeToggle: { before: themeBefore, after: themeAfterToggle, restored: themeRestored },
        revealToggle: { revealedType, maskedType },
        wrongErr,
        vaultBtnVisible,
        secretLeakedInChat,
        secretLeakedInProfile,
        mcpSecretLeakedInChat,
        mcpSecretLeakedInProfile,
        marchKeysText,
        mcpText,
        profileHasSecretForm,
        scoutKeysText,
        scoutKeyRows,
        scoutHasDeleteOnShared,
        mcpHasBundledText,
        mcpPendingHasHeaderBadge,
        mcpResolvedText,
        mcpResolvedCardText,
        keyBoxResolvedText,
        shareResolvedCardText,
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
        assert "thyca" in result["gateInitial"]["defaultHintText"]
        assert result["gateInitial"]["gateWarnBanners"] == 0
        assert result["gateInitial"]["hasLegacyWarning"] is False
        assert result["moods"] == ["idle", "offline"]
        assert result["strokesInScene"] > 0
        assert result["behindGate"]["cats"] == 3 and result["behindGate"]["strokes"] == 0
        assert result["behindGate"]["mascot"] > 0
        assert result["gateInitial"]["mascotVisible"] is True
        assert result["gateInitial"]["chatHidden"] is True
        assert result["gateInitial"]["providerHidden"] is True
        assert result["themeToggle"]["before"] != result["themeToggle"]["after"]
        assert result["themeToggle"]["restored"] == result["themeToggle"]["before"]
        assert result["revealToggle"] == {"revealedType": "text", "maskedType": "password"}
        assert "chưa đúng" in result["wrongErr"]
        assert result["vaultBtnVisible"] is True
        assert result["secretLeakedInChat"] is False
        assert result["secretLeakedInProfile"] is False
        assert result["mcpSecretLeakedInChat"] is False
        assert result["mcpSecretLeakedInProfile"] is False
        assert "{{key:discord_token}}" in result["marchKeysText"]
        assert "Đang chạy" in result["mcpText"]
        assert "{{key:march7th/shared_api}}" in result["scoutKeysText"]
        assert "{{key:thyca/tavily_key}}" in result["scoutKeysText"] and result["scoutKeyRows"] == 2
        assert result["profileHasSecretForm"] is False
        assert result["scoutHasDeleteOnShared"] is False
        assert result["mcpHasBundledText"] is True
        assert result["mcpPendingHasHeaderBadge"] is False
        assert "1 tool" in result["mcpResolvedText"]
        assert "mcp:tavily" not in result["mcpResolvedCardText"]
        assert "{{key:thyca/tavily_key}}" not in result["mcpResolvedCardText"]
        assert "Đã lưu chìa khóa" in result["keyBoxResolvedText"]
        assert "{{key:discord_token}}" not in result["keyBoxResolvedText"]
        assert "Đã chia sẻ" in result["shareResolvedCardText"]
        assert "{{key:march7th/shared_api}}" not in result["shareResolvedCardText"]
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


class _WakeRecordingLLM:
    def __init__(self, delay_s: float = 0.05) -> None:
        self.delay_s = delay_s
        self.user_prompts: list[str] = []

    async def chat(self, messages: list[Message], tools: list | None = None) -> ChatReply:
        await asyncio.sleep(self.delay_s)
        last_user = ""
        for msg in reversed(messages):
            if msg.role == "user" and isinstance(msg.content, str):
                last_user = msg.content
                break
        self.user_prompts.append(last_user)
        return ChatReply(content=f"WAKE_ACK:{len(self.user_prompts)}:{last_user}", tool_calls=[])


BROWSER_TOOL_AUTO_WAKE_E2E = r"""
(() => {
  window.__e2eErrors = [];
  window.addEventListener('error', e => window.__e2eErrors.push(String(e.message || e.error)));
  window.addEventListener('unhandledrejection', e => window.__e2eErrors.push(String(e.reason)));
  const wait = async (pred, label, ms = 15000) => {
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
  const ackTexts = () => [...document.querySelectorAll('#message-list .message-assistant .live-copy')]
    .map(el => el.textContent.trim())
    .filter(t => t.startsWith('WAKE_ACK:'));
  (async () => {
    try {
      await wait(() => window.ThycaRouter?.setupState() === 'ready', 'wake_ready');
      await window.ThycaRouter.navigate('chat', { search: '?bot=thyca', hash: '' });
      await wait(() => document.querySelectorAll('[data-mcp-approval-form]').length === 2, 'two_mcp_forms');

      const removeForm = document.querySelector('[data-mcp-approval-form]');
      removeForm.requestSubmit();
      await wait(() => !!document.querySelector('.card-mcp-approval.is-resolved .is-ok'), 'mcp_removed');
      const removeCardText = document.querySelector('.card-mcp-approval.is-resolved .is-ok')?.textContent || '';
      document.querySelector('[data-mcp-approval-form] [data-mcp-deny]').click();
      await wait(() => !!document.querySelector('.card-mcp-approval.is-resolved .is-denied'), 'mcp_denied');
      await wait(() => ackTexts().length >= 2, 'thyca_woke_twice');
      const thycaAcks = ackTexts();

      await window.ThycaRouter.navigate('chat', { search: '?bot=march7th', hash: '' });
      await wait(() => document.querySelectorAll('[data-key-box-form]').length === 2, 'two_key_boxes');
      const kbFulfillForm = document.querySelector('[data-key-box-form]');
      kbFulfillForm.querySelector('[data-key-value]').value = 'super-secret-wake-tok-999';
      kbFulfillForm.requestSubmit();
      await wait(() => !!document.querySelector('.card-key-box.is-resolved .is-ok'), 'kb_fulfilled');
      await wait(() => ackTexts().length >= 1, 'march_woke_fulfill');

      document.querySelector('[data-key-box-form] [data-key-deny]').click();
      await wait(() => !!document.querySelector('.card-key-box.is-resolved .is-denied'), 'kb_denied');
      await wait(() => ackTexts().length >= 2, 'march_woke_deny');

      document.querySelector('[data-share-approval-form]').requestSubmit();
      await wait(() => !!document.querySelector('.card-key-share.is-resolved .is-ok'), 'share_approved_wake');
      await wait(() => ackTexts().length >= 3, 'march_woke_share');

      const marchAcks = ackTexts();
      const secretLeaked = document.body.innerHTML.includes('super-secret-wake-tok-999');
      finish({
        passed: true,
        removeCardText,
        thycaAcks,
        marchAcks,
        secretLeaked,
      });
    } catch (err) {
      finish({ passed: false, error: String(err), stack: err?.stack || '' });
    }
  })();
})();
"""


@pytest.mark.skipif(not chromium_binary(), reason="Chromium/Chrome is required for WebUI E2E")
def test_webui_tool_card_actions_auto_wake_bot_e2e(tmp_path: Path) -> None:
    llm = _WakeRecordingLLM(delay_s=0.18)
    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock("thyca")
    cfg = Config(
        defaultProvider="local",
        defaultModel="fixture-model",
        providers={
            "local": ProviderEntry(
                api="openai_chat",
                baseUrl="http://127.0.0.1:9/v1",
                apiKey="wake-test-key",
            )
        },
        models={"fixture-model": ModelCfg(provider="local")},
    )
    save(cfg, tmp_path / "config.json", vault=vault)
    app = ChatApp(
        tmp_path,
        cfg,
        connect=llm,
        mcp_factory=lambda label, c: _E2EMcpProc(label, c),
        vault=vault,
    )
    app._bots.create(
        BotCard(bot_id="march7th", name="March 7th", role="Discord", description="Discord assistant")
    )
    app._bots.create(
        BotCard(bot_id="scout", name="Scout", role="Research", description="Research assistant")
    )
    vault.put_bot_key("march7th", "shared_api", "shared-secret-wake-777", targets=["tool:web_fetch"])
    write_bot_mcp(
        tmp_path,
        "march7th",
        {"thyca-discord": McpServerCfg(command="python3", args=["-m", "fake_discord"])},
    )
    thyca_dm = app.bot_dm("thyca")
    rm_req = app.propose_bot_mcp(
        proposer_bot_id="thyca",
        target_bot_id="march7th",
        action="remove",
        server_name="thyca-discord",
        reason="Xóa entry trùng trên march7th",
        origin_window=thyca_dm["conversation_id"],
        dm_window=thyca_dm["conversation_id"],
    )
    app.post_bot_dm_card(
        "thyca",
        {
            "type": "mcp_approval",
            "request_id": rm_req.request_id,
            "proposer_bot_id": "thyca",
            "target_bot_id": "march7th",
            "action": "remove",
            "server_name": "thyca-discord",
            "bundled_shares": [],
            "reason": rm_req.reason,
            "title": "Gỡ MCP riêng thyca-discord khỏi march7th?",
        },
    )
    add_req = app.propose_bot_mcp(
        proposer_bot_id="thyca",
        target_bot_id="scout",
        action="upsert",
        server_name="extra-mcp",
        command="python3",
        args=["-m", "fake_extra"],
        env={},
        reason="Thêm MCP thử nghiệm",
        origin_window=thyca_dm["conversation_id"],
        dm_window=thyca_dm["conversation_id"],
    )
    app.post_bot_dm_card(
        "thyca",
        {
            "type": "mcp_approval",
            "request_id": add_req.request_id,
            "proposer_bot_id": "thyca",
            "target_bot_id": "scout",
            "action": "upsert",
            "server_name": "extra-mcp",
            "command": "python3",
            "args": ["-m", "fake_extra"],
            "env": {},
            "bundled_shares": [],
            "reason": add_req.reason,
            "title": "Gắn MCP riêng extra-mcp cho scout?",
        },
    )

    dm = app.bot_dm("march7th")
    kb_ok = vault.create_key_request(
        bot_id="march7th",
        key_id="discord_token",
        label="Discord Bot Token",
        reason="Kết nối Discord",
        suggested_targets=["mcp:discord"],
        origin_window=dm["conversation_id"],
        dm_window=dm["conversation_id"],
    )
    app.post_bot_dm_card(
        "march7th",
        {
            "type": "key_box",
            "request_id": kb_ok.request_id,
            "bot_id": "march7th",
            "key_id": kb_ok.key_id,
            "label": kb_ok.label,
            "reason": kb_ok.reason,
            "targets": list(kb_ok.suggested_targets),
            "title": f"Cấp chìa khóa: {kb_ok.label}",
        },
    )
    kb_deny = vault.create_key_request(
        bot_id="march7th",
        key_id="optional_token",
        label="Optional Token",
        reason="Tùy chọn",
        suggested_targets=["tool:web_fetch"],
        origin_window=dm["conversation_id"],
        dm_window=dm["conversation_id"],
    )
    app.post_bot_dm_card(
        "march7th",
        {
            "type": "key_box",
            "request_id": kb_deny.request_id,
            "bot_id": "march7th",
            "key_id": kb_deny.key_id,
            "label": kb_deny.label,
            "reason": kb_deny.reason,
            "targets": list(kb_deny.suggested_targets),
            "title": f"Cấp chìa khóa: {kb_deny.label}",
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
            tmp_path / "chrome-wake",
            BROWSER_TOOL_AUTO_WAKE_E2E,
            None,
        )
        assert result.get("passed") is True, result
        assert result["browserErrors"] == []
        assert "Đã gỡ MCP" in result["removeCardText"]
        assert result["secretLeaked"] is False
        assert any("thyca-discord" in t and "Đã gỡ MCP" in t for t in result["thycaAcks"])
        assert any("extra-mcp" in t and "từ chối" in t for t in result["thycaAcks"])
        assert any("Discord Bot Token" in t and "Đã lưu chìa khóa" in t for t in result["marchAcks"])
        assert any("Optional Token" in t and "từ chối" in t for t in result["marchAcks"])
        assert any("shared_api" in t and "Scout" in t for t in result["marchAcks"])
        assert all("super-secret-wake-tok-999" not in p for p in llm.user_prompts)
        assert all("shared-secret-wake-777" not in p for p in llm.user_prompts)
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
        app.shutdown()

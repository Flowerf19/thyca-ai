const ProfileAccess = page => {
  const { $, state } = page;

const botVault = { bot: '', keys: null, mcp: null, rules: null, seq: 0, loading: false, error: '', rulesError: '', open: false };

function mcpStatusLabel(st) {
  if (!st) return { text: 'Chưa khởi động', cls: '' };
  if (st.live) return { text: `Đang chạy (${st.toolCount || 0} tool)`, cls: 'is-ok' };
  if (st.status === 'vault_locked') return { text: 'Chờ mở khóa két', cls: 'is-warn' };
  if (st.status === 'key_missing' || st.status === 'key_denied' || st.status === 'key_expired') return { text: 'Chờ chìa khóa', cls: 'is-warn' };
  return { text: st.status || 'Lỗi', cls: 'is-danger' };
}

const tagRow = targets => `<div class="inline-row">${(targets || []).map(t => `<span class="tag">${escapeHTML(t)}</span>`).join('')}</div>`;
function ownedKeyRow(item) {
  const keyId = escapeHTML(item.key_id), grants = (item.grants || []).map(g => `<li><span>Chia sẻ cho <strong>${escapeHTML(g.grantee_bot_id)}</strong> · <code>${escapeHTML((g.targets || []).join(', '))}</code></span><button type="button" class="quiet-button" data-revoke-grant data-key-id="${keyId}" data-grantee-id="${escapeHTML(g.grantee_bot_id)}">Thu hồi</button></li>`).join('');
  return `<article class="bot-key-row">
    <div class="bot-key-top">
      <div class="inline-row"><strong>${escapeHTML(item.label || item.key_id)}</strong><code>${escapeHTML(item.handle)}</code><span class="tag">${item.storage === 'ram' ? 'Chỉ RAM' : 'Két mã hóa'}</span>${item.expires_at ? `<span class="tag">Hết hạn: ${escapeHTML(item.expires_at.slice(0, 16).replace('T', ' '))}</span>` : ''}</div>
      <button type="button" class="quiet-button is-danger" data-delete-key="${keyId}">Xóa</button>
    </div>
    ${tagRow(item.targets)}
    ${grants ? `<ul class="bot-grant-list">${grants}</ul>` : ''}
  </article>`;
}
function sharedKeyRow(item) {
  return `<article class="bot-key-row">
    <div class="inline-row"><strong>${escapeHTML(item.label || item.key_id)}</strong><code>${escapeHTML(item.handle)}</code><span class="tag">Của ${escapeHTML(item.owner_bot_id)}</span><span class="tag">Chỉ được dùng</span></div>
    ${tagRow(item.targets)}
  </article>`;
}
function mcpRow(name, cfg, status) {
  const st = mcpStatusLabel(status), env = Object.entries(cfg.env || {}).map(([k, v]) => `<code>${escapeHTML(k)}=${escapeHTML(v || '(ẩn)')}</code>`).join(' ');
  return `<article class="bot-key-row">
    <div class="bot-key-top">
      <div class="inline-row"><strong>${escapeHTML(name)}</strong><span class="tag ${st.cls}">${escapeHTML(st.text)}</span></div>
      <button type="button" class="quiet-button is-danger" data-delete-mcp="${escapeHTML(name)}">Xóa</button>
    </div>
    <div class="bot-mcp-cmd"><code>${escapeHTML([cfg.command, ...(cfg.args || [])].filter(Boolean).join(' '))}</code></div>
    ${env ? `<div class="bot-mcp-env">${env}</div>` : ''}
  </article>`;
}
function ruleRow(rule, index) {
  return `<article class="bot-key-row">
    <div class="bot-key-top">
      <div class="bot-mcp-cmd"><code class="exact-text">${exactHTML(rule.command || '')}</code></div>
      <button type="button" class="quiet-button is-danger" data-delete-rule="${index}">Xóa</button>
    </div>
    <div class="bot-mcp-env">Thư mục: <code class="exact-text">${exactHTML(rule.cwd || '')}</code></div>
  </article>`;
}
/** The bot asks for keys and proposes MCP servers in its own chat. The profile only shows what it holds, to look at or take back, so a bot with nothing shows nothing. */
function renderBotAccess() {
  const panel = $('#bot-access'), { keys, mcp, rules, error, rulesError } = botVault;
  if (!panel) return;
  const owned = keys?.owned || [], shared = keys?.shared || [], servers = Object.entries(mcp?.mcpServers || {});
  const ruleList = Array.isArray(rules) ? rules : [];
  const part = (title, rows) => (rows.length ? `<section class="bot-keyring"><p class="page-muted">${title}</p>${rows.join('')}</section>` : '');
  const rulesPart = rulesError
    ? `<section class="bot-keyring"><p class="page-muted">Lệnh luôn cho phép</p><p class="page-muted">${escapeHTML(rulesError)}</p></section>`
    : part('Lệnh luôn cho phép', ruleList.map(ruleRow));
  const count = [[owned.length + shared.length, 'khóa'], [servers.length, 'MCP'], [ruleList.length, 'lệnh']].filter(([n]) => n).map(([n, what]) => `${n} ${what}`).join(' · ');
  panel.hidden = !count && !error && !rulesError;
  $('#bot-access-count').textContent = count;
  $('#bot-access-body').innerHTML = `${error ? `<p class="page-muted">${escapeHTML(error)}</p>` : ''}${part('Khóa của bot', owned.map(ownedKeyRow))}${part('Khóa được chia sẻ', shared.map(sharedKeyRow))}${part('MCP riêng', servers.map(([name, cfg]) => mcpRow(name, cfg || {}, mcp.statuses?.[name])))}${rulesPart}`;
}

async function loadBotSecurity(botId) {
  const seq = ++botVault.seq;
  botVault.bot = botId;
  botVault.loading = true;
  botVault.error = '';
  botVault.rulesError = '';
  const [keysRes, mcpRes, rulesRes] = await Promise.allSettled([
    getJson(`/api/bots/${encodeURIComponent(botId)}/keys`),
    getJson(`/api/bots/${encodeURIComponent(botId)}/mcp`),
    getJson(`/api/bots/${encodeURIComponent(botId)}/commands/rules`),
  ]);
  if (seq !== botVault.seq || state.tab !== botId) return;
  botVault.loading = false;
  botVault.keys = keysRes.status === 'fulfilled' ? keysRes.value : null;
  botVault.mcp = mcpRes.status === 'fulfilled' ? mcpRes.value : null;
  botVault.rules = rulesRes.status === 'fulfilled' ? (rulesRes.value?.rules || []) : null;
  const failed = [keysRes, mcpRes].find(res => res.status === 'rejected');
  if (failed) botVault.error = `Không tải được đủ khóa và MCP: ${failed.reason?.message || 'máy chủ bận'}`;
  if (rulesRes.status === 'rejected') botVault.rulesError = `Không tải được lệnh luôn cho phép: ${rulesRes.reason?.message || 'máy chủ bận'}`;
  renderBotAccess();
}

  async function handleClick(e) {
  const revokeBtn = e.target.closest('[data-revoke-grant]');
  if (revokeBtn && state.tab) {
    const keyId = revokeBtn.dataset.keyId;
    const grantee = revokeBtn.dataset.granteeId;
    revokeBtn.disabled = true;
    try {
      await removeJson(`/api/bots/${encodeURIComponent(state.tab)}/keys/${encodeURIComponent(keyId)}/grants/${encodeURIComponent(grantee)}`);
      toast(`Đã thu hồi quyền dùng ${keyId} của ${grantee}.`);
      await loadBotSecurity(state.tab);
    } catch (err) {
      revokeBtn.disabled = false;
      toast(err?.message || 'Thu hồi thất bại.');
    }
    return;
  }
  const delKeyBtn = e.target.closest('[data-delete-key]');
  if (delKeyBtn && state.tab) {
    const keyId = delKeyBtn.dataset.deleteKey;
    if (!window.confirm(`Xóa chìa khóa “${keyId}” của ${state.tab}? Mọi lượt chia sẻ liên quan cũng sẽ bị thu hồi.`)) return;
    delKeyBtn.disabled = true;
    try {
      await removeJson(`/api/bots/${encodeURIComponent(state.tab)}/keys/${encodeURIComponent(keyId)}`);
      toast(`Đã xóa chìa khóa ${keyId}.`);
      await loadBotSecurity(state.tab);
    } catch (err) {
      delKeyBtn.disabled = false;
      toast(err?.message || 'Xóa chìa khóa thất bại.');
    }
    return;
  }
  const delMcpBtn = e.target.closest('[data-delete-mcp]');
  if (delMcpBtn && state.tab) {
    const name = delMcpBtn.dataset.deleteMcp;
    const current = { ...(botVault.mcp?.mcpServers || {}) };
    delete current[name];
    delMcpBtn.disabled = true;
    try {
      await postJson(`/api/bots/${encodeURIComponent(state.tab)}/mcp`, { mcpServers: current });
      toast(`Đã xóa MCP riêng “${name}”.`);
      await loadBotSecurity(state.tab);
      scheduleRosterSync();
    } catch (err) {
      delMcpBtn.disabled = false;
      toast(err?.message || 'Xóa MCP thất bại.');
    }
    return;
  }
  const delRuleBtn = e.target.closest('[data-delete-rule]');
  if (delRuleBtn && state.tab) {
    const rule = (botVault.rules || [])[Number(delRuleBtn.dataset.deleteRule)];
    if (!rule) return;
    delRuleBtn.disabled = true;
    try {
      await getJson(`/api/bots/${encodeURIComponent(state.tab)}/commands/rules`, {
        method: 'DELETE', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ command: rule.command, cwd: rule.cwd }),
      });
      toast('Đã xóa lệnh luôn cho phép.');
      await loadBotSecurity(state.tab);
    } catch (err) {
      delRuleBtn.disabled = false;
      toast(err?.message || 'Xóa lệnh luôn cho phép thất bại.');
    }
  }
  }

  return { botVault, renderBotAccess, loadBotSecurity, handleClick };
};

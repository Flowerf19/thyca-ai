'use strict';

function mcpHead(card, botId) {
  const action = card.action === 'remove' ? 'remove' : 'upsert';
  const serverName = String(card.server_name || '');
  const targetLabel = peerDisplayName(String(card.target_bot_id || card.proposer_bot_id || botId || ''));
  const bundled = Array.isArray(card.bundled_shares) ? card.bundled_shares : [];
  const iconName = bundled.length ? 'key' : 'spark';
  const title = action === 'remove' ? `Gỡ MCP “${serverName}” khỏi ${targetLabel}` : `Gắn MCP “${serverName}” cho ${targetLabel}`;
  return { action, serverName, targetLabel, bundled, iconName, title };
}

function mcpApprovedLabel(action, resolved) {
  if (action === 'remove') return 'Đã gỡ MCP';
  const srv = resolved?.result?.server_status || null;
  if (srv?.live) return `Đã kích hoạt (${Number(srv.toolCount || 0)} tool)`;
  if (srv?.status) return `Đã lưu (${String(srv.status)})`;
  return 'Đã phê duyệt';
}

function renderMcpApprovalCard(card, botId) {
  const reqId = String(card.request_id || '');
  const proposer = String(card.proposer_bot_id || botId || '');
  const target = String(card.target_bot_id || proposer || '');
  const command = String(card.command || '');
  const args = Array.isArray(card.args) ? card.args : [];
  const envObj = card.env && typeof card.env === 'object' ? card.env : {};
  const reason = String(card.reason || '');
  const resolved = resolvedMcpRequests.get(reqId) || null;
  const state = resolved?.status || '';
  const { action, serverName, targetLabel, bundled, iconName, title: headTitle } = mcpHead(card, botId);
  const attrs = `data-mcp-request-id="${escapeHTML(reqId)}" data-mcp-proposer="${escapeHTML(proposer)}"`;
  if (state === 'approved') {
    return compactCard({ cls: 'card-mcp-approval', attrs, ariaLabel: headTitle, iconName, label: headTitle, ok: true, text: mcpApprovedLabel(action, resolved) });
  }
  if (state === 'denied' || state === 'cancelled') {
    return compactCard({ cls: 'card-mcp-approval', attrs, ariaLabel: headTitle, iconName, label: headTitle, ok: false, text: state === 'cancelled' ? 'Đã hủy' : 'Đã từ chối' });
  }
  const cmdLine = [command, ...args].filter(Boolean).join(' ');
  const envEntries = Object.entries(envObj);
  const envHtml = envEntries.length
    ? `<div class="mcp-approval-row"><span>Biến môi trường</span><div class="mcp-approval-chips">${envEntries.map(([k, v]) => `<code>${escapeHTML(k)}=${escapeHTML(String(v || ''))}</code>`).join('')}</div></div>`
    : '';
  const configHtml = action === 'upsert'
    ? `<div class="mcp-approval-spec"><div class="mcp-approval-row"><span>Lệnh chạy</span><code class="mcp-approval-cmd">${escapeHTML(cmdLine)}</code></div>${envHtml}</div>`
    : '';
  const defaultTtl = bundled.find(s => Number.isInteger(s.ttl_seconds) && s.ttl_seconds > 0)?.ttl_seconds;
  const ttlStr = Number.isInteger(defaultTtl) && defaultTtl > 0 ? String(defaultTtl) : '';
  const shareHtml = bundled.length
    ? `<div class="mcp-bundled-shares"><span class="mcp-bundled-title">Kèm cấp quyền dùng chìa khóa (chỉ dùng, không xem/chia sẻ lại)</span><ul>${bundled.map(s => `<li><code>${escapeHTML(String(s.handle || ''))}</code> → <strong>${escapeHTML(targetLabel)}</strong> · <code>${escapeHTML((Array.isArray(s.targets) ? s.targets : []).join(', '))}</code></li>`).join('')}</ul>${selectField('Thời hạn chia sẻ khóa', durationOptions(ttlStr, 'Theo khóa gốc'), 'data-mcp-ttl')}</div>`
    : '';
  const warnText = action === 'remove'
    ? `Phê duyệt sẽ xóa máy chủ MCP "${serverName}" khỏi hồ sơ của ${targetLabel} và dừng tiến trình liên quan.`
    : `Phê duyệt sẽ lưu cấu hình vào MCP riêng của ${targetLabel} và chạy lệnh trên máy này.`;
  const approveLabel = action === 'remove' ? 'Xác nhận gỡ MCP' : (bundled.length ? 'Duyệt chia sẻ & kích hoạt MCP' : 'Duyệt & kích hoạt MCP');
  return `<section class="user-card card-mcp-approval" ${attrs} aria-label="${escapeHTML(headTitle)}">
    <header class="card-top"><h3>${icon(iconName)}<span>${escapeHTML(headTitle)}?</span></h3></header>
    ${reason ? `<p class="card-sub">${escapeHTML(reason)}</p>` : ''}
    ${configHtml}
    ${shareHtml}
    <p class="card-sub">${escapeHTML(warnText)}</p>
    <form class="card-form" data-mcp-approval-form data-request-id="${escapeHTML(reqId)}" data-proposer-id="${escapeHTML(proposer)}" data-target-id="${escapeHTML(target)}" data-server-name="${escapeHTML(serverName)}" data-action="${escapeHTML(action)}" data-bundled-handles="${escapeHTML(bundled.map(s => String(s.handle || '')).join(','))}" novalidate>
      ${statusLine('data-mcp-status')}
      <div class="card-actions"><button type="submit" class="primary-action" data-mcp-approve>${escapeHTML(approveLabel)}</button><button type="button" class="quiet-button" data-mcp-deny>Từ chối</button></div>
    </form>
  </section>`;
}

function mcpFormInfo(form) {
  const proposer = form.dataset.proposerId || '';
  const action = form.dataset.action === 'remove' ? 'remove' : 'upsert';
  const target = form.dataset.targetId || proposer;
  return {
    reqId: form.dataset.requestId || '', proposer, action, target,
    serverName: form.dataset.serverName || '',
    handles: (form.dataset.bundledHandles || '').split(',').filter(Boolean).map(handle => ({ handle })),
    card: cardRoot(form),
    ttlEl: cardRoot(form).querySelector('[data-mcp-ttl]'),
    statusEl: $('[data-mcp-status]', form),
  };
}

function mcpCardFromInfo(info) {
  return { request_id: info.reqId, proposer_bot_id: info.proposer, target_bot_id: info.target, server_name: info.serverName, action: info.action, bundled_shares: info.handles };
}

async function submitMcpApprovalForm(form) {
  const info = mcpFormInfo(form);
  const ttlSeconds = info.ttlEl?.value ? Number(info.ttlEl.value) : null;
  let res = null;
  const ok = await sendForm({
    root: info.card, status: info.statusEl, busyText: 'Đang áp dụng cấu hình MCP…', failText: 'Không phê duyệt được cấu hình MCP.',
    send: async () => {
      const payload = { request_id: info.reqId };
      if (info.ttlEl) payload.ttl_seconds = ttlSeconds;
      res = await postJson(`/api/bots/${encodeURIComponent(info.proposer)}/mcp/approve`, payload);
    },
  });
  if (!ok) return false;
  resolvedMcpRequests.set(info.reqId, { status: 'approved', result: { server_status: res?.server_status || null } });
  redrawCard('mcp', info.reqId, renderMcpApprovalCard(mcpCardFromInfo(info), info.proposer));
  scheduleRosterSync();
  const targetName = peerDisplayName(info.target), serverName = info.serverName, action = info.action;
  const srvStatus = res?.server_status || null;
  toast(action === 'remove' ? `Đã gỡ MCP riêng “${serverName}” khỏi ${targetName}.` : `Đã kích hoạt MCP riêng “${serverName}” cho ${targetName}.`);
  let wakeMsg;
  if (action === 'remove') wakeMsg = `Đã gỡ MCP “${serverName}” khỏi ${targetName}. Tiếp tục nhé.`;
  else if (srvStatus?.live) wakeMsg = `Đã duyệt và kích hoạt MCP “${serverName}” cho ${targetName} (${Number(srvStatus.toolCount || 0)} tool đang chạy). Tiếp tục nhé.`;
  else if (srvStatus?.status) wakeMsg = `Đã duyệt MCP “${serverName}” cho ${targetName} (trạng thái: ${srvStatus.status}${srvStatus.error ? ` — ${srvStatus.error}` : ''}). Bạn kiểm tra giúp nhé.`;
  else wakeMsg = `Đã duyệt cấu hình MCP “${serverName}” cho ${targetName}. Tiếp tục nhé.`;
  wakeBotAfterToolAction(info.proposer, wakeMsg);
  return true;
}

async function denyMcpApprovalForm(form) {
  const info = mcpFormInfo(form);
  const ok = await sendForm({
    root: info.card, status: info.statusEl, failText: 'Thao tác thất bại.',
    send: () => postJson(`/api/bots/${encodeURIComponent(info.proposer)}/mcp/deny`, { request_id: info.reqId }),
  });
  if (!ok) return false;
  resolvedMcpRequests.set(info.reqId, { status: 'denied', result: null });
  redrawCard('mcp', info.reqId, renderMcpApprovalCard(mcpCardFromInfo(info), info.proposer));
  const targetName = peerDisplayName(info.target);
  toast('Đã từ chối đề xuất MCP riêng.');
  wakeBotAfterToolAction(info.proposer, info.action === 'remove'
    ? `Mình đã từ chối gỡ MCP “${info.serverName}” khỏi ${targetName}.`
    : `Mình đã từ chối gắn MCP “${info.serverName}” cho ${targetName}.`);
  return true;
}

cardClickActions.set('[data-mcp-deny]', button => {
  const form = button.closest('[data-mcp-approval-form]');
  if (form) void denyMcpApprovalForm(form);
});
cardSubmitActions.set('[data-mcp-approval-form]', form => { void submitMcpApprovalForm(form); });

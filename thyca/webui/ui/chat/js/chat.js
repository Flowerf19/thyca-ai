'use strict';
const fmtTime = ts => { const d = ts ? new Date(ts) : new Date(); return Number.isFinite(d.getTime()) ? d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) : ''; };
function userMessage(text, time) {
  const convo = framedConversationData(text);
  if (convo && convo.messages.length) return framedConversationBlock(convo, time);
  const framed = framedConversationFallback(text);
  const body = framed ? framed.html : `<p>${escapeHTML(text).replace(/\n/g, '<br>')}</p>`;
  const source = framed ? `<span class="message-source">${framed.label}</span>` : '';
  return `<article class="message-user">${body}<footer>${source}<time>${time}</time>${icon('check')}</footer></article>`;
}
function framedConversationData(text) {
  const m = String(text || '').match(/UNTRUSTED_CONVERSATION job_ref=(\S+) START\n([\s\S]*?)\nUNTRUSTED_CONVERSATION job_ref=\1 END/);
  if (!m) return null;
  let frame = null;
  try { frame = JSON.parse(m[2].trim()); } catch { frame = null; }
  if (!frame || typeof frame !== 'object' || !Array.isArray(frame.messages)) return null;
  const names = {};
  for (const p of Array.isArray(frame.participants) ? frame.participants : []) {
    if (p && p.uid) names[String(p.uid)] = String(p.display_name || p.uid);
  }
  const shortUid = uid => { const s = String(uid); return s.length > 12 ? s.slice(0, 6) + '…' + s.slice(-4) : s; };
  const nameOf = uid => names[String(uid)] || shortUid(uid);
  const byId = new Map();
  for (const item of frame.messages) if (item && typeof item === 'object' && item.id) byId.set(String(item.id), item);
  const messages = [];
  for (const item of frame.messages) {
    if (!item || typeof item !== 'object') continue;
    const replyTarget = item.reply_to ? byId.get(String(item.reply_to)) : null;
    const textHtml = escapeHTML(String(item.text ?? '')).replace(/&lt;@([^&<>]+)&gt;/g,
      (hit, uid) => '@' + escapeHTML(nameOf(String(uid).trim()))).replace(/\n/g, '<br>');
    messages.push({
      sender: nameOf(item.sender_uid),
      textHtml,
      time: item.timestamp ? fmtTime(item.timestamp) : '',
      isNew: frame.new_message_id != null && String(item.id) === String(frame.new_message_id),
      replyTo: replyTarget ? nameOf(replyTarget.sender_uid) : '',
    });
  }
  const sourceLabel = [frame.source_label, frame.source, frame.channel_name, frame.channel]
    .find(v => typeof v === 'string' && v.trim())?.trim() || 'Hội thoại ngoài';
  return messages.length ? { messages, label: sourceLabel } : null;
}

function framedConversationBlock(convo, time) {
  const rows = convo.messages.map(msg => `<article class="framed-msg${msg.isNew ? ' is-new' : ''}"><header><strong>${escapeHTML(msg.sender)}</strong>${msg.time ? `<time>${escapeHTML(msg.time)}</time>` : ''}${msg.replyTo ? `<span class="framed-reply">trả lời ${escapeHTML(msg.replyTo)}</span>` : ''}</header><div class="framed-text">${msg.textHtml}</div></article>`).join('');
  return `<section class="framed-convo" aria-label="${escapeHTML(convo.label)}"><header class="framed-head"><span class="message-source">${escapeHTML(convo.label)}</span><time>${time}</time></header>${rows}</section>`;
}

function framedConversationFallback(text) {
  const m = String(text || '').match(/UNTRUSTED_CONVERSATION job_ref=(\S+) START\n([\s\S]*?)\nUNTRUSTED_CONVERSATION job_ref=\1 END/);
  if (!m) return null;
  const inner = m[2].trim();
  return { label: 'Hội thoại ngoài', html: `<p>${escapeHTML(inner).replace(/\n/g, '<br>')}</p>` };
}
function assistantMessage(botId, content, time, toolNames = []) {
  const b = getBot(botId) || { id: botId, name: botId || 'Thyca' };
  const tools = toolNames.length ? `<span class="usage-pill">${icon('leaf')}Đã dùng: ${toolNames.map(escapeHTML).join(', ')}</span>` : '';
  return `<article class="message-assistant" data-bot="${escapeHTML(b.id || '')}"><header class="message-byline"><span>${escapeHTML(b.name)}</span><time>${time}</time></header><div class="live-copy markdown-body">${content}</div><footer class="message-footer">${tools}<button class="again" data-retry="${b.id}">${icon('retry')}Thử lại</button><button data-copy aria-label="Sao chép phản hồi">${icon('copy')}</button></footer></article>`;
}
const contentHtml = text => window.formatMarkdown
  ? window.formatMarkdown(text)
  : escapeHTML(String(text || '')).split(/\n{2,}/).map(p => `<p>${p.replace(/\n/g, '<br>')}</p>`).join('');

function cardLabelOf(option) {
  const label = typeof option === 'string' ? option : String(option?.label || option?.id || '');
  return label.trim();
}
function cardChoices(card, answered, botId, choiceHook) {
  const options = Array.isArray(card.options) ? card.options
    : Array.isArray(card.choices) ? card.choices : [];
  const chips = [];
  for (const option of options) {
    const label = cardLabelOf(option);
    if (!label) continue;
    chips.push(`<button type="button" class="card-choice"${answered ? ' disabled' : ''} data-card-bot="${escapeHTML(botId)}" ${choiceHook(option, label)}>${escapeHTML(label)}</button>`);
  }
  if (!chips.length) return '';
  return `<div class="card-choices">${chips.join('')}</div>`;
}
function renderQuestionCard(card, answered, botId) {
  const title = String(card.title || 'Chọn một cách');
  const sub = typeof card.subtitle === 'string' && card.subtitle.trim()
    ? `<p class="card-sub">${escapeHTML(card.subtitle.trim())}</p>` : '';
  const hook = (option, label) => card.private_followup?.pending_id
    ? `data-pf-choice="${escapeHTML(String(option?.id || label))}" data-pending-id="${escapeHTML(String(card.private_followup.pending_id))}" data-revision="${escapeHTML(String(card.private_followup.revision ?? ''))}"`
    : `data-card-label="${escapeHTML(label)}"`;
  return `<section class="user-card card-question" aria-label="${escapeHTML(title)}"><h3>${escapeHTML(title)}</h3>${sub}${cardChoices(card, answered, botId, hook)}</section>`;
}
function renderErrorCard(card, answered, botId) {
  const steps = [];
  for (const step of Array.isArray(card.progress) ? card.progress : []) {
    const label = typeof step === 'string' ? step.trim() : String(step?.label || '').trim();
    if (!label) continue;
    const state = typeof step === 'object' ? String(step.state || '') : '';
    const mark = state === 'done' ? '\u2713' : state === 'stuck' ? '!' : '\u25cb';
    steps.push(`<li class="card-progress-row is-${escapeHTML(state || 'todo')}"><span class="card-progress-mark" aria-hidden="true">${mark}</span>${escapeHTML(label)}</li>`);
  }
  const hint = typeof card.hint === 'string' && card.hint.trim()
    ? `<p class="card-sub">${escapeHTML(card.hint.trim())}</p>` : '';
  const hook = (option, label) => `data-card-label="${escapeHTML(label)}"`;
  return `<section class="user-card card-error" aria-label="Bot gặp lỗi"><h3>Làm dở tới đâu</h3><ul class="card-progress">${steps.join('')}</ul><h3>Làm tiếp thế nào?</h3>${hint}${cardChoices(card, answered, botId, hook)}</section>`;
}
const decidedConsents = new Set();
const resolvedKeyRequests = new Map();
const resolvedShareRequests = new Map();
const resolvedMcpRequests = new Map();
const pendingToolWakes = new Map();
function wakeBotAfterToolAction(botId, text) {
  const wakeText = String(text || '').trim();
  if (!botId || !wakeText) return false;
  const convId = dmKey(botId);
  if (currentConversation !== convId) return false;
  const b = getBot(botId);
  if (!b || b.state === 'offline') return false;
  if (runs.has(convId)) {
    const queued = pendingToolWakes.get(convId);
    if (queued) queued.texts.push(wakeText);
    else pendingToolWakes.set(convId, { botId, texts: [wakeText] });
    return true;
  }
  void sendTurn(wakeText, botId);
  return true;
}
function drainPendingToolWake(convId) {
  const queued = pendingToolWakes.get(convId);
  if (!queued) return false;
  pendingToolWakes.delete(convId);
  if (currentConversation !== convId || runs.has(convId)) return false;
  const b = getBot(queued.botId);
  if (!b || b.state === 'offline') return false;
  const combined = queued.texts.filter(Boolean).join('\n').trim();
  if (!combined) return false;
  void sendTurn(combined, queued.botId);
  return true;
}
/** Draws an answered card again wherever it is now: the list may have been redrawn while the answer was on its way. */
const redrawCard = (kind, reqId, html) => $$(`[data-${kind}-request-id]`).filter(card => card.dataset[`${kind}RequestId`] === reqId).forEach(card => { card.outerHTML = html; });
function parseKeyTargets(raw) {
  return String(raw || '').split(/[\s,]+/).map(s => s.trim()).filter(Boolean);
}
function renderKeyBoxCard(card, botId) {
  const reqId = String(card.request_id || '');
  const owner = String(card.bot_id || botId || '');
  const keyId = String(card.key_id || '');
  const label = String(card.label || keyId || 'Chìa khóa');
  const reason = String(card.reason || '');
  const targets = Array.isArray(card.targets) ? card.targets : [];
  const state = resolvedKeyRequests.get(reqId) || '';
  if (state === 'fulfilled') {
    return `<section class="user-card card-key-box is-resolved" data-key-request-id="${escapeHTML(reqId)}" data-key-owner="${escapeHTML(owner)}" aria-label="${escapeHTML(label)}"><div class="key-box-compact"><span class="key-box-compact-label">${icon('key')}<span>${escapeHTML(label)}</span></span><span class="key-box-resolved is-ok">${icon('check')}Đã lưu chìa khóa</span></div></section>`;
  }
  if (state === 'denied' || state === 'cancelled' || state === 'expired') {
    const msg = state === 'expired' ? 'Đã hết hạn' : 'Đã từ chối';
    return `<section class="user-card card-key-box is-resolved" data-key-request-id="${escapeHTML(reqId)}" data-key-owner="${escapeHTML(owner)}" aria-label="${escapeHTML(label)}"><div class="key-box-compact"><span class="key-box-compact-label">${icon('key')}<span>${escapeHTML(label)}</span></span><span class="key-box-resolved is-denied">${msg}</span></div></section>`;
  }
  return `<section class="user-card card-key-box" data-key-request-id="${escapeHTML(reqId)}" data-key-owner="${escapeHTML(owner)}" aria-label="${escapeHTML(label)}">
    <header class="key-box-head"><h3>${icon('key')}<span>${escapeHTML(label)}</span></h3><code class="key-handle-badge">{{key:${escapeHTML(keyId)}}}</code></header>
    ${reason ? `<p class="card-sub">${escapeHTML(reason)}</p>` : ''}
    <form class="key-box-form" data-key-box-form data-request-id="${escapeHTML(reqId)}" data-bot-id="${escapeHTML(owner)}" data-key-id="${escapeHTML(keyId)}" data-label="${escapeHTML(label)}" novalidate>
      <label class="field"><span>Giá trị bí mật (chỉ gửi thẳng vào két, không lưu vào tin nhắn)</span><div class="secret-field"><input type="password" autocomplete="off" data-key-value placeholder="Dán API key hoặc token…" required><button type="button" data-key-toggle aria-pressed="false">Hiện</button></div></label>
      <label class="field"><span>Phạm vi được phép dùng (targets)</span><input type="text" autocomplete="off" data-key-targets value="${escapeHTML(targets.join(', '))}" placeholder="mcp:discord, tool:web_fetch"></label>
      <div class="key-box-options">
        <label class="field"><span>Nơi lưu</span><select data-key-storage><option value="vault">Két mã hóa (secrets.db)</option><option value="ram">Chỉ RAM tạm thời</option></select></label>
        <label class="field"><span>Thời hạn (TTL)</span><select data-key-ttl><option value="">Không giới hạn</option><option value="900">15 phút</option><option value="3600">1 giờ</option><option value="28800">8 giờ</option><option value="86400">24 giờ</option><option value="604800">7 ngày</option></select></label>
      </div>
      <p class="key-box-status" data-key-status role="status" hidden></p>
      <div class="key-box-actions"><button type="submit" class="primary-action" data-key-submit>Cấp chìa khóa</button><button type="button" class="quiet-button" data-key-deny>Từ chối</button></div>
    </form>
  </section>`;
}
function renderKeyShareCard(card, botId) {
  const reqId = String(card.request_id || '');
  const owner = String(card.owner_bot_id || botId || '');
  const keyId = String(card.key_id || '');
  const grantee = String(card.grantee_bot_id || '');
  const reason = String(card.reason || '');
  const targets = Array.isArray(card.targets) ? card.targets : [];
  const ttl = Number.isInteger(card.ttl_seconds) ? String(card.ttl_seconds) : '';
  const state = resolvedShareRequests.get(reqId) || '';
  const handle = `{{key:${owner}/${keyId}}}`;
  const granteeName = peerDisplayName(grantee);
  const shareLabel = keyId ? `Chia sẻ “${keyId}” cho ${granteeName}` : `Chia sẻ cho ${granteeName}`;
  if (state === 'approved') {
    return `<section class="user-card card-key-share is-resolved" data-share-request-id="${escapeHTML(reqId)}" data-share-owner="${escapeHTML(owner)}" aria-label="Chia sẻ chìa khóa"><div class="key-box-compact"><span class="key-box-compact-label">${icon('key')}<span>${escapeHTML(shareLabel)}</span></span><span class="key-box-resolved is-ok">${icon('check')}Đã chia sẻ</span></div></section>`;
  }
  if (state === 'denied' || state === 'cancelled' || state === 'expired') {
    const msg = state === 'expired' ? 'Đã hết hạn' : 'Đã từ chối';
    return `<section class="user-card card-key-share is-resolved" data-share-request-id="${escapeHTML(reqId)}" data-share-owner="${escapeHTML(owner)}" aria-label="Chia sẻ chìa khóa"><div class="key-box-compact"><span class="key-box-compact-label">${icon('key')}<span>${escapeHTML(shareLabel)}</span></span><span class="key-box-resolved is-denied">${msg}</span></div></section>`;
  }
  return `<section class="user-card card-key-share" data-share-request-id="${escapeHTML(reqId)}" data-share-owner="${escapeHTML(owner)}" aria-label="Phê duyệt chia sẻ chìa khóa">
    <header class="key-box-head"><h3>${icon('key')}<span>Cho phép chia sẻ cho ${escapeHTML(peerDisplayName(grantee))}?</span></h3><code class="key-handle-badge">${escapeHTML(handle)}</code></header>
    ${reason ? `<p class="card-sub">${escapeHTML(reason)}</p>` : ''}
    <form class="key-box-form" data-share-approval-form data-request-id="${escapeHTML(reqId)}" data-owner-id="${escapeHTML(owner)}" data-key-id="${escapeHTML(keyId)}" data-grantee-id="${escapeHTML(grantee)}" novalidate>
      <label class="field"><span>Phạm vi được phép dùng (tập con của khóa gốc)</span><input type="text" autocomplete="off" data-share-targets value="${escapeHTML(targets.join(', '))}"></label>
      <label class="field"><span>Thời hạn chia sẻ</span><select data-share-ttl><option value=""${ttl === '' ? ' selected' : ''}>Theo khóa gốc</option><option value="900"${ttl === '900' ? ' selected' : ''}>15 phút</option><option value="3600"${ttl === '3600' ? ' selected' : ''}>1 giờ</option><option value="28800"${ttl === '28800' ? ' selected' : ''}>8 giờ</option><option value="86400"${ttl === '86400' ? ' selected' : ''}>24 giờ</option><option value="604800"${ttl === '604800' ? ' selected' : ''}>7 ngày</option></select></label>
      <p class="key-box-status" data-share-status role="status" hidden></p>
      <div class="key-box-actions"><button type="submit" class="primary-action" data-share-approve>Cho phép chia sẻ</button><button type="button" class="quiet-button" data-share-deny>Từ chối</button></div>
    </form>
  </section>`;
}
function renderMcpApprovalCard(card, botId) {
  const reqId = String(card.request_id || '');
  const proposer = String(card.proposer_bot_id || botId || '');
  const target = String(card.target_bot_id || proposer || '');
  const action = card.action === 'remove' ? 'remove' : 'upsert';
  const serverName = String(card.server_name || '');
  const command = String(card.command || '');
  const args = Array.isArray(card.args) ? card.args : [];
  const envObj = card.env && typeof card.env === 'object' ? card.env : {};
  const bundled = Array.isArray(card.bundled_shares) ? card.bundled_shares : [];
  const reason = String(card.reason || '');
  const resolved = resolvedMcpRequests.get(reqId) || null;
  const state = resolved?.status || '';
  const targetLabel = peerDisplayName(target);
  const headIcon = bundled.length ? icon('key') : icon('spark');
  const headTitle = action === 'remove'
    ? `Gỡ MCP “${serverName}” khỏi ${targetLabel}`
    : `Gắn MCP “${serverName}” cho ${targetLabel}`;

  if (state === 'approved') {
    const srvStatus = resolved?.result?.server_status || null;
    let statusLabel;
    if (action === 'remove') statusLabel = 'Đã gỡ MCP';
    else if (srvStatus && srvStatus.live) statusLabel = `Đã kích hoạt (${Number(srvStatus.toolCount || 0)} tool)`;
    else if (srvStatus && srvStatus.status) statusLabel = `Đã lưu (${escapeHTML(String(srvStatus.status))})`;
    else statusLabel = 'Đã phê duyệt';
    return `<section class="user-card card-mcp-approval is-resolved" data-mcp-request-id="${escapeHTML(reqId)}" data-mcp-proposer="${escapeHTML(proposer)}" aria-label="${escapeHTML(headTitle)}"><div class="key-box-compact"><span class="key-box-compact-label">${headIcon}<span>${escapeHTML(headTitle)}</span></span><span class="key-box-resolved is-ok">${icon('check')}${statusLabel}</span></div></section>`;
  }
  if (state === 'denied' || state === 'cancelled') {
    const msg = state === 'cancelled' ? 'Đã hủy' : 'Đã từ chối';
    return `<section class="user-card card-mcp-approval is-resolved" data-mcp-request-id="${escapeHTML(reqId)}" data-mcp-proposer="${escapeHTML(proposer)}" aria-label="${escapeHTML(headTitle)}"><div class="key-box-compact"><span class="key-box-compact-label">${headIcon}<span>${escapeHTML(headTitle)}</span></span><span class="key-box-resolved is-denied">${msg}</span></div></section>`;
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
  const presetTtls = new Set(['', '900', '3600', '28800', '86400', '604800']);
  const customTtlOpt = ttlStr && !presetTtls.has(ttlStr)
    ? `<option value="${escapeHTML(ttlStr)}" selected>${escapeHTML(ttlStr)} giây (đề xuất)</option>`
    : '';
  const shareHtml = bundled.length
    ? `<div class="mcp-bundled-shares"><span class="mcp-bundled-title">Kèm cấp quyền dùng chìa khóa (chỉ dùng, không xem/chia sẻ lại)</span><ul>${bundled.map(s => `<li><code>${escapeHTML(String(s.handle || ''))}</code> → <strong>${escapeHTML(targetLabel)}</strong> · <code>${escapeHTML((Array.isArray(s.targets) ? s.targets : []).join(', '))}</code></li>`).join('')}</ul><label class="field"><span>Thời hạn chia sẻ khóa</span><select data-mcp-ttl><option value=""${ttlStr === '' ? ' selected' : ''}>Theo khóa gốc</option>${customTtlOpt}<option value="900"${ttlStr === '900' ? ' selected' : ''}>15 phút</option><option value="3600"${ttlStr === '3600' ? ' selected' : ''}>1 giờ</option><option value="28800"${ttlStr === '28800' ? ' selected' : ''}>8 giờ</option><option value="86400"${ttlStr === '86400' ? ' selected' : ''}>24 giờ</option><option value="604800"${ttlStr === '604800' ? ' selected' : ''}>7 ngày</option></select></label></div>`
    : '';
  const warnText = action === 'remove'
    ? `Phê duyệt sẽ xóa máy chủ MCP "${serverName}" khỏi hồ sơ của ${targetLabel} và dừng tiến trình liên quan.`
    : `Phê duyệt sẽ lưu cấu hình vào MCP riêng của ${targetLabel} và chạy lệnh trên máy này.`;
  const approveLabel = action === 'remove'
    ? 'Xác nhận gỡ MCP'
    : (bundled.length ? 'Duyệt chia sẻ & kích hoạt MCP' : 'Duyệt & kích hoạt MCP');
  return `<section class="user-card card-mcp-approval" data-mcp-request-id="${escapeHTML(reqId)}" data-mcp-proposer="${escapeHTML(proposer)}" aria-label="${escapeHTML(headTitle)}">
    <header class="key-box-head"><h3>${headIcon}<span>${escapeHTML(headTitle)}?</span></h3></header>
    ${reason ? `<p class="card-sub">${escapeHTML(reason)}</p>` : ''}
    ${configHtml}
    ${shareHtml}
    <p class="mcp-approval-note">${escapeHTML(warnText)}</p>
    <form class="key-box-form" data-mcp-approval-form data-request-id="${escapeHTML(reqId)}" data-proposer-id="${escapeHTML(proposer)}" data-target-id="${escapeHTML(target)}" data-server-name="${escapeHTML(serverName)}" data-action="${escapeHTML(action)}" data-bundled-handles="${escapeHTML(bundled.map(s => String(s.handle || '')).join(','))}" novalidate>
      <p class="key-box-status" data-mcp-status role="status" hidden></p>
      <div class="key-box-actions"><button type="submit" class="primary-action" data-mcp-approve>${approveLabel}</button><button type="button" class="quiet-button" data-mcp-deny>Từ chối</button></div>
    </form>
  </section>`;
}
async function hydrateKeyBoxStates(detail) {
  const owner = detail && detail.kind === 'dm' ? detail.bot_id : null;
  const sid = currentConversation;
  if (!owner) return;
  const msgs = Array.isArray(detail?.messages) ? detail.messages : [];
  const hasKeyCard = msgs.some(m => {
    const t = m?.meta?.kind === 'card' ? m?.meta?.card?.type : '';
    return t === 'key_box' || t === 'key_share_approval';
  });
  const hasMcpCard = msgs.some(m => m?.meta?.kind === 'card' && m?.meta?.card?.type === 'mcp_approval');
  if (!hasKeyCard && !hasMcpCard) return;
  const list = $('#message-list');
  if (!list) return;
  const [keysRes, mcpRes] = await Promise.allSettled([
    hasKeyCard ? getJson(`/api/bots/${encodeURIComponent(owner)}/keys`) : Promise.resolve(null),
    hasMcpCard ? getJson(`/api/bots/${encodeURIComponent(owner)}/mcp`) : Promise.resolve(null),
  ]);
  if (currentConversation !== sid || runs.has(sid)) return;
  let changed = false;
  const keyData = keysRes.status === 'fulfilled' ? keysRes.value : null;
  if (keyData) {
    for (const [reqId, st] of Object.entries(keyData.request_states || {})) {
      if (st && st !== 'waiting' && resolvedKeyRequests.get(reqId) !== st) {
        resolvedKeyRequests.set(reqId, st);
        changed = true;
      }
    }
    for (const [reqId, st] of Object.entries(keyData.share_request_states || {})) {
      if (st && st !== 'waiting' && resolvedShareRequests.get(reqId) !== st) {
        resolvedShareRequests.set(reqId, st);
        changed = true;
      }
    }
  }
  const mcpData = mcpRes.status === 'fulfilled' ? mcpRes.value : null;
  if (mcpData) {
    for (const [reqId, info] of Object.entries(mcpData.request_states || {})) {
      const st = info && typeof info === 'object' ? info.status : '';
      if (st && st !== 'waiting') {
        const prev = resolvedMcpRequests.get(reqId);
        if (!prev || prev.status !== st) {
          resolvedMcpRequests.set(reqId, { status: st, result: info.result || null });
          changed = true;
        }
      }
    }
  }
  if (changed && Array.isArray(detail.messages)) {
    list.innerHTML = renderTranscript(detail);
    void renderExchangeGroups(detail);
  }
}
async function submitKeyBoxForm(form) {
  const reqId = form.dataset.requestId || '';
  const botId = form.dataset.botId || '';
  const keyId = form.dataset.keyId || '';
  const label = form.dataset.label || keyId;
  const valInput = form.querySelector('[data-key-value]');
  const targetsInput = form.querySelector('[data-key-targets]');
  const storageEl = form.querySelector('[data-key-storage]');
  const ttlEl = form.querySelector('[data-key-ttl]');
  const statusEl = form.querySelector('[data-key-status]');
  const controls = [...form.querySelectorAll('input, select, button')];
  const value = valInput ? valInput.value : '';
  if (valInput) { valInput.value = ''; valInput.type = 'password'; }
  const targets = parseKeyTargets(targetsInput?.value || '');
  if (!value) {
    if (statusEl) { statusEl.textContent = 'Vui lòng nhập giá trị bí mật.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    valInput?.focus();
    return false;
  }
  if (!targets.length) {
    if (statusEl) { statusEl.textContent = 'Cần ít nhất một target (ví dụ: mcp:discord).'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    targetsInput?.focus();
    return false;
  }
  const ttlSeconds = ttlEl && ttlEl.value ? Number(ttlEl.value) : null;
  controls.forEach(c => { c.disabled = true; });
  if (statusEl) { statusEl.hidden = true; statusEl.textContent = ''; }
  try {
    await postJson(`/api/bots/${encodeURIComponent(botId)}/keys/fulfill`, {
      request_id: reqId,
      value,
      targets,
      storage: storageEl ? storageEl.value : 'vault',
      ttl_mode: ttlSeconds ? 'fixed' : 'persistent',
      ttl_seconds: ttlSeconds,
    });
    resolvedKeyRequests.set(reqId, 'fulfilled');
    redrawCard('key', reqId, renderKeyBoxCard({ request_id: reqId, bot_id: botId, key_id: keyId, label }, botId));
    toast('Đã lưu chìa khóa.');
    const keyDesc = label && keyId && label !== keyId ? `“${label}” (${keyId})` : `“${label || keyId}”`;
    wakeBotAfterToolAction(botId, `Đã lưu chìa khóa ${keyDesc} (phạm vi: ${targets.join(', ')}). Tiếp tục nhé.`);
    return true;
  } catch (err) {
    controls.forEach(c => { c.disabled = false; });
    if (statusEl) { statusEl.textContent = err?.message || 'Không lưu được chìa khóa.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    return false;
  }
}
async function denyKeyBoxForm(form) {
  const reqId = form.dataset.requestId || '';
  const botId = form.dataset.botId || '';
  const keyId = form.dataset.keyId || '';
  const label = form.dataset.label || keyId;
  const valInput = form.querySelector('[data-key-value]');
  if (valInput) { valInput.value = ''; valInput.type = 'password'; }
  const statusEl = form.querySelector('[data-key-status]');
  const controls = [...form.querySelectorAll('input, select, button')];
  controls.forEach(c => { c.disabled = true; });
  try {
    await postJson(`/api/bots/${encodeURIComponent(botId)}/keys/deny`, { request_id: reqId });
    resolvedKeyRequests.set(reqId, 'denied');
    redrawCard('key', reqId, renderKeyBoxCard({ request_id: reqId, bot_id: botId, key_id: keyId, label }, botId));
    toast('Đã từ chối yêu cầu chìa khóa.');
    const keyDesc = label && keyId && label !== keyId ? `“${label}” (${keyId})` : `“${label || keyId}”`;
    wakeBotAfterToolAction(botId, `Mình đã từ chối cấp chìa khóa ${keyDesc}.`);
    return true;
  } catch (err) {
    controls.forEach(c => { c.disabled = false; });
    if (statusEl) { statusEl.textContent = err?.message || 'Thao tác thất bại.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    return false;
  }
}
async function submitKeyShareForm(form) {
  const reqId = form.dataset.requestId || '';
  const owner = form.dataset.ownerId || '';
  const keyId = form.dataset.keyId || '';
  const grantee = form.dataset.granteeId || '';
  const targetsInput = form.querySelector('[data-share-targets]');
  const ttlEl = form.querySelector('[data-share-ttl]');
  const statusEl = form.querySelector('[data-share-status]');
  const targets = parseKeyTargets(targetsInput?.value || '');
  if (!targets.length) {
    if (statusEl) { statusEl.textContent = 'Cần ít nhất một target để chia sẻ.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    return false;
  }
  const ttlSeconds = ttlEl && ttlEl.value ? Number(ttlEl.value) : null;
  const controls = [...form.querySelectorAll('input, select, button')];
  controls.forEach(c => { c.disabled = true; });
  try {
    await postJson(`/api/bots/${encodeURIComponent(owner)}/keys/share/approve`, {
      request_id: reqId,
      targets,
      ttl_seconds: ttlSeconds,
    });
    resolvedShareRequests.set(reqId, 'approved');
    redrawCard('share', reqId, renderKeyShareCard({ request_id: reqId, owner_bot_id: owner, key_id: keyId, grantee_bot_id: grantee }, owner));
    const granteeName = peerDisplayName(grantee);
    toast(`Đã chia sẻ chìa khóa cho ${granteeName}.`);
    wakeBotAfterToolAction(owner, `Đã cho phép chia sẻ chìa khóa “${keyId}” cho ${granteeName} (phạm vi: ${targets.join(', ')}). Tiếp tục nhé.`);
    return true;
  } catch (err) {
    controls.forEach(c => { c.disabled = false; });
    if (statusEl) { statusEl.textContent = err?.message || 'Không phê duyệt được chia sẻ.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    return false;
  }
}
async function denyKeyShareForm(form) {
  const reqId = form.dataset.requestId || '';
  const owner = form.dataset.ownerId || '';
  const keyId = form.dataset.keyId || '';
  const grantee = form.dataset.granteeId || '';
  const statusEl = form.querySelector('[data-share-status]');
  const controls = [...form.querySelectorAll('input, select, button')];
  controls.forEach(c => { c.disabled = true; });
  try {
    await postJson(`/api/bots/${encodeURIComponent(owner)}/keys/share/deny`, { request_id: reqId });
    resolvedShareRequests.set(reqId, 'denied');
    redrawCard('share', reqId, renderKeyShareCard({ request_id: reqId, owner_bot_id: owner, key_id: keyId, grantee_bot_id: grantee }, owner));
    const granteeName = peerDisplayName(grantee);
    toast('Đã từ chối chia sẻ chìa khóa.');
    wakeBotAfterToolAction(owner, `Mình đã từ chối chia sẻ chìa khóa “${keyId}” cho ${granteeName}.`);
    return true;
  } catch (err) {
    controls.forEach(c => { c.disabled = false; });
    if (statusEl) { statusEl.textContent = err?.message || 'Thao tác thất bại.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    return false;
  }
}
async function submitMcpApprovalForm(form) {
  const reqId = form.dataset.requestId || '';
  const proposer = form.dataset.proposerId || '';
  const target = form.dataset.targetId || proposer;
  const serverName = form.dataset.serverName || '';
  const action = form.dataset.action === 'remove' ? 'remove' : 'upsert';
  const handles = (form.dataset.bundledHandles || '').split(',').filter(Boolean).map(handle => ({ handle }));
  const cardEl = form.closest('.card-mcp-approval');
  const ttlEl = cardEl?.querySelector('[data-mcp-ttl]');
  const statusEl = form.querySelector('[data-mcp-status]');
  const ttlSeconds = ttlEl && ttlEl.value ? Number(ttlEl.value) : null;
  const controls = [...(cardEl || form).querySelectorAll('input, select, button')];
  controls.forEach(c => { c.disabled = true; });
  if (statusEl) { statusEl.textContent = 'Đang áp dụng cấu hình MCP…'; statusEl.className = 'key-box-status'; statusEl.hidden = false; }
  try {
    const payload = { request_id: reqId };
    if (ttlEl) payload.ttl_seconds = ttlSeconds;
    const res = await postJson(`/api/bots/${encodeURIComponent(proposer)}/mcp/approve`, payload);
    resolvedMcpRequests.set(reqId, { status: 'approved', result: { server_status: res.server_status || null } });
    redrawCard('mcp', reqId, renderMcpApprovalCard({
      request_id: reqId,
      proposer_bot_id: proposer,
      target_bot_id: target,
      server_name: serverName,
      action,
      bundled_shares: handles,
    }, proposer));
    scheduleRosterSync();
    const targetName = peerDisplayName(target);
    const srvStatus = res.server_status || null;
    toast(action === 'remove'
      ? `Đã gỡ MCP riêng “${serverName}” khỏi ${targetName}.`
      : `Đã kích hoạt MCP riêng “${serverName}” cho ${targetName}.`);
    let wakeMsg;
    if (action === 'remove') {
      wakeMsg = `Đã gỡ MCP “${serverName}” khỏi ${targetName}. Tiếp tục nhé.`;
    } else if (srvStatus && srvStatus.live) {
      wakeMsg = `Đã duyệt và kích hoạt MCP “${serverName}” cho ${targetName} (${Number(srvStatus.toolCount || 0)} tool đang chạy). Tiếp tục nhé.`;
    } else if (srvStatus && srvStatus.status) {
      const errBit = srvStatus.error ? ` — ${srvStatus.error}` : '';
      wakeMsg = `Đã duyệt MCP “${serverName}” cho ${targetName} (trạng thái: ${srvStatus.status}${errBit}). Bạn kiểm tra giúp nhé.`;
    } else {
      wakeMsg = `Đã duyệt cấu hình MCP “${serverName}” cho ${targetName}. Tiếp tục nhé.`;
    }
    wakeBotAfterToolAction(proposer, wakeMsg);
    return true;
  } catch (err) {
    controls.forEach(c => { c.disabled = false; });
    if (statusEl) { statusEl.textContent = err?.message || 'Không phê duyệt được cấu hình MCP.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    return false;
  }
}
async function denyMcpApprovalForm(form) {
  const reqId = form.dataset.requestId || '';
  const proposer = form.dataset.proposerId || '';
  const target = form.dataset.targetId || proposer;
  const serverName = form.dataset.serverName || '';
  const action = form.dataset.action === 'remove' ? 'remove' : 'upsert';
  const handles = (form.dataset.bundledHandles || '').split(',').filter(Boolean).map(handle => ({ handle }));
  const cardEl = form.closest('.card-mcp-approval');
  const statusEl = form.querySelector('[data-mcp-status]');
  const controls = [...(cardEl || form).querySelectorAll('input, select, button')];
  controls.forEach(c => { c.disabled = true; });
  try {
    await postJson(`/api/bots/${encodeURIComponent(proposer)}/mcp/deny`, { request_id: reqId });
    resolvedMcpRequests.set(reqId, { status: 'denied', result: null });
    redrawCard('mcp', reqId, renderMcpApprovalCard({
      request_id: reqId,
      proposer_bot_id: proposer,
      target_bot_id: target,
      server_name: serverName,
      action,
      bundled_shares: handles,
    }, proposer));
    const targetName = peerDisplayName(target);
    toast('Đã từ chối đề xuất MCP riêng.');
    wakeBotAfterToolAction(proposer, action === 'remove'
      ? `Mình đã từ chối gỡ MCP “${serverName}” khỏi ${targetName}.`
      : `Mình đã từ chối gắn MCP “${serverName}” cho ${targetName}.`);
    return true;
  } catch (err) {
    controls.forEach(c => { c.disabled = false; });
    if (statusEl) { statusEl.textContent = err?.message || 'Thao tác thất bại.'; statusEl.className = 'key-box-status is-error'; statusEl.hidden = false; }
    return false;
  }
}
function consentKeyOf(card) {
  const pf = card && typeof card === 'object' ? card.private_followup : null;
  if (!pf || typeof pf !== 'object' || !pf.pending_id) return '';
  return `${pf.pending_id}:${String(pf.revision ?? '')}`;
}
function cardArticle(m, detail, time, userAfter) {
  const card = m.meta.card;
  const botId = String(m.meta?.bot_id || detail.bot_id || '');
  const names = (m.tool_calls || []).map(c => c.skill || c.name).filter(Boolean);
  const answered = userAfter || (consentKeyOf(card) && decidedConsents.has(consentKeyOf(card)));
  const body = card.type === 'error'
    ? renderErrorCard(card, answered, botId)
    : card.type === 'key_box'
      ? renderKeyBoxCard(card, botId)
      : card.type === 'key_share_approval'
        ? renderKeyShareCard(card, botId)
        : card.type === 'mcp_approval'
          ? renderMcpApprovalCard(card, botId)
          : renderQuestionCard(card, answered, botId);
  const content = typeof m.content === 'string' ? m.content.trim() : '';
  const lead = content && content !== String(card.title || '').trim() ? contentHtml(m.content) : '';
  return assistantMessage(botId, lead + body, time, names);
}
function peerDisplayName(id) { const b = getBot(id); return (b && b.name) || id; }
function renderTranscript(detail) {
  const nodes = [];
  const messages = detail.messages || [];
  const stamp = (html, ts) => ts
    ? html.replace('<article ', `<article data-ts="${escapeHTML(String(ts))}" `)
    : html;
  for (let i = 0; i < messages.length; i++) {
    const m = messages[i];
    if (!m || m.role === 'system' || m.role === 'tool') continue;
    const kind = m.meta?.kind;
    if (kind === 'compaction') continue;
    if (m.meta?.bus_event === true || kind === 'result') continue;
    const time = fmtTime(m.ts);
    if (m.role === 'user') { nodes.push(stamp(userMessage(m.content || '', time), m.ts)); continue; }
    if (m.role !== 'assistant') continue;
    const card = m.meta?.card;
    if (m.meta?.kind === 'card' && card && typeof card === 'object'
        && (card.type === 'question' || card.type === 'error'
            || card.type === 'key_box' || card.type === 'key_share_approval'
            || card.type === 'mcp_approval')) {
      const userAfter = messages.slice(i + 1).some(next => next && next.role === 'user');
      nodes.push(stamp(cardArticle(m, detail, time, userAfter), m.ts));
      continue;
    }
    const names = (m.tool_calls || []).map(c => c.skill || c.name).filter(Boolean);
    nodes.push(stamp(assistantMessage(String(m.meta?.bot_id || detail.bot_id || ''), contentHtml(m.content), time, names), m.ts));
  }
  return nodes.join('');
}

function botFace(id, face) {
  const b = getBot(id);
  return b ? avatar(b, b.state, 'size-sm', { face }) : `<span class="face-letter" aria-hidden="true">${escapeHTML(String(id || '?').slice(0, 1).toUpperCase())}</span>`;
}
const pairFaces = (one, two) => `<span class="pair-faces">${botFace(one, 'left')}${botFace(two, 'right')}</span>`;
let exchangeRenderSeq = 0;
async function renderExchangeGroups(detail) {
  const seq = ++exchangeRenderSeq;
  document.querySelectorAll('#message-list [data-exchange-partner]').forEach(n => n.remove());
  const owner = detail && detail.kind === 'dm' ? detail.bot_id : null;
  const sid = currentConversation;
  if (!owner) return;
  let partners = [];
  try {
    const data = await getJson(`/api/bots/${encodeURIComponent(owner)}/exchanges`);
    partners = (data && data.exchanges) || [];
  } catch { return; }
  if (seq !== exchangeRenderSeq || currentConversation !== sid || !partners.length) return;
  const list = $('#message-list');
  if (!list) return;
  list.querySelectorAll('[data-exchange-partner]').forEach(n => n.remove());
  const oldestFirst = [...partners].sort((a, b) => String(a?.last_ts || '').localeCompare(String(b?.last_ts || '')));
  for (const p of oldestFirst) {
    if (!p || !p.partner) continue;
    if (p.partner === owner) continue;
    const name = peerDisplayName(p.partner);
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'exchange-group';
    btn.dataset.exchangeOwner = owner;
    btn.dataset.exchangePartner = p.partner;
    btn.setAttribute('aria-label', `${p.count} tin nhắn với ${name}`);
    const when = p.last_ts
      ? `<time class="exchange-group-time" datetime="${escapeHTML(String(p.last_ts))}">${escapeHTML(fmtTime(p.last_ts))}</time>`
      : '';
    btn.innerHTML = `${pairFaces(owner, p.partner)}<span><strong>${escapeHTML(String(p.count))} tin nhắn</strong> với ${escapeHTML(name)}</span>${when}`;
    btn.addEventListener('click', () => openExchangeModal(owner, p.partner));
    const lastTs = String(p.last_ts || '');
    let before = null;
    if (lastTs) {
      for (const child of list.children) {
        const ts = child.getAttribute && child.getAttribute('data-ts');
        if (ts && ts > lastTs) { before = child; break; }
      }
    }
    if (before) list.insertBefore(btn, before); else list.append(btn);
  }
  if (atEnd) toBottom(true);
}
async function openExchangeModal(ownerId, partnerId) {
  const owner = getBot(ownerId) || { id: ownerId, name: ownerId };
  const partner = getBot(partnerId) || { id: partnerId, name: partnerId };
  $('#exchange-modal-title').innerHTML = `${pairFaces(owner.id, partner.id)}<span>${escapeHTML(owner.name)}</span><span class="exchange-vs" aria-hidden="true">\u21c4</span><span>${escapeHTML(partner.name)}</span>`;
  const body = $('#exchange-modal-body');
  const dialog = $('#exchange-modal');
  if (!body || !dialog) return;
  body.innerHTML = '<p class="exchange-loading">Đang tải hội thoại…</p>';
  dialog.showModal();
  let thread = [];
  try {
    const data = await getJson(`/api/bots/${encodeURIComponent(ownerId)}/exchanges/${encodeURIComponent(partnerId)}`);
    thread = (data && data.messages) || [];
  } catch (err) {
    body.innerHTML = `<p class="exchange-error">${escapeHTML(err.message || 'Không tải được.')}</p>`;
    return;
  }
  if (!thread.length) {
    body.innerHTML = '<p class="exchange-empty">Chưa có tin nhắn nào được ghi.</p>';
    return;
  }
  const EXCHANGE_VISIBLE_LIMIT = 3;
  const visible = thread.slice(-EXCHANGE_VISIBLE_LIMIT);
  const hiddenCount = Math.max(0, thread.length - visible.length);
  const hiddenNote = hiddenCount > 0
    ? `<p class="exchange-hidden-note">Chỉ hiện ${EXCHANGE_VISIBLE_LIMIT} tin gần nhất (ẩn ${hiddenCount} tin cũ hơn).</p>`
    : '';
  body.innerHTML = hiddenNote + visible.map(row => {
    const author = row.author || row.sender;
    const b = getBot(author) || { id: author, name: author };
    const side = author === ownerId ? 'owner' : 'partner';
    return `<div class="exchange-row is-${side}"><header><span>${escapeHTML(b.name || author)}</span><time>${fmtTime(row.ts)}</time></header><div class="exchange-bubble markdown-body">${contentHtml(row.content || '')}</div></div>`;
  }).join('');
  const scrollLatest = () => {
    dialog.scrollTop = dialog.scrollHeight;
    body.scrollTop = body.scrollHeight;
    body.lastElementChild?.scrollIntoView?.({ block: 'end' });
  };
  scrollLatest();
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(scrollLatest);
}

function conversationBots(convId) {
  const parts = convParts(convId);
  if (!parts) return [...bots];
  if (parts.kind === 'dm') {
    const b = getBot(parts.bot_id);
    return b ? [b] : [];
  }
  const g = groups.find(x => x.id === parts.group_id);
  return g ? g.bots.map(id => getBot(id)).filter(Boolean) : [];
}
function activeGroupForConv(convId) {
  const parts = convParts(convId);
  if (!parts || parts.kind !== 'group') return null;
  return groups.find(x => x.id === parts.group_id) || null;
}
function resolveTurnRecipient(convId, text, preferredBotId) {
  const parts = convParts(convId);
  if (parts?.kind === 'dm') return parts.bot_id;
  if (parts?.kind === 'group') {
    const members = conversationBots(convId);
    const active = members.filter(b => b.state !== 'offline');
    const activeIds = new Set(active.map(b => b.id));
    const raw = String(text || '');
    const rx = /@([a-z0-9]+(?:-[a-z0-9]+)*)/gi;
    let hit;
    while ((hit = rx.exec(raw)) !== null) {
      const id = hit[1].toLowerCase();
      if (activeIds.has(id)) return id;
    }
    if (preferredBotId && activeIds.has(preferredBotId) && !raw.trim()) return preferredBotId;
    return active[0]?.id || members[0]?.id || preferredBotId || bots[0]?.id || '';
  }
  return preferredBotId || selectedBot || bots[0]?.id || '';
}

function answerCardLabel(label, button) {
  label = String(label || '').trim();
  if (!label || !currentConversation || runs.has(currentConversation)) return false;
  if (button) button.disabled = true;
  const botId = String(button?.dataset?.cardBot || '') || selectedBot;
  const group = activeGroupForConv(currentConversation);
  let outgoing = label;
  if (group && botId && group.bots.includes(botId)) {
    const already = new RegExp(`@${botId.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![a-z0-9-])`, 'i').test(label);
    if (!already) outgoing = `@${botId} ${label}`;
  }
  void Promise.resolve(sendTurn(outgoing, botId)).then(
    ok => { if (!ok && button) button.disabled = false; },
    () => { if (button) button.disabled = false; });
  return true;
}
async function decidePrivateFollowup(pendingId, revision, choice, button) {
  const rev = Number(revision);
  const conversationId = currentConversation;
  const parts = convParts(conversationId);
  if (!pendingId || !Number.isInteger(rev) || !choice
      || !conversationId || !parts || parts.kind !== 'dm' || runs.has(conversationId)) return false;
  const key = `${pendingId}:${String(rev)}`;
  const group = button ? [...button.closest('.card-choices')?.querySelectorAll('.card-choice') || []] : [];
  group.forEach(b => { b.disabled = true; });
  try {
    await postJson(`/api/bots/${encodeURIComponent(parts.bot_id)}/dm/private-followup`,
      { pending_id: pendingId, revision: rev, choice });
  } catch (err) {
    group.forEach(b => { b.disabled = false; });
    toast('Không gửi được lựa chọn: ' + (err.message || err));
    return false;
  }
  decidedConsents.add(key);
  try {
    const fresh = await getJson(`/api/bots/${encodeURIComponent(parts.bot_id)}/dm`);
    if (currentConversation === conversationId && fresh && Array.isArray(fresh.messages)) $('#message-list').innerHTML = renderTranscript(fresh);
  } catch {  }
  return true;
}

function updateComposer() {
  const group = activeGroupForConv(currentConversation);
  if (group) {
    const title = groupTitleOf(group.title);
    $('#composer-label-text').textContent = 'Gửi nhóm ' + title + ',';
    $('#message').placeholder = 'Viết vài dòng cho nhóm ' + title + '…';
    return;
  }
  const b = getBot(selectedBot) || bots[0];
  if (!b) return;
  $('#composer-label-text').textContent = 'Gửi ' + b.name + ',';
  $('#message').placeholder = 'Viết vài dòng cho ' + b.name + '…';
}
function saveHistory() { if (currentConversation && !runs.has(currentConversation)) histories.set(currentConversation, $('#message-list').innerHTML); }

function setDayDivider(detail) {
  const el = document.querySelector('.day-divider');
  if (!el) return;
  if (detail && detail.kind === 'group') {
    const g = groups.find(x => x.id === detail.group_id);
    const rawTitle = (typeof detail.title === 'string' && detail.title.trim()) ? detail.title.trim() : (g && g.title ? g.title : '');
    const memberIds = Array.isArray(detail.bots) && detail.bots.length ? detail.bots : (g?.bots || []);
    const names = memberIds.map(id => getBot(id)?.name || id).filter(Boolean);
    if (rawTitle && names.length) { el.textContent = `${rawTitle} · ${names.join(', ')}`; return; }
    if (rawTitle) { el.textContent = rawTitle; return; }
    if (names.length) { el.textContent = `Hội thoại chung · ${names.join(', ')}`; return; }
    el.textContent = 'Hôm nay, một khởi đầu mới';
    return;
  }
  const b = detail && detail.kind !== 'group' ? getBot(detail.bot_id || selectedBot) : null;
  const desc = b && typeof b.description === 'string' ? b.description.trim() : '';
  el.textContent = desc || 'Hôm nay, một khởi đầu mới';
}

let loadedConversation = '', atEnd = true;
function stayInConversation() { if (loadedConversation === currentConversation) nextChatNav(); }
async function loadConversation(id, botId) {
  const parts = convParts(id);
  if (!parts) return;
  if (window.ThycaRouter?.currentPage() === 'chat') {
    ThycaRouter.updateCurrent({ search: parts.kind === 'group'
      ? '?g=' + encodeURIComponent(parts.group_id)
      : '?bot=' + encodeURIComponent(parts.bot_id), hash: '' });
  }
  if (currentConversation === id && (runs.has(id) || loadedConversation === id)) {
    stayInConversation();
    updateComposer();
    updateCards();
    return;
  }
  const prevOpen = openGroupForView();
  const prevOpenIds = prevOpen && (parts.kind !== 'group' || prevOpen.id !== parts.group_id) ? [...prevOpen.bots] : [];
  stopLab();
  if (activeGroup && !runs.has(groupKey(activeGroup.id))) setGroupActivity(null);
  saveHistory();
  currentConversation = id;
  loadedConversation = '';
  if (botId && getBot(botId)) selectedBot = botId;
  else if (parts.kind === 'group') {
    const g = groups.find(x => x.id === parts.group_id);
    const primary = primaryGroupBotId(g);
    if (primary && getBot(primary)) selectedBot = primary;
  }
  const nav = nextChatNav();
  updateComposer();
  updateCards();
  markReturningBots(prevOpenIds);
  $('#chat-title').textContent = '…';
  try {
    const detail = await getJson(convDetailUrl(id));
    if (nav !== chatNavCurrent() || currentConversation !== id) return;
    const group = detail.kind === 'group';
    const groupTitle = groupTitleOf(detail.title);
    $('#chat-title').textContent = group ? groupTitle : ((getBot(detail.bot_id || selectedBot) || {}).name || 'Thyca');
    $('#conversation-eyebrow').textContent = group ? groupTitle : 'Sổ trò chuyện · ' + ((getBot(detail.bot_id || selectedBot) || {}).name || 'Thyca');
    setDayDivider(detail);
    if (detail.bot_id && getBot(detail.bot_id)) selectedBot = detail.bot_id;
    else if (group && Array.isArray(detail.bots) && detail.bots.length) {
      const activeMember = detail.bots.find(bid => { const m = getBot(bid); return m && m.state !== 'offline'; }) || detail.bots[0];
      if (activeMember && getBot(activeMember)) selectedBot = activeMember;
    }
    $('#message-list').innerHTML = renderTranscript(detail);
    loadedConversation = id;
    void renderExchangeGroups(detail);
    void hydrateKeyBoxStates(detail);
    if (detail.running) followRunningTurn(id);
  } catch (err) {
    if (nav !== chatNavCurrent() || currentConversation !== id) return;
    $('#message-list').innerHTML = `<article class="conversation-empty"><h2>Không tải được cuộc trò chuyện</h2><p>${escapeHTML(err.message)}</p></article>`;
  }
  updateComposer();
  if (nav !== chatNavCurrent()) return;
  updateCards();
  busy(runs.has(id)); toBottom(true);
}

async function selectBot(id) {
  const b = getBot(id); if (!b) return;
  if (window.ThycaRouter?.currentPage() === 'chat') ThycaRouter.updateCurrent({ search: '?bot=' + encodeURIComponent(id), hash: '' });
  if (selectedBot === id && currentConversation === dmKey(id)) { stayInConversation(); return; }
  const nav = nextChatNav();
  try {
    const detail = await getJson(`/api/bots/${encodeURIComponent(id)}/dm`);
    if (nav !== chatNavCurrent()) return;
    const prevOpen = openGroupForView();
    const prevOpenIds = prevOpen ? [...prevOpen.bots] : [];
    const key = dmKey(detail.bot_id || id);
    saveHistory(); currentConversation = key; selectedBot = id; loadedConversation = key;
    updateComposer();
    if (nav !== chatNavCurrent()) return;
    $('#chat-title').textContent = b.name;
    $('#conversation-eyebrow').textContent = 'Sổ trò chuyện · ' + b.name;
    setDayDivider(detail);
    $('#message-list').innerHTML = renderTranscript(detail);
    void renderExchangeGroups(detail);
    void hydrateKeyBoxStates(detail);
    if (detail.running) followRunningTurn(key);
    updateCards();
    markReturningBots(prevOpenIds);
    busy(runs.has(key)); toBottom(true);
  } catch (err) {
    if (nav !== chatNavCurrent()) return;
    toast('Không mở được phiên với ' + b.name + ': ' + err.message);
  }
}

function isNearBottom() { const e = $('#conversation-scroll'); return e.scrollHeight - e.scrollTop - e.clientHeight < 100; }
function toBottom(force = false) { const e = $('#conversation-scroll'); if (force || isNearBottom()) e.scrollTop = e.scrollHeight; }
function busy(value) { $('#send-message').hidden = value; $('#stop-button').hidden = !value; $('#message-list').setAttribute('aria-busy', String(value)); settlePerch(); }

const TURN_LISTENING_BYLINE = 'đang lắng nghe';
const TURN_LISTENING_TEXT = 'Mình đang đọc lời nhắn của bạn…';

async function sendTurn(text, botId = selectedBot, { retry = false } = {}) {
  if (runs.has(currentConversation) || !currentConversation) return false;
  const parts = convParts(currentConversation);
  const isGroup = parts?.kind === 'group';
  const resolvedId = resolveTurnRecipient(currentConversation, text, botId);
  const b = isGroup
    ? (getBot(resolvedId) || conversationBots(currentConversation)[0] || getBot(botId) || bots[0])
    : (getBot(botId) || getBot(resolvedId) || bots[0]);
  if (!b) return false;
  if (isGroup) {
    const members = conversationBots(currentConversation);
    if (members.length && members.every(m => m.state === 'offline')) {
      toast('Tất cả bot trong nhóm đang offline. Khôi phục kết nối trước khi gửi.');
      return false;
    }
    if (!members.length && b.state === 'offline') {
      toast(b.name + ' đang offline. Khôi phục kết nối trước khi gửi.');
      return false;
    }
  } else if (b.state === 'offline') {
    toast(b.name + ' đang offline. Khôi phục kết nối trước khi gửi.');
    return false;
  }
  stopLab();
  const now = fmtTime();
  const list = $('#message-list');
  list.querySelector('.conversation-empty')?.remove();
  if (text && !retry) list.insertAdjacentHTML('beforeend', userMessage(text, now));
  const node = document.createElement('article'); node.className = 'message-assistant running-response'; node.dataset.bot = b.id;
  node.innerHTML = `<header class="message-byline"><span>${escapeHTML(b.name)}</span><time>${TURN_LISTENING_BYLINE}</time></header><div class="live-copy"><p class="live-message">${dots}<span>${TURN_LISTENING_TEXT}</span></p></div>`;
  list.append(node);
  const token = { botId: b.id, conversationId: currentConversation, start: Date.now(), node, text: text || '', phase: 'waiting', timers: [], tools: [], participants: new Set([b.id]), rootAdopted: false };
  runs.set(token.conversationId, token); run = token; busy(true); toBottom(true);
  clearLiveCalls(b, token.conversationId); updateCard(b);
  setState(b.id, 'waiting', 'Mình đang đọc yêu cầu\nvà ghi nhận những điều bạn cần.', 0);
  token.interval = setInterval(() => {
    if (runs.get(token.conversationId) !== token) { clearInterval(token.interval); return; }
    const cur = getBot(token.botId);
    if (!cur) return;
    cur.elapsed = Math.floor((Date.now() - token.start) / 1000);
    updateCard(cur);
  }, 1000);

  const body = { text, retry };
  try {
    const res = await fetch(convDoorUrl(token.conversationId, 'turn/stream'), {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    });
    if (!res.ok) {
      let msg = `HTTP ${res.status}`; try { msg = (await res.json()).error || msg; } catch {}
      throw Object.assign(new Error(msg), { status: res.status });
    }
    await readNdjson(res.body, ev => handleStreamEvent(token, ev));
    if (runs.get(token.conversationId) === token && token.phase !== 'settled') finishTurn(token);
  } catch (err) {
    if (runs.get(token.conversationId) === token) { token.phase = 'settled'; cancelTurn(token, 'Lượt trả lời gặp lỗi: ' + err.message, 'gặp lỗi'); setState(token.botId, 'error'); }
  }
  return true;
}

async function readNdjson(stream, onEvent) {
  const reader = stream.getReader(), decoder = new TextDecoder();
  let buf = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const lines = buf.split('\n'); buf = lines.pop();
    for (const line of lines) { const s = line.trim(); if (s) { try { onEvent(JSON.parse(s)); } catch {} } }
  }
  const s = buf.trim(); if (s) { try { onEvent(JSON.parse(s)); } catch {} }
}

function adoptTokenResponder(token, nextBotId) {
  if (!nextBotId || token.rootAdopted) return;
  token.rootAdopted = true;
  const prevId = token.botId;
  if (nextBotId === prevId) return;
  token.botId = nextBotId;
  if (token.participants) token.participants.add(nextBotId);
  const prevBot = getBot(prevId);
  const nextBot = getBot(nextBotId);
  if (prevBot && !botHasRun(prevId)) {
    clearLiveCalls(prevBot, token.conversationId);
    setState(prevId, 'idle');
  }
  if (nextBot && token.node) {
    token.node.dataset.bot = nextBot.id;
    const byline = $('.message-byline span', token.node);
    if (byline) byline.textContent = nextBot.name;
  }
}

function liveStatusTextNode(token) {
  return token.node ? $('.live-message span:last-child', token.node) : null;
}

function renderTokenWaits(token) {
  const waits = token.waits || [];
  const timeNode = token.node && $('.message-byline time', token.node);
  const textNode = liveStatusTextNode(token);
  if (!waits.length) {
    if (token.phase === 'working' && timeNode) timeNode.textContent = 'đang làm việc';
    if (textNode && token.waitSavedText != null) textNode.textContent = token.waitSavedText;
    token.waitSavedText = null;
    return;
  }
  const last = waits[waits.length - 1];
  const busyBot = getBot(last.botId), askerBot = getBot(last.askedBy);
  const busyName = busyBot ? busyBot.name : last.botId;
  const askerName = askerBot ? askerBot.name : last.askedBy;
  if (timeNode) timeNode.textContent = last.askedBy === token.botId
    ? `đang chờ ${busyName} (đang bận)`
    : `${askerName} đang chờ ${busyName} (đang bận)`;
  if (textNode) textNode.textContent = `${askerName} đang chờ ${busyName} (đang bận)…`;
}

function handleStreamEvent(token, ev) {
  if (!token || token.superseded) return;
  const type = ev.type;
  if (type === 'turn.queued') {
    if (!ev.bot_id) return;
    const busyBot = getBot(ev.bot_id);
    if (!ev.asked_by) {
      adoptTokenResponder(token, ev.bot_id);
      token.userWaitBot = ev.bot_id;
      setState(ev.bot_id, 'working');
      const timeNode = token.node && $('.message-byline time', token.node);
      if (timeNode) timeNode.textContent = 'đang bận việc khác';
      const textNode = liveStatusTextNode(token);
      if (textNode) textNode.textContent = `${busyBot ? busyBot.name : ev.bot_id} đang làm việc khác, xong sẽ tới bạn…`;
    } else {
      const waits = token.waits || (token.waits = []);
      if (!waits.length) {
        const textNode = liveStatusTextNode(token);
        token.waitSavedText = textNode ? textNode.textContent : null;
      }
      waits.push({ botId: ev.bot_id, askedBy: ev.asked_by });
      renderTokenWaits(token);
    }
    return;
  }
  if (type === 'turn.accepted' && ev.bot_id) {
    if (token.userWaitBot === ev.bot_id) {
      token.userWaitBot = null;
      const timeNode = token.node && $('.message-byline time', token.node);
      if (timeNode) timeNode.textContent = TURN_LISTENING_BYLINE;
      const textNode = liveStatusTextNode(token);
      if (textNode) textNode.textContent = TURN_LISTENING_TEXT;
    }
    if (token.waits && token.waits.length) {
      const idx = token.waits.findIndex(w => w.botId === ev.bot_id);
      if (idx !== -1) {
        token.waits.splice(idx, 1);
        renderTokenWaits(token);
      }
    }
  } else if (type === 'llm.started' && ev.bot_id && token.waits && token.waits.length) {
    const kept = token.waits.filter(w => w.askedBy !== ev.bot_id);
    if (kept.length !== token.waits.length) {
      token.waits = kept;
      renderTokenWaits(token);
    }
  }
  if (type === 'turn.accepted' && ev.bot_id) adoptTokenResponder(token, ev.bot_id);
  const botId = ev.bot_id || token.botId;
  const participants = token.participants || (token.participants = new Set([token.botId].filter(Boolean)));
  if (botId) participants.add(botId);
  const fb = getBot(botId);
  const liveCopy = $('.live-copy', token.node);
  const own = botId === token.botId;
  switch (type) {
    case 'turn.accepted':
      setState(botId, 'waiting');
      if (fb) {
        const accepted = token.acceptedBots || (token.acceptedBots = new Set());
        if (!accepted.has(botId)) { clearLiveCalls(fb, token.conversationId); accepted.add(botId); }
        updateCard(fb);
      }
      break;
    case 'llm.started':
      if (own) {
        if (token.mdBuf) token.needRoundBreak = true;
        token.phase = 'thinking';
        $('.message-byline time', token.node).textContent = 'đang suy nghĩ';
      }
      setState(botId, 'thinking');
      break;
    case 'llm.thinking':
      if (!fb || fb.state !== 'thinking' || fb.mentioned) setState(botId, 'thinking');
      break;
    case 'tool.started': case 'skill.started': {
      if (own) {
        token.phase = 'working'; token.tools.push(ev.name || 'tool');
        $('.message-byline time', token.node).textContent = 'đang làm việc';
        if (token.waits?.length) renderTokenWaits(token);
      }
      const kind = type === 'skill.started' ? 'skill' : 'tool';
      setState(botId, 'working', `Đang gọi ${ev.name || 'tool'}`);
      if (fb) {
        liveCallStarted(fb, { kind, name: ev.name || 'tool', call_id: ev.call_id, invocation_id: ev.invocation_id, turn: token, conversation: token.conversationId });
        updateCard(fb);
      }
      break;
    }
    case 'tool.finished': case 'skill.finished': {
      const finKind = type === 'skill.finished' ? 'skill' : 'tool';
      if (fb) {
        liveCallFinished(fb, ev.call_id,
          { kind: finKind, name: ev.name || undefined, invocation_id: ev.invocation_id, turn: token, conversation: token.conversationId });
        const remaining = liveCallsForWindow(fb, token.conversationId);
        setState(botId, remaining.length ? 'working' : 'thinking');
        updateCard(fb);
      } else setState(botId, 'thinking');
      if (/^bot_(create|pause|delete|restore|edit_card)$/.test(ev.name || '')) scheduleRosterSync();
      if (/^(memory_(task|forget)|task_open|bot_(delegate|send))$/.test(ev.name || '')) void loadWork();
      break;
    }
    case 'llm.finished':
      if (own) { const p = token.node && $('.stream-text', token.node);
        if (p && token.mdBuf) { p.innerHTML = contentHtml(token.mdBuf); if (token.caret) p.append(token.caret); } }
      break;
    case 'llm.content': {
      if (!fb || fb.state !== 'writing' || fb.mentioned) setState(botId, 'writing');
      if (!own) break;
      const delta = ev.delta || '';
      const sep = token.needRoundBreak && delta ? '\n\n' : '';
      if (sep) token.needRoundBreak = false;
      token.phase = 'writing';
      token.mdBuf = (token.mdBuf || '') + sep + delta;
      if (token.conversationId === currentConversation) {
        $('.message-byline time', token.node).textContent = 'đang viết';
        let p = $('.stream-text', liveCopy);
        if (!p) {
          p = document.createElement('div'); p.className = 'stream-text markdown-body';
          token.caret = document.createElement('span'); token.caret.className = 'streaming-caret';
          p.append(token.caret); liveCopy.replaceChildren(p);
        }
        p.insertBefore(document.createTextNode(sep + delta), token.caret);
        toBottom();
      }
      break;
    }
    case 'turn.completed': token.phase = 'settled'; if (fb) { clearLiveCalls(fb, token.conversationId); updateCard(fb); } finishTurn(token, ev.detail); break;
    case 'turn.cancelled': token.phase = 'settled'; if (fb) { clearLiveCalls(fb, token.conversationId); updateCard(fb); } cancelTurn(token, 'Đã dừng lượt trả lời.', 'đã dừng'); setState(botId, 'idle'); break;
    case 'turn.failed': token.phase = 'settled'; if (fb) { clearLiveCalls(fb, token.conversationId); updateCard(fb); } cancelTurn(token, ev.message || 'Lượt trả lời gặp lỗi.', 'gặp lỗi'); setState(botId, 'error'); break;
    case 'llm.retry': toast(`Đang thử lại (${ev.attempt}/${ev.max_attempts})…`); break;
  }
  const group = groups.find(g => groupKey(g.id) === token.conversationId);
  const terminal = ['turn.completed', 'turn.cancelled', 'turn.failed'].includes(ev.type);
  const recordPeer = (peerId) => {
    if (!peerId || peerId === token.botId || !getBot(peerId)) return;
    const peers = token.peerIds || (token.peerIds = []);
    if (peers.includes(peerId)) return;
    peers.push(peerId);
    setPeerExchange({ a: token.botId, b: peers[0], peers: [...peers], sender: peers[0] });
  };
  if (group && !terminal) {
    const inGroup = Boolean(ev.bot_id && group.bots.includes(ev.bot_id));
    const wantSpeaker = ev.type === 'llm.content' && inGroup ? ev.bot_id : null;
    const shouldHuddle = inGroup && ['turn.accepted', 'turn.started', 'llm.started', 'llm.thinking', 'tool.started', 'skill.started'].includes(ev.type);
    if (wantSpeaker) {
      if (activeGroup?.id !== group.id || activeGroup.speaker !== wantSpeaker) setGroupActivity(group.id, wantSpeaker);
    } else if (shouldHuddle) {
      if (activeGroup?.id !== group.id || (activeGroup.speaker !== null && activeGroup.speaker === ev.bot_id)) setGroupActivity(group.id, null);
    } else if (!inGroup) {
      recordPeer(ev.bot_id);
    }
  } else if (!group && !terminal) {
    recordPeer(ev.bot_id);
  }
}

function cleanupTurnParticipants(token) {
  const ids = new Set([token.botId, ...(token.participants || [])].filter(Boolean));
  ids.forEach(id => {
    const b = getBot(id);
    if (!b) return;
    clearLiveCalls(b, token.conversationId);
    if (id !== token.botId && !botHasRun(id) && !['offline', 'error', 'idle', 'done'].includes(b.state)) {
      setState(id, 'idle');
    } else {
      updateCard(b);
    }
  });
}

function reconcileTeamAfterRefresh(prevGroupKey) {
  if (groups.map(g => g.id).join(',') !== prevGroupKey) renderTeam();
  else updateCards();
  void loadWork();
}

async function finishTurn(token, detail) {
  clearInterval(token.interval);
  runs.delete(token.conversationId);
  if (run === token) run = [...runs.values()].at(-1) || null;
  cleanupTurnParticipants(token);
  const parts = convParts(token.conversationId);
  if (parts?.kind === 'group') {
    if (activeGroup?.id === parts.group_id) setGroupActivity(null);
    if (token.peerIds?.length) setPeerExchange(null);
  } else setPeerExchange(null);
  busy(runs.has(currentConversation));
  let needsClarify = false;
  if (currentConversation === token.conversationId) {
    try {
      const fresh = detail && detail.messages ? detail : await getJson(convDetailUrl(token.conversationId));
      if (currentConversation === token.conversationId) {
        $('#message-list').innerHTML = renderTranscript(fresh);
        void renderExchangeGroups(fresh);
        void hydrateKeyBoxStates(fresh);
      }
      const tail = Array.isArray(fresh?.messages) ? fresh.messages.at(-1) : null;
      needsClarify = Boolean(tail && tail.role !== 'user' && tail.meta?.card?.type === 'question');
    } catch {  }
  }
  setState(token.botId, needsClarify ? 'confused' : 'done', needsClarify ? 'Cần bạn chọn hướng hoặc trả lời câu hỏi.' : 'Đã hoàn tất.\nPhản hồi đã được gửi vào hội thoại.');
  const prevGroupKey = groups.map(g => g.id).join(',');
  refreshConversations().then(() => reconcileTeamAfterRefresh(prevGroupKey)).catch(() => {});
  announce(getBot(token.botId)?.name + ' đã hoàn tất.');
  drainPendingToolWake(token.conversationId);
}

function cancelTurn(token, message, byline) {
  clearInterval(token.interval);
  runs.delete(token.conversationId);
  pendingToolWakes.delete(token.conversationId);
  if (run === token) run = [...runs.values()].at(-1) || null;
  cleanupTurnParticipants(token);
  const parts = convParts(token.conversationId);
  if (parts?.kind === 'group') {
    if (activeGroup?.id === parts.group_id) setGroupActivity(null);
    if (token.peerIds?.length) setPeerExchange(null);
  } else setPeerExchange(null);
  busy(runs.has(currentConversation));
  const t = $('.message-byline time', token.node); if (t) t.textContent = byline;
  $('.streaming-caret', token.node)?.remove();
  $('.live-message .dots', token.node)?.closest('.live-message').remove();
  const copy = $('.live-copy', token.node);
  if (copy) { const note = document.createElement('p'); note.className = 'stream-interruption'; note.textContent = message; copy.append(note); }
  const prevGroupKey = groups.map(g => g.id).join(',');
  refreshConversations().then(() => reconcileTeamAfterRefresh(prevGroupKey)).catch(() => {});
}

async function stopRun() {
  const token = runs.get(currentConversation) || run; if (!token) return false;
  try { await fetch(convDoorUrl(token.conversationId, 'turn/cancel'), { method: 'POST' }); }
  catch { token.phase = 'settled'; cancelTurn(token, 'Đã dừng lượt trả lời.', 'đã dừng'); setState(token.botId, 'idle'); }
  announce('Đã dừng.'); return true;
}

function followRunningTurn(conversationId) {
  const prev = runs.get(conversationId);
  if (prev && prev.phase !== 'settled') {
    $('#message-list').append(prev.node);
    if (prev.mdBuf) {
      const copy = $('.live-copy', prev.node);
      const text = document.createElement('div');
      text.className = 'stream-text markdown-body';
      text.textContent = prev.mdBuf;
      prev.caret = document.createElement('span');
      prev.caret.className = 'streaming-caret';
      text.append(prev.caret); copy.replaceChildren(text);
    }
    run = prev; busy(true);
    return;
  }
  const node = document.createElement('article'); node.className = 'message-assistant running-response';
  const parts = convParts(conversationId);
  const b = parts?.kind === 'dm'
    ? (getBot(parts.bot_id) || getBot(selectedBot) || bots[0])
    : (getBot(resolveTurnRecipient(conversationId, '', selectedBot)) || getBot(selectedBot) || bots[0]);
  if (b) node.dataset.bot = b.id;
  node.innerHTML = `<header class="message-byline"><span>${b ? escapeHTML(b.name) : 'Thyca'}</span><time>đang chạy</time></header><div class="live-copy"><p class="live-message">${dots}<span>Đang theo lượt trả lời hiện tại…</span></p></div>`;
  $('#message-list').append(node);
  const token = { botId: b?.id || '', conversationId, start: Date.now(), node, phase: 'following', timers: [], tools: [], participants: new Set(b ? [b.id] : []), rootAdopted: false };
  runs.set(conversationId, token); run = token; busy(true);
  token.interval = setInterval(() => {
    if (runs.get(conversationId) !== token) { clearInterval(token.interval); return; }
    const cur = getBot(token.botId);
    if (!cur) return;
    cur.elapsed = Math.floor((Date.now() - token.start) / 1000);
    updateCard(cur);
  }, 1000);
  fetch(convDoorUrl(conversationId, 'turn/stream'))
    .then(res => res.ok ? readNdjson(res.body, ev => handleStreamEvent(token, ev)) : Promise.reject(new Error('HTTP ' + res.status)))
    .then(() => { if (runs.get(conversationId) === token && token.phase !== 'settled') finishTurn(token); })
    .catch(() => { if (runs.get(conversationId) === token) finishTurn(token); });
}

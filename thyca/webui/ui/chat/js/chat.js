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

const decidedConsents = new Set();
function consentKeyOf(card) {
  const pf = card && typeof card === 'object' ? card.private_followup : null;
  if (!pf || typeof pf !== 'object' || !pf.pending_id) return '';
  return `${pf.pending_id}:${String(pf.revision ?? '')}`;
}
const CARD_RENDERERS = { question: renderQuestionCard, error: renderErrorCard, key_box: renderKeyBoxCard, key_share_approval: renderKeyShareCard, mcp_approval: renderMcpApprovalCard };
function cardArticle(m, detail, time, userAfter) {
  const card = m.meta.card;
  const botId = String(m.meta?.bot_id || detail.bot_id || '');
  const names = (m.tool_calls || []).map(c => c.skill || c.name).filter(Boolean);
  const answered = userAfter || (consentKeyOf(card) && decidedConsents.has(consentKeyOf(card)));
  const render = CARD_RENDERERS[card.type] || renderQuestionCard;
  const body = render(card, botId, answered);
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
    if (m.meta?.kind === 'card' && card && typeof card === 'object' && CARD_RENDERERS[card.type]) {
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

/** The line under the name: an open card first, then a bot that is waited for, then what the turn said itself. */
function showLiveText(token, own) {
  const textNode = liveStatusTextNode(token);
  if (own) token.liveText = own;
  if (!textNode) return;
  token.liveText ??= textNode.textContent;
  const wait = token.waits?.at(-1);
  textNode.textContent = tokenHasOpenCommands(token) ? COMMAND_WAIT_TEXT
    : wait ? `${peerDisplayName(wait.askedBy)} đang chờ ${peerDisplayName(wait.botId)} (đang bận)…` : token.liveText;
}

function renderTokenWaits(token) {
  const waits = token.waits || [];
  showLiveText(token);
  const timeNode = token.node && $('.message-byline time', token.node);
  if (!waits.length) {
    if (token.phase === 'working' && timeNode) timeNode.textContent = tokenHasOpenCommands(token) ? 'đang chờ bạn duyệt' : 'đang làm việc';
    return;
  }
  const last = waits[waits.length - 1];
  const busyBot = getBot(last.botId), askerBot = getBot(last.askedBy);
  const busyName = busyBot ? busyBot.name : last.botId;
  const askerName = askerBot ? askerBot.name : last.askedBy;
  if (timeNode) timeNode.textContent = tokenHasOpenCommands(token) ? 'đang chờ bạn duyệt' : last.askedBy === token.botId
    ? `đang chờ ${busyName} (đang bận)`
    : `${askerName} đang chờ ${busyName} (đang bận)`;
}

function handleTurnWaitEvent(token, ev) {
  if (!ev.bot_id) return;
  if (ev.type === 'turn.dequeued') {
    const waits = token.waits || [];
    const idx = waits.findIndex(w => w.botId === ev.bot_id && w.askedBy === ev.asked_by);
    if (idx !== -1) waits.splice(idx, 1);
    renderTokenWaits(token);
    return;
  }
  const busyBot = getBot(ev.bot_id);
  if (!ev.asked_by) {
    adoptTokenResponder(token, ev.bot_id);
    token.userWaitBot = ev.bot_id;
    setState(ev.bot_id, 'working');
    setTokenByline(token, 'đang bận việc khác');
    showLiveText(token, `${busyBot ? busyBot.name : ev.bot_id} đang làm việc khác, xong sẽ tới bạn…`);
  } else {
    const waits = token.waits || (token.waits = []);
    waits.push({ botId: ev.bot_id, askedBy: ev.asked_by });
    renderTokenWaits(token);
  }
}

function handleStreamEvent(token, ev) {
  if (!token || token.superseded) return;
  const type = ev.type;
  if (type === 'turn.queued' || type === 'turn.dequeued') {
    handleTurnWaitEvent(token, ev);
    return;
  }
  if (type === 'turn.accepted' && ev.bot_id && token.userWaitBot === ev.bot_id) {
    token.userWaitBot = null;
    setTokenByline(token, TURN_LISTENING_BYLINE);
    showLiveText(token, TURN_LISTENING_TEXT);
  }
  if (type === 'turn.accepted' && ev.bot_id) adoptTokenResponder(token, ev.bot_id);
  const botId = ev.bot_id || token.botId;
  const participants = token.participants || (token.participants = new Set([token.botId].filter(Boolean)));
  if (botId) participants.add(botId);
  const fb = getBot(botId);
  const liveCopy = $('.live-copy', token.node);
  const own = botId === token.botId;
  if (type === 'approval.requested') { openCommandCard(token, ev); return; }
  if (type === 'approval.closed') { closeCommandCard(String(ev.request_id || ''), String(ev.outcome || 'cancelled')); return; }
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
        setTokenByline(token, 'đang suy nghĩ');
      }
      if (!token.commandBots?.has(botId)) setState(botId, 'thinking');
      break;
    case 'llm.thinking':
      if (!token.commandBots?.has(botId) && (!fb || fb.state !== 'thinking' || fb.mentioned)) setState(botId, 'thinking');
      break;
    case 'tool.started': case 'skill.started': {
      if (own) {
        token.phase = 'working'; token.tools.push(ev.name || 'tool');
        setTokenByline(token, 'đang làm việc');
        if (token.waits?.length) renderTokenWaits(token);
      }
      const kind = type === 'skill.started' ? 'skill' : 'tool';
      if (token.commandBots?.has(botId)) setState(botId, 'waiting');
      else setState(botId, 'working', `Đang gọi ${ev.name || 'tool'}`);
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
        if (!token.commandBots?.has(botId)) setState(botId, remaining.length ? 'working' : 'thinking');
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
      if (!token.commandBots?.has(botId) && (!fb || fb.state !== 'writing' || fb.mentioned)) setState(botId, 'writing');
      if (!own) break;
      const delta = ev.delta || '';
      const sep = token.needRoundBreak && delta ? '\n\n' : '';
      if (sep) token.needRoundBreak = false;
      token.phase = 'writing';
      token.mdBuf = (token.mdBuf || '') + sep + delta;
      if (token.conversationId === currentConversation) {
        setTokenByline(token, 'đang viết');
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

function clearTokenCommandCards(token) {
  for (const reqId of [...(commandCardsByToken.get(token)?.keys() || [])]) {
    const entry = commandCards.get(reqId);
    commandCards.delete(reqId);
    if (entry) redrawCommandCard(entry, 'cancelled');
  }
  commandCardsByToken.delete(token);
}

async function finishTurn(token, detail) {
  clearTokenCommandCards(token);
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
  clearTokenCommandCards(token);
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

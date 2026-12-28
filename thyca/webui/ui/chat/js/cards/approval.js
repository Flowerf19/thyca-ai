'use strict';

const resolvedKeyRequests = new Map();
const resolvedShareRequests = new Map();
const resolvedMcpRequests = new Map();
const pendingToolWakes = new Map();
const cardClickActions = new Map();
const cardSubmitActions = new Map();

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
const redrawCard = (kind, reqId, html) => $$(`[data-${kind}-request-id]`).filter(card => card.dataset[`${kind}RequestId`] === reqId).forEach(card => { card.outerHTML = html; });

function parseKeyTargets(raw) {
  return String(raw || '').split(/[\s,]+/).map(s => s.trim()).filter(Boolean);
}

function cardRoot(form) {
  return form.closest('.user-card') || form;
}

function keyDescription(label, keyId) {
  return label && keyId && label !== keyId ? `“${label}” (${keyId})` : `“${label || keyId}”`;
}

function compactCard({ cls, attrs, ariaLabel, iconName = 'key', label, ok, text }) {
  const badgeIcon = ok ? icon('check') : '';
  return `<section class="user-card ${cls} is-resolved" ${attrs} aria-label="${escapeHTML(ariaLabel)}"><div class="card-compact"><span class="card-compact-label">${icon(iconName)}<span>${escapeHTML(label)}</span></span><span class="card-resolved ${ok ? 'is-ok' : 'is-denied'}">${badgeIcon}${escapeHTML(text)}</span></div></section>`;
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

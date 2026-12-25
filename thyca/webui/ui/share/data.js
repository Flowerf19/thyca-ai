'use strict';
const bots = [];
const groups = [];
let liveSeq = 0, run = null;
let selectedBot = '', motionPaused = false, toastTimer = null, rosterSyncTimer = null;
const reduced = matchMedia('(prefers-reduced-motion:reduce)');

function getBot(id) { return bots.find(b => b.id === id); }

function dmKey(botId) { return 'dm:' + botId; }
function groupKey(groupId) { return 'group:' + groupId; }
function convParts(key) {
  const text = String(key || '');
  if (text.startsWith('dm:') && text.length > 3) return { kind: 'dm', bot_id: text.slice(3) };
  if (text.startsWith('group:') && text.length > 6) return { kind: 'group', group_id: text.slice(6) };
  return null;
}
function convDetailUrl(key) {
  const parts = convParts(key);
  if (!parts) return null;
  return parts.kind === 'dm'
    ? `/api/bots/${encodeURIComponent(parts.bot_id)}/dm`
    : `/api/groups/${encodeURIComponent(parts.group_id)}`;
}
function convDoorUrl(key, suffix) {
  const parts = convParts(key);
  if (!parts) return null;
  const tail = suffix ? '/' + suffix : '';
  return parts.kind === 'dm'
    ? `/api/bots/${encodeURIComponent(parts.bot_id)}/dm${tail}`
    : `/api/groups/${encodeURIComponent(parts.group_id)}${tail}`;
}

const FAVORITE_KEY = 'thyca.favorites';
const GROUP_FAVORITE_KEY = 'thyca.groupFavorites';
function favoriteIdsFor(key) {
  try {
    const raw = JSON.parse(localStorage.getItem(key) || '[]');
    return new Set(Array.isArray(raw) ? raw.filter(x => typeof x === 'string') : []);
  } catch { return new Set(); }
}
function setFavoriteFor(key, id, favorite) {
  const ids = favoriteIdsFor(key);
  if (favorite) ids.add(id); else ids.delete(id);
  try { localStorage.setItem(key, JSON.stringify([...ids])); } catch {  }
}
function favoriteIds() { return favoriteIdsFor(FAVORITE_KEY); }
function botFavorite(cardId, system) {
  return system === true || favoriteIds().has(cardId);
}
function setBotFavorite(id, favorite) { setFavoriteFor(FAVORITE_KEY, id, favorite); }
function groupFavoriteIds() { return favoriteIdsFor(GROUP_FAVORITE_KEY); }
function setGroupFavorite(id, favorite) { setFavoriteFor(GROUP_FAVORITE_KEY, id, favorite); }

function groupTitleOf(title) {
  return typeof title === 'string' && title.trim() ? title.trim() : 'Nhóm chưa đặt tên';
}

async function getJson(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) {
    let message = `HTTP ${res.status}`, data = null;
    try { data = await res.json(); message = data.error || message; } catch {}
    const err = new Error(message);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return res.json();
}
const postJson = (url, payload) => getJson(url, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
});
const removeJson = (url) => getJson(url, { method: 'DELETE' });

function toast(text) {
  const el = $('#toast'); if (!el) return;
  el.textContent = text; el.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, 3300);
}
function announce(text) { const el = $('#announcer'); if (el) el.textContent = text; }

const STATE_MAP = { idle: 'idle', thinking: 'thinking', running: 'working', waiting: 'waiting', done: 'done', error: 'error', offline: 'offline' };

function botStateFrom(card) {
  if (card.status === 'paused') return 'offline';
  const st = String(card.agent_status?.state || 'idle');
  const kind = String(card.agent_status?.waiting_on?.kind || card.agent_status?.phase || '').toLowerCase();
  if (st === 'waiting' && (kind === 'user' || kind === 'private' || kind === 'private_followup')) return 'confused';
  const rid = card.agent_status?.room_id;
  if (typeof rid === 'string' && rid.startsWith('group-') && st === 'running') return 'group';
  return STATE_MAP[st] || 'idle';
}
function botActionSummary(card) {
  const ca = card.agent_status?.current_action;
  if (typeof ca === 'string') return ca;
  if (ca && typeof ca === 'object') return String(ca.name || ca.title || '');
  return '';
}
function botElapsed(card) {
  const at = Date.parse(card.agent_status?.since || '');
  return Number.isFinite(at) ? Math.max(0, Math.floor((Date.now() - at) / 1000)) : 0;
}

function botHasRun(id) {
  return typeof runs !== 'undefined' && [...runs.values()].some(t => t.botId === id);
}

function normalizeBot(card) {
  const seed = { id: card.id, system: card.system === true, avatar: card.avatar || null };
  const planet = planetFor(seed), color = planetColor(planet);
  return {
    id: card.id,
    name: card.name || card.id,
    role: card.role || '',
    description: card.description || '',
    color,
    planet,
    ringEnabled: ringEnabledFor(seed, planet),
    moonsEnabled: moonsEnabledFor(seed, planet),
    palette: AgentTheme.themeOf(color, themeMode()),
    state: botStateFrom(card),
    roomId: card.agent_status?.room_id || null,
    waitingOn: card.agent_status?.waiting_on || null,
    elapsed: botElapsed(card),
    summary: botActionSummary(card),
    capabilities: (card.skills || []).map(s => [s, '']),
    persona: String(card.persona || ''),
    memory: card.memory || null,
    tools: (card.tools || []).map(t => typeof t === 'string' ? { name: t, description: '' } : { name: t.name || '', description: t.description || '' }),
    conversations: [],
    favorite: botFavorite(card.id, card.system),
    system: card.system === true,
    model: card.model || null,
    bash: card.bash || '',
    schedule: card.schedule || null,
    mentioned: false, revision: 0,
    liveCalls: [],
  };
}
function wearPlanet(b, planet) {
  b.planet = planet;
  b.color = planetColor(planet);
  b.palette = AgentTheme.themeOf(b.color, themeMode());
}
function refreshAllBotPalettes() {
  bots.forEach(b => { b.palette = AgentTheme.themeOf(b.color, themeMode()); });
}

function currentChatWindow() {
  try {
    if (typeof currentConversation === 'undefined' || !currentConversation) return null;
    const router = typeof window !== 'undefined' ? window.ThycaRouter : null;
    if (router && typeof router.currentPage === 'function' && router.currentPage() !== 'chat') return null;
    return currentConversation;
  } catch { return null; }
}

function liveCallStarted(b, opts) {
  const { kind, name, call_id, conversation, turn, invocation_id } = opts || {};
  if (invocation_id && turn) {
    const seen = turn.seenInvocations || (turn.seenInvocations = new Set());
    const scope = `${b.id}\0${conversation}\0${invocation_id}`;
    if (seen.has(scope)) return null;
    seen.add(scope);
  }
  const entry = {
    key: `${String(kind || 'tool')}:${String(call_id ?? '')}:${++liveSeq}`,
    call_id: String(call_id ?? ''),
    invocation_id: invocation_id || null,
    turn: turn || null,
    kind: String(kind || 'tool') === 'skill' ? 'skill' : 'tool',
    name: String(name || 'tool'),
    conversation: conversation || null,
    seq: liveSeq,
  };
  b.liveCalls.push(entry);
  return entry;
}
function liveCallFinished(b, call_id, opts) {
  const { kind, name, conversation, turn, invocation_id } = opts || {};
  const id = String(call_id ?? '');
  if (!id) return null;
  const list = b.liveCalls || [];
  const candidates = list.filter(f =>
    (conversation == null || f.conversation === conversation)
    && (turn == null || f.turn === turn)
    && f.call_id === id
    && f.invocation_id === (invocation_id || null)
    && (kind == null || f.kind === kind)
    && (name == null || f.name === name));
  if (candidates.length !== 1) return null;
  return list.splice(list.indexOf(candidates[0]), 1)[0];
}
function clearLiveCalls(b, conversation) {
  if (!b || !b.liveCalls) return;
  if (conversation == null) b.liveCalls.splice(0, b.liveCalls.length);
  else {
    for (let i = b.liveCalls.length - 1; i >= 0; i--) {
      if (b.liveCalls[i].conversation === conversation) b.liveCalls.splice(i, 1);
    }
  }
}
function liveCallsForWindow(b, window) {
  if (!window) return [];
  return (b.liveCalls || []).filter(f => f.conversation === window);
}
function livePreviewGroups(b, window) {
  const grouped = new Map();
  for (const f of liveCallsForWindow(b, window)) {
    const key = `${f.kind}\0${f.name}`;
    const slot = grouped.get(key);
    if (slot) { slot.active += 1; if (f.seq > slot.seq) slot.seq = f.seq; }
    else grouped.set(key, { kind: f.kind, name: f.name, active: 1, seq: f.seq });
  }
  const groups = [...grouped.values()].sort((a, c) => c.seq - a.seq);
  return { shown: groups.slice(0, 2), extra: Math.max(0, groups.length - 2), total: groups.length };
}

async function loadRoster() {
  const payload = await getJson('/api/bots');
  bots.splice(0, bots.length, ...(payload.bots || []).map(normalizeBot));
  if (!getBot(selectedBot) && bots[0]) selectedBot = bots[0].id;
}

function dayText(when) {
  const midnight = time => new Date(time).setHours(0, 0, 0, 0), days = Math.round((midnight(when) - midnight(Date.now())) / 864e5);
  return { '-1': 'Hôm qua', 0: 'Hôm nay', 1: 'Ngày mai' }[days] || when.toLocaleDateString('vi-VN', { day: 'numeric', month: 'numeric' });
}
function conversationRow(conversation) {
  const day = conversation.updated_at ? dayText(new Date(conversation.updated_at)) : '';
  const turns = conversation.turns ? ` · ${conversation.turns} lượt` : '';
  const key = conversation.kind === 'dm' ? dmKey(conversation.bot_id) : groupKey(conversation.group_id);
  const label = conversation.kind === 'dm' ? ((getBot(conversation.bot_id) || {}).name || conversation.bot_id || 'Thyca') : groupTitleOf(conversation.title);
  return [key, label, day + turns];
}
async function refreshConversations() {
  const payload = await getJson('/api/conversations');
  const list = payload.conversations || [];
  const tsOf = s => { const t = Date.parse(s.updated_at || ''); return Number.isFinite(t) ? t : 0; };
  const prevById = new Map(groups.map(g => [g.id, g]));
  groups.splice(0, groups.length, ...list.filter(s => s.kind === 'group').map(s => {
    const live = (s.bots || []).filter(id => getBot(id));
    const prev = prevById.get(s.group_id);
    return {
      id: s.group_id,
      title: groupTitleOf(s.title),
      bots: live,
      subtitle: `${live.length} người bạn${s.turns ? ' · ' + s.turns + ' lượt' : ''}`,
      updatedAtMs: tsOf(s),
      favorite: groupFavoriteIds().has(s.group_id),
      working: Boolean(prev?.working),
      activeSpeaker: prev?.activeSpeaker ?? null,
    };
  }));
  bots.forEach(b => {
    const mine = list.filter(s => (s.kind === 'dm' && s.bot_id === b.id)
      || (s.kind === 'group' && (s.bots || []).includes(b.id)));
    b.conversations = mine.map(conversationRow);
    b.activityAt = list.filter(s => s.kind === 'dm' && s.bot_id === b.id)
      .reduce((max, s) => Math.max(max, tsOf(s)), 0);
  });
}

async function syncRoster() {
  const payload = await getJson('/api/bots');
  const incoming = payload.bots || [], ids = new Set(incoming.map(c => c.id));
  const prevGroupKey = groups.map(g => g.id).join(',');
  let changed = false;
  incoming.forEach(raw => {
    const cur = getBot(raw.id), next = normalizeBot(raw);
    if (!cur) { bots.push(next); changed = true; return; }
    ['name', 'role', 'description', 'color', 'planet', 'ringEnabled', 'moonsEnabled', 'palette', 'capabilities', 'persona', 'tools', 'memory', 'system', 'model', 'bash', 'schedule', 'roomId', 'waitingOn'].forEach(k => { cur[k] = next[k]; });
    if (!botHasRun(cur.id)) { cur.state = next.state; cur.summary = next.summary; cur.elapsed = next.elapsed; }
  });
  for (let i = bots.length - 1; i >= 0; i--) if (!ids.has(bots[i].id)) { bots.splice(i, 1); changed = true; }
  let groupsChanged = false;
  try {
    await refreshConversations();
    groupsChanged = groups.map(g => g.id).join(',') !== prevGroupKey;
  } catch {}
  void loadWork();
  if (!changed && !groupsChanged) {
    updateCards();
    return;
  }
  if (!getBot(selectedBot) && bots.length) selectedBot = bots[0].id;
  renderTeam();
  rebuildExpressionBots();
}
function scheduleRosterSync() {
  clearTimeout(rosterSyncTimer);
  rosterSyncTimer = setTimeout(() => syncRoster().catch(() => {}), 350);
}

async function botContext(botId) {
  await getJson(`/api/bots/${encodeURIComponent(botId)}/dm`);
  const ops = await getJson(`/api/bots/${encodeURIComponent(botId)}/dm/operations`);
  return ops && typeof ops === 'object' ? ops : null;
}

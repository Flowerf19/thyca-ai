'use strict';
let activeGroup = null, dock = null, liveReturnFocus = null;

const CHIP_MEMBERS = 7;
const LIVE_STATES = ['thinking', 'working', 'writing', 'waiting', 'confused'];

function openGroupForView() {
  const parts = convParts(currentChatWindow());
  return parts?.kind === 'group' ? groups.find(g => g.id === parts.group_id) || null : null;
}
function isGroupWorking(g) {
  return Boolean(g && (activeGroup?.id === g.id || g.working));
}
function memberBusyElsewhere(g, b) {
  if (!g || !b) return false;
  if (activeGroup && activeGroup.id !== g.id && activeGroup.ids.includes(b.id)) return true;
  if (b.roomId && b.roomId !== g.id && ['thinking', 'working', 'writing', 'waiting', 'confused', 'group', 'error'].includes(b.state)) return true;
  return runs.has(dmKey(b.id));
}
function awayGroupFor(b) {
  if (!b || ['offline', 'error'].includes(b.state)) return null;
  if (activeGroup?.ids.includes(b.id)) return groups.find(g => g.id === activeGroup.id) || null;
  const live = groups.find(g => g.working && g.bots.includes(b.id));
  if (live) return live;
  if (BUSY_STATES.includes(b.state)) {
    const room = groups.find(g => g.id === b.roomId);
    if (room) return room;
  }
  const opened = openGroupForView();
  return opened?.bots.includes(b.id) && !memberBusyElsewhere(opened, b) ? opened : null;
}
function isAwayActiveInGroup(b, group) {
  return Boolean(group) && (isGroupWorking(group) || (b.roomId === group.id && BUSY_STATES.includes(b.state)));
}
function groupPresentIds(g) {
  return g.bots.filter(id => awayGroupFor(getBot(id))?.id === g.id);
}
function primaryGroupBotId(g) {
  if (!g?.bots?.length) return '';
  return g.bots.find(id => { const b = getBot(id); return b && b.state !== 'offline'; }) || g.bots[0];
}

function normalizePeerExchange(exchange) {
  if (!exchange || typeof exchange !== 'object') return null;
  const clean = id => (typeof id === 'string' ? id.trim() : '');
  const a = clean(exchange.a), raw = [exchange.b, ...(Array.isArray(exchange.peers) ? exchange.peers : [])].map(clean);
  const peers = [...new Set(raw)].filter(id => id && id !== a);
  if (!a || !peers.length) return null;
  return { a, b: peers[0], peers, sender: clean(exchange.sender) || a };
}
function peerExchangeMetaFor(b, ex) {
  if (!b || !ex) return null;
  const hub = b.id === ex.a;
  if (!hub && !ex.peers.includes(b.id)) return null;
  if (hub && ex.peers.length > 1) {
    return { dir: ex.sender === b.id ? 'out' : 'in', roleText: `Đang trao đổi · ${ex.peers.length} bot`, pillText: `⇄ ${ex.peers.length} bot` };
  }
  const partner = getBot(hub ? ex.peers[0] : ex.a);
  if (!partner) return null;
  const out = !hub && ex.peers.length > 1 ? ex.sender !== ex.a : ex.sender === b.id;
  return { dir: out ? 'out' : 'in', roleText: `${out ? 'Đang gửi →' : 'Đang nhận ←'} ${partner.name}`, pillText: `${out ? '→' : '←'} ${partner.name}` };
}
function setPeerExchange(exchange) {
  const prev = window.ThycaPeerExchange || null, next = normalizePeerExchange(exchange);
  if (JSON.stringify(prev) === JSON.stringify(next)) return;
  window.ThycaPeerExchange = next;
  updateCards();
}

function activeBot() {
  if (ThycaRouter.currentPage()) return ThycaRouter.highlightedBot();
  return openGroupForView() ? '' : selectedBot;
}
const onChatPage = () => (ThycaRouter.currentPage() || 'chat') === 'chat';
const goToBot = id => ThycaRouter.dispatch('selectBot', id);
function goToGroup(id) {
  const g = groups.find(x => x.id === id);
  if (g?.bots.length) ThycaRouter.dispatch('loadConversation', groupKey(g.id), primaryGroupBotId(g));
}
function pickBot(id) {
  if (setupLocked()) return;
  const again = id === activeBot();
  if (again && onChatPage()) dock.perform(id);
  else goToBot(again ? '' : id);
}

function previewLine(b) {
  return livePreviewGroups(b, currentChatWindow()).shown.map(g => `${g.kind === 'skill' ? 'skill ' : ''}${g.name}${g.active > 1 ? ` ×${g.active}` : ''}`).join(', ');
}
function formatElapsed(sec) {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  if (!s) return '';
  return s < 60 ? `${s} giây` : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}
function botView(b) {
  const group = awayGroupFor(b), talking = isAwayActiveInGroup(b, group), state = talking ? 'group' : b.state;
  const exchange = group ? null : peerExchangeMetaFor(b, window.ThycaPeerExchange);
  const label = group && !talking ? 'Đang ở nhóm' : states[state][1];
  const live = !group && LIVE_STATES.includes(state);
  return {
    group, state, exchange, label, live,
    role: group ? `Đang ở nhóm · ${group.title}` : exchange?.roleText || b.role,
    doing: live ? [previewLine(b) || label, formatElapsed(b.elapsed)].filter(Boolean).join(' · ') : label,
  };
}

const actionLabel = b => ThycaRouter.actionLabel(b.id, b.name, states[expressionFor(b)][1]);
const pinLabel = b => (b.system ? `Bot hệ thống ${b.name} — luôn được ghim` : b.favorite ? `Bỏ ghim ${b.name}` : `Ghim ${b.name} lên đầu`);
const groupPinLabel = g => (g.favorite ? `Bỏ ghim nhóm ${g.title}` : `Ghim nhóm ${g.title}`);
function pinBot(b) {
  b.favorite = !b.favorite;
  setBotFavorite(b.id, b.favorite);
  updateCards();
  toast(b.favorite ? `Đã ghim ${b.name} lên đầu.` : `Đã bỏ ghim ${b.name}.`);
}
function pinGroup(g) {
  g.favorite = !g.favorite;
  setGroupFavorite(g.id, g.favorite);
  updateCards();
  toast(g.favorite ? `Đã ghim nhóm ${g.title}.` : `Đã bỏ ghim nhóm ${g.title}.`);
}
const cardTools = (kind, label, pressed, fixed, info) => `<button type="button" class="card-tool favorite" data-action="${kind}favorite" aria-label="${escapeHTML(label)}" aria-pressed="${pressed}"${fixed ? ' disabled' : ''}>${icon('star')}</button><button type="button" class="card-tool info-button" data-action="${kind}info" aria-label="${escapeHTML(info)}">${icon('info')}</button>`;
function pillMarkup(b, { group, exchange }) {
  if (group) return `<button type="button" class="card-pill away-pill" data-action="jump-group" data-group-id="${escapeHTML(group.id)}" aria-label="${escapeHTML('Mở nhóm ' + group.title)}">${escapeHTML(group.title)} ↗</button>`;
  if (exchange) return `<span class="card-pill peer-pill" data-dir="${exchange.dir}">${escapeHTML(exchange.pillText)}</span>`;
  const { extra, total } = livePreviewGroups(b, currentChatWindow());
  return extra ? `<button type="button" class="card-pill live-more" data-action="live-more" aria-label="${escapeHTML(`Xem toàn bộ ${total} việc đang chạy của ${b.name}`)}">+${extra} việc</button>` : '';
}
function card(b) {
  const view = botView(b), selected = b.id === activeBot();
  return `<article class="bot-card" id="bot-${b.id}" data-bot-id="${b.id}" data-planet="${planetFor(b)}" data-state="${view.state}" data-away="${Boolean(view.group)}" data-selected="${selected}" style="${paletteStyle(b)}"><button type="button" class="bot-select" data-action="select" aria-label="${escapeHTML(actionLabel(b))}"${selected ? ' aria-current="true"' : ''}><span class="card-view">${avatar(b, view.state, 'size-md', { away: Boolean(view.group) })}</span><b class="bot-name">${escapeHTML(b.name)}</b><small class="bot-role">${escapeHTML(view.role)}</small><span class="card-status"><i class="status-dot"></i><span class="info-label">${escapeHTML(view.doing)}</span></span></button><span class="pill-slot">${pillMarkup(b, view)}</span>${cardTools('', pinLabel(b), b.favorite, b.system, `Thông tin ${b.name}`)}</article>`;
}

const setText = (el, text) => { if (el.textContent !== text) el.textContent = text; };
function setMarkup(el, html) {
  if (el.shown === html) return false;
  el.shown = html;
  el.innerHTML = html;
  return true;
}
/** Shows a line-up. While the same members keep the same seats their cats stay in place, so a new mood does not draw them again. */
function setLineup(view, html) {
  if (view.shown === html) return;
  const parts = root => $$('.group-lineup,.group-slot,.group-slot-more,planet-cat', root), who = el => [el.dataset.memberId, el.dataset.planet, el.dataset.seatEmpty, el.getAttribute('aria-label')].join();
  const next = Object.assign(document.createElement('template'), { innerHTML: html }).content, now = parts(view), fresh = parts(next);
  if (now.map(who).join() !== fresh.map(who).join()) { setMarkup(view, html); return; }
  view.shown = html;
  now.forEach((el, i) => [...fresh[i].attributes].forEach(({ name, value }) => { if (el.getAttribute(name) !== value) el.setAttribute(name, value); }));
}
function setCurrent(el, value) {
  if (value) el.setAttribute('aria-current', 'true'); else el.removeAttribute('aria-current');
}
function setPinned(row, value, label) {
  const button = $('.favorite', row);
  button.setAttribute('aria-pressed', String(Boolean(value)));
  button.setAttribute('aria-label', label);
}
function paintCard(b) {
  const el = $('#bot-' + b.id), view = botView(b);
  if (el) {
    const selected = b.id === activeBot(), select = $('.bot-select', el);
    Object.assign(el.dataset, { planet: planetFor(b), state: view.state, away: String(Boolean(view.group)), selected: String(selected) });
    setCurrent(select, selected);
    select.setAttribute('aria-label', actionLabel(b));
    setPinned(el, b.favorite, pinLabel(b));
    setText($('.bot-role', el), view.role);
    setText($('.info-label', el), view.doing);
    setMarkup($('.pill-slot', el), pillMarkup(b, view));
  }
  $$(`planet-cat[data-bot-avatar="${b.id}"]:not(.expression-preview)`).filter(cat => !cat.closest('.group-lineup'))
    .forEach(cat => syncAvatar(cat, b, { state: view.state, away: Boolean(view.group && el?.contains(cat)) }));
  refreshLab(b);
}
function updateCards(list = bots) {
  list.forEach(paintCard);
  syncGroupAvatars();
  orderTeamNodes();
}
const updateCard = b => updateCards([b]);
function markReturningBots(ids) {
  ids.map(id => $(`#bot-${id} .card-view`)).filter(Boolean).forEach(view => {
    view.classList.add('just-returned');
    setTimeout(() => view.classList.remove('just-returned'), 550);
  });
}

function openLiveList(botId) {
  const b = getBot(botId), calls = liveCallsForWindow(b, currentChatWindow()), rows = new Map();
  calls.forEach(({ kind, name }) => { const key = `${kind}\0${name}`; rows.set(key, { kind, name, active: (rows.get(key)?.active || 0) + 1 }); });
  liveReturnFocus = document.activeElement;
  $('#live-list-sub').textContent = `${b.name} · ${rows.size} nhóm việc`;
  $('#live-list-rows').innerHTML = [...rows.values()].map(({ kind, name, active }) => `<li>${icon(kind === 'skill' ? 'list' : 'leaf')}<span>${escapeHTML(kind === 'skill' ? `skill ${name}` : name)}</span>${active > 1 ? `<span class="live-count">×${active}</span>` : ''}</li>`).join('') || '<li><span>Không có việc nào đang chạy.</span></li>';
  $('#live-list-dialog').showModal();
}

const botPinRank = b => (b.system || b.id === 'thyca' ? 2 : b.favorite ? 1 : 0);
const teamDisplayOrder = () => [...bots].sort((a, b) => botPinRank(b) - botPinRank(a));
function entryLiveRank(e) {
  if (e.type === 'group') {
    if (activeGroup?.id === e.group.id) return 3;
    return e.group.bots.some(id => { const b = getBot(id); return b && livePreviewGroups(b, groupKey(e.group.id)).total > 0; }) ? 2 : 0;
  }
  return LIVE_STATES.includes(e.bot.state) ? 2 : Number(e.bot.state === 'error');
}
const entryActivityAt = e => (e.type === 'group' ? e.group.updatedAtMs : e.bot.activityAt) || 0;
const entryPinRank = e => (e.type === 'bot' ? botPinRank(e.bot) : Number(Boolean(e.group.favorite)));
function teamEntries() {
  const entries = [...bots.map(bot => ({ type: 'bot', bot })), ...groups.map(group => ({ type: 'group', group }))];
  return entries.sort((x, y) => entryPinRank(y) - entryPinRank(x) || entryLiveRank(y) - entryLiveRank(x) || entryActivityAt(y) - entryActivityAt(x));
}
function renderTeam() {
  $('#team-bot-list').innerHTML = teamEntries().map(e => (e.type === 'bot' ? card(e.bot) : groupRowHtml(e.group))).join('');
  $('.bot-count').textContent = `${bots.length} người bạn`;
  syncGroupAvatars();
}
function syncTeamCards() {
  if ($$('#team-bot-list .bot-card').length !== bots.length + groups.length || bots.some(b => !$('#bot-' + b.id))) renderTeam();
  else updateCards();
}
function orderTeamNodes() {
  const list = $('#team-bot-list'), have = new Map([...list.children].map(el => [el.dataset.botId ? `bot:${el.dataset.botId}` : `group:${el.dataset.group}`, el]));
  let cursor = list.firstElementChild;
  teamEntries().forEach(e => {
    const el = have.get(e.type === 'bot' ? `bot:${e.bot.id}` : `group:${e.group.id}`);
    if (!el) return;
    if (el === cursor) cursor = cursor.nextElementSibling; else list.insertBefore(el, cursor);
  });
}

function groupBotRank(g, b) {
  if (activeGroup?.id === g.id && activeGroup.speaker === b.id) return 2;
  return Number(!['idle', 'offline'].includes(b.state) && !memberBusyElsewhere(g, b));
}
const groupStageMembers = g => g.bots.map(getBot).filter(Boolean).sort((a, b) => groupBotRank(g, b) - groupBotRank(g, a));
function groupDisplayBots(g, limit = 3) {
  const members = groupStageMembers(g);
  return members.slice(0, members.length > limit ? limit - 1 : limit);
}
function groupClusterMarkup(g, limit) {
  const shown = groupDisplayBots(g, limit), extra = g.bots.length - shown.length;
  return `<span class="group-cluster" data-count="${g.bots.length}" data-shown="${shown.length}" aria-hidden="true">${shown.map(b => avatar(b, 'idle', 'size-xs expression-preview', { expression: 'idle' })).join('')}${extra > 0 ? `<span class="group-mini-more">+${extra}</span>` : ''}</span>`;
}
const groupSpeakerId = g => (activeGroup?.id === g.id ? activeGroup.speaker : g.activeSpeaker || null);
function groupStatusLabel(g) {
  if (isGroupWorking(g)) {
    const speaker = getBot(groupSpeakerId(g));
    return speaker ? `${speaker.name} đang nói` : 'Đang cùng làm việc';
  }
  const members = g.bots.map(getBot).filter(Boolean), local = members.filter(b => !memberBusyElsewhere(g, b));
  if (local.some(b => b.state === 'error')) return states.error[1];
  const act = local.find(b => ['thinking', 'working', 'writing'].includes(b.state)) || local.find(b => ['waiting', 'confused'].includes(b.state));
  if (act) return `${act.name} · ${states[act.state][1]}`;
  return members.length && members.every(b => b.state === 'offline') ? states.offline[1] : 'Sẵn sàng';
}
const groupLineupMarkup = g => renderGroupLineup(groupStageMembers(g), { groupId: g.id, speakerId: groupSpeakerId(g), coordinating: isGroupWorking(g), presentIds: groupPresentIds(g) });
function groupRowHtml(g) {
  const first = groupDisplayBots(g)[0], selected = currentChatWindow() === groupKey(g.id);
  return `<article class="bot-card group-card chat-only" data-group="${g.id}" data-selected="${selected}" data-coordinating="${isGroupWorking(g)}" style="${first ? paletteStyle(first) : ''}"><button type="button" class="bot-select group-select" data-action="group-open" aria-label="${escapeHTML('Mở ' + g.title)}"${selected ? ' aria-current="true"' : ''}><span class="card-view">${groupLineupMarkup(g)}</span><b class="bot-name">${escapeHTML(g.title)}</b><small class="bot-role">${escapeHTML(g.subtitle)}</small><span class="card-status"><i class="status-dot"></i><span class="group-meta">${escapeHTML(groupStatusLabel(g))}</span></span></button>${cardTools('group-', groupPinLabel(g), Boolean(g.favorite), false, 'Thông tin nhóm')}</article>`;
}
function syncGroupAvatars() {
  const win = currentChatWindow();
  $$('.group-card').forEach(row => {
    const g = groups.find(x => x.id === row.dataset.group);
    if (!g) return;
    const first = groupDisplayBots(g)[0], selected = win === groupKey(g.id);
    Object.assign(row.dataset, { selected: String(selected), coordinating: String(isGroupWorking(g)) });
    if (first) paint(row, first);
    setCurrent($('.bot-select', row), selected);
    setPinned(row, g.favorite, groupPinLabel(g));
    setText($('.bot-name', row), g.title);
    setText($('.bot-role', row), g.subtitle);
    setText($('.group-meta', row), groupStatusLabel(g));
    setLineup($('.card-view', row), groupLineupMarkup(g));
  });
  $$('.group-preview-member').forEach(btn => {
    const b = getBot(btn.dataset.speaker);
    if (!b) return;
    const speaking = activeGroup?.speaker === b.id;
    btn.setAttribute('aria-pressed', String(speaking));
    btn.disabled = ['error', 'offline'].includes(b.state);
    $('small', btn).textContent = speaking ? 'Đang nói' : b.state === 'offline' ? 'Offline' : 'Đang lắng nghe';
  });
  renderGroupChips();
  syncDock();
}
/** Three dots that open the few things to do with one row. */
const rowMenu = (label, buttons) => `<details class="row-menu" name="row-menu"><summary aria-label="${escapeHTML(label)}">${icon('more')}</summary><span class="row-acts">${buttons}</span></details>`;
const groupActions = g => [['pin', 'star', g.favorite ? 'Bỏ ghim' : 'Ghim lên đầu'], ['info', 'info', 'Thông tin'], ['rename', 'edit', 'Đổi tên'], ['delete', 'close', 'Xóa nhóm']]
  .map(([does, mark, label]) => `<button type="button" data-does="${does}" data-group="${escapeHTML(g.id)}">${icon(mark)}${label}</button>`).join('');
/** The list scrolls, so an open menu stands on the window itself: under its dots, or above them when there is no room. */
function placeRowMenu(e) {
  if (!e.target.matches('.row-menu[open]')) return;
  const [dots, menu] = e.target.children, at = dots.getBoundingClientRect(), below = at.bottom + 4;
  menu.style.right = `${document.documentElement.clientWidth - at.right}px`;
  menu.style.top = `${below + menu.offsetHeight > innerHeight - 8 ? at.top - 4 - menu.offsetHeight : below}px`;
}
const closeRowMenu = keep => { for (const menu of $$('.row-menu[open]')) if (menu !== keep) menu.open = false; };
function renderGroupChips() {
  const win = currentChatWindow(), list = teamEntries().filter(e => e.type === 'group').map(e => e.group);
  const held = document.activeElement.closest('.group-chip')?.dataset.groupId;
  const redrawn = setMarkup($('#group-chips'), list.map(g => `<div class="group-row"><button type="button" class="group-chip" data-group-id="${escapeHTML(g.id)}" data-coordinating="${isGroupWorking(g)}"${win === groupKey(g.id) ? ' aria-current="true"' : ''} aria-label="${escapeHTML(`Mở nhóm ${g.title}`)}"><span>${escapeHTML(g.title)}</span>${groupClusterMarkup(g, CHIP_MEMBERS)}${isGroupWorking(g) ? `<small>${escapeHTML(groupStatusLabel(g))}</small>` : ''}</button>${rowMenu(`Tùy chọn của nhóm ${g.title}`, groupActions(g))}</div>`).join('') || '<p class="info-copy">Chưa có nhóm nào. Tạo một nhóm để nhiều bot cùng trò chuyện với bạn.</p>');
  if (redrawn && held) $(`.group-chip[data-group-id="${held}"]`)?.focus();
}
function setGroupActivity(groupId, speakerId = null) {
  if (groupId === null) {
    activeGroup = null;
    groups.forEach(g => { g.working = false; g.activeSpeaker = null; });
  } else {
    const g = groups.find(x => x.id === groupId), speaker = getBot(speakerId);
    if (!g || (speakerId !== null && (!g.bots.includes(speakerId) || !speaker || ['offline', 'error'].includes(speaker.state)))) return false;
    groups.forEach(item => { item.working = item === g; item.activeSpeaker = item === g ? speakerId : null; });
    activeGroup = { id: g.id, ids: g.bots, speaker: speakerId, start: activeGroup?.id === g.id ? activeGroup.start : Date.now() };
  }
  updateCards();
  return true;
}

function dockView() {
  const group = openGroupForView(), picked = activeBot(), ex = window.ThycaPeerExchange;
  return {
    team: teamDisplayOrder().map(b => {
      const { state } = botView(b);
      return { id: b.id, name: b.name, role: b.role, label: actionLabel(b), planet: planetFor(b), ring: ringEnabledFor(b), moons: moonsEnabledFor(b), mood: b.mentioned ? expressionFor(b) : state, busy: BUSY_STATES.includes(state), free: idleEligible(b) };
    }),
    chosen: group ? group.bots : [picked].filter(Boolean),
    speaker: group && groupSpeakerId(group),
    pairs: ex ? [...ex.peers.map(id => [id, ex.a]), [ex.a, ex.b]] : [],
    performs: onChatPage() && Boolean(picked),
  };
}
function syncDock() {
  dock.sync(dockView());
  announceNow();
  wearTheme();
  syncStage();
  syncWork();
}
function announceNow(peek = null) {
  const b = getBot(peek || activeBot()), group = peek ? null : openGroupForView(), [title, note] = $('#now').children;
  setText(title, b ? b.name : group ? group.title : 'Cả đội');
  setText(note, b ? b.role : group ? groupStatusLabel(group) : `${bots.length} người bạn`);
}
function wearTheme() {
  const owner = getBot(activeBot()) || bots.find(b => b.system) || bots[0];
  if (!owner) return;
  themeSwitch.wear(owner.color);
  dressPage(owner.palette, onChatPage() ? dock.spot(owner.id) : null);
}
const syncShows = () => dock.setAuto(idleOptions.autoComic);

function openInfo(id) {
  const b = getBot(id), body = $('#bot-drawer-body');
  $('#bot-drawer-name').textContent = 'Thông tin bot';
  $('#bot-drawer-subtitle').textContent = b.role;
  paint($('#bot-drawer'), b);
  body.innerHTML = `<div class="info-lockup">${avatar(b, b.state, 'size-md', { live: true })}<div><h3>${escapeHTML(b.name)}</h3><p>${states[b.state][1]}</p></div><button type="button" class="quiet-button info-profile-btn" data-open-profile="${escapeHTML(id)}">Hồ sơ &amp; MCP</button></div>${capabilitiesHtml(b)}<h3 class="info-section-title">Những cuộc trò chuyện</h3>${b.conversations.map(([key, label, when]) => `<button type="button" class="info-session" data-conversation="${escapeHTML(key)}" data-bot="${id}"><span>${escapeHTML(label)}</span><small>${escapeHTML(when)}</small></button>`).join('')}`;
  $('#bot-drawer').showModal();
  fillDrawerContext(b);
}
function openGroupInfo(id) {
  const g = groups.find(x => x.id === id);
  if (!g) return;
  const members = g.bots.map(getBot).filter(Boolean);
  $('#bot-drawer-name').textContent = 'Thông tin nhóm';
  $('#bot-drawer-subtitle').textContent = g.subtitle;
  if (members[0]) paint($('#bot-drawer'), members[0]);
  $('#bot-drawer-body').innerHTML = `<div class="info-lockup">${groupClusterMarkup(g)}<div><h3>${escapeHTML(g.title)}</h3><p>${escapeHTML(groupStatusLabel(g))}</p></div></div><form class="group-rename" data-rename-group="${escapeHTML(g.id)}"><label class="field"><span>Tên nhóm</span><input type="text" maxlength="80" autocomplete="off" required placeholder="Đặt tên cho nhóm" value="${escapeHTML(g.title === groupTitleOf('') ? '' : g.title)}"></label><button type="submit" class="quiet-button">Đổi tên</button></form><h3 class="info-section-title">Thành viên</h3>${members.map(b => `<div class="group-info-member">${avatar(b, b.state, 'size-sm')}<span class="group-info-main"><strong>${escapeHTML(b.name)}</strong><small>${escapeHTML(b.role)}</small></span><span class="group-info-state">${states[b.state][1]}</span></div>`).join('') || '<p>Chưa có thành viên.</p>'}<button type="button" class="quiet-button is-danger group-delete" data-delete-group="${escapeHTML(g.id)}">Xóa nhóm</button>`;
  if (!$('#bot-drawer').open) $('#bot-drawer').showModal();
}
function capabilitiesHtml(b) {
  const bash = { ask: 'Hỏi trước khi chạy lệnh', always: 'Luôn được phép', deny: 'Không dùng bash', never: 'Không dùng bash' }[b.bash] || b.bash || '';
  const model = b.model ? `${b.model.id || 'default'}${b.model.thinking ? ' · suy nghĩ ' + b.model.thinking : ''}` : '';
  const memory = b.memory ? [b.memory.read && 'đọc', b.memory.write && 'ghi'].filter(Boolean).join(' + ') : '';
  const planet = SOLAR_PLANET_BY_ID[planetFor(b)];
  const facts = [['Thiên thể', `${planet.name} (${planet.labelVi})`], ['Vai trò', b.role], ['Model', model], ['Bash', bash], ['Bộ nhớ', memory], ['Lịch chạy', b.schedule && scheduleText(b.schedule)], ['Loại', b.system ? 'Bot hệ thống' : 'Bot tùy chỉnh']].filter(([, value]) => value);
  const tools = b.tools.length ? `<div class="tool-chips">${b.tools.map(t => `<span class="tool-chip"${t.description ? ` title="${escapeHTML(t.description)}"` : ''}>${escapeHTML(t.name)}</span>`).join('')}</div>` : '<p class="info-copy">Không có công cụ nào.</p>';
  return `<div class="capabilities">${b.capabilities.map(([name]) => `<section class="capability"><h3>${escapeHTML(name)}</h3></section>`).join('')}${facts.map(([name, value]) => `<section class="capability"><h3>${name}</h3><p>${escapeHTML(String(value))}</p></section>`).join('')}</div><h3 class="info-section-title">Công cụ đang dùng</h3>${tools}<h3 class="info-section-title">Ngữ cảnh</h3><div class="ctx-meter" data-drawer-context><div class="ctx-bar" style="width:0"></div></div>`;
}
async function fillDrawerContext(b) {
  const slot = $('#bot-drawer-body [data-drawer-context]');
  if (!slot) return;
  try {
    await getJson(`/api/bots/${encodeURIComponent(b.id)}/dm`);
    const ops = await getJson(`/api/bots/${encodeURIComponent(b.id)}/dm/operations`);
    if (!document.contains(slot)) return;
    const c = ops.context || {}, ratio = c.ratio || 0, pct = Math.min(100, Math.round(ratio * 100)), bar = $('.ctx-bar', slot);
    slot.title = `~${(c.estimated_tokens || 0).toLocaleString('vi-VN')} / ${(c.context_tokens || 0).toLocaleString('vi-VN')} token · ${pct}%`;
    bar.className = `ctx-bar ctx-${ratio >= 0.95 ? 'danger' : ratio >= 0.8 ? 'warn' : 'ok'}`;
    bar.style.width = pct + '%';
  } catch {}
}

function handleTeamClick(e) {
  const btn = e.target.closest('button[data-action]'), row = btn?.closest('.bot-card');
  if (!row) return;
  const b = getBot(row.dataset.botId), g = groups.find(x => x.id === row.dataset.group);
  const leave = go => { $('#team-dialog').close(); go(); };
  ({
    select: () => leave(() => goToBot(!onChatPage() && b.id === activeBot() ? '' : b.id)),
    info: () => openInfo(b.id),
    'live-more': () => openLiveList(b.id),
    favorite: () => pinBot(b),
    'jump-group': () => leave(() => goToGroup(btn.dataset.groupId)),
    'group-open': () => leave(() => goToGroup(g.id)),
    'group-info': () => openGroupInfo(g.id),
    'group-favorite': () => pinGroup(g),
  })[btn.dataset.action]?.();
}
function aimTeam() {
  const cats = $$('#team-bot-list planet-cat').map(cat => ({ cat, box: cat.getBoundingClientRect() })), goal = $('#team-bot-list .bot-card[data-selected="true"] .card-view')?.getBoundingClientRect();
  if (!goal) return;
  cats.filter(({ box }) => box.width).forEach(({ cat, box }) => cat.attend((goal.x + goal.width / 2 - box.x - box.width / 2) / box.width, (goal.y + goal.height / 2 - box.y - box.height / 2) / box.width));
}
function openTeam() {
  if (setupLocked()) return;
  dock.stop();
  $('#team-dialog').showModal();
  aimTeam();
  ($('#team-bot-list [aria-current]') || $('#team-bot-list .bot-select'))?.focus();
}
function openGroupForm() {
  $('#group-options').innerHTML = bots.map(b => `<label class="check-row" style="${paletteStyle(b)}"><input type="checkbox" name="bots" value="${b.id}" checked>${avatar(b, b.state, 'size-sm')}<span><b>${escapeHTML(b.name)}</b><small>${escapeHTML(b.role)}</small></span></label>`).join('');
  $('#group-dialog').showModal();
}
function openLatestGroup() {
  const latest = groups.reduce((a, b) => (a && a.updatedAtMs >= b.updatedAtMs ? a : b), null);
  if (latest) goToGroup(latest.id); else openGroupForm();
}
async function renameGroup(e) {
  e.preventDefault();
  const form = e.target, input = $('input', form), title = input.value.trim();
  if (!title) { toast('Nhóm cần có tên.'); input.focus(); return; }
  try {
    await postJson(`/api/groups/${encodeURIComponent(form.dataset.renameGroup)}/title`, { title });
    await refreshConversations();
    updateCards();
    openGroupInfo(form.dataset.renameGroup);
    toast('Đã đổi tên nhóm.');
  } catch (err) { toast('Không đổi được tên: ' + err.message); }
}
async function deleteGroup(id) {
  const g = groups.find(x => x.id === id);
  if (!g || !window.confirm(`Xóa nhóm “${g.title}”? Mọi tin nhắn trong nhóm sẽ mất và không lấy lại được.`)) return;
  const opened = openGroupForView() === g, next = primaryGroupBotId(g);
  try {
    await removeJson(`/api/groups/${encodeURIComponent(id)}`);
    $('#bot-drawer').close();
    await refreshConversations();
    renderTeam();
    if (opened) goToBot(next);
    toast(`Đã xóa nhóm ${g.title}.`);
  } catch (err) { toast('Không xóa được nhóm: ' + err.message); }
}
async function createGroup(e) {
  e.preventDefault();
  const ids = $$('input[name=bots]:checked', e.currentTarget).map(x => x.value);
  if (ids.length < 2) { toast('Chọn ít nhất hai bot cho nhóm.'); return; }
  const title = $('#group-name').value.trim();
  if (!title) { toast('Đặt tên cho nhóm trước đã.'); $('#group-name').focus(); return; }
  try {
    const detail = await postJson('/api/groups', { bots: ids, title });
    $('#group-dialog').close();
    $('#team-dialog').close();
    $('#group-form').reset();
    await refreshConversations();
    renderTeam();
    await loadConversation(groupKey(detail.group_id), primaryGroupBotId(groups.find(x => x.id === detail.group_id)) || ids[0]);
    toast(`Đã tạo nhóm ${title}.`);
  } catch (err) { toast('Không tạo được nhóm: ' + err.message); }
}

const wakeCard = (e, live) => { const cat = e.target.closest('.bot-card')?.querySelector('planet-cat[data-variant="compact"]'); if (cat) cat.dataset.still = String(!live); };
$('#team-open').addEventListener('click', openTeam);
$('#team-bot-list').addEventListener('click', handleTeamClick);
$('#team-bot-list').addEventListener('pointerover', e => wakeCard(e, true));
$('#team-bot-list').addEventListener('pointerout', e => wakeCard(e, false));
$('#team-shared-create').addEventListener('click', openGroupForm);
$('#group-new').addEventListener('click', openGroupForm);
$('#group-latest').addEventListener('click', openLatestGroup);
$('#group-form').addEventListener('submit', createGroup);
$('#bot-drawer-body').addEventListener('submit', renameGroup);
$('#group-chips').addEventListener('click', e => {
  const chip = e.target.closest('[data-group-id]'), act = e.target.closest('[data-does]');
  if (chip) goToGroup(chip.dataset.groupId);
  if (!act) return;
  const { does, group: id } = act.dataset;
  closeRowMenu();
  if (does === 'pin') pinGroup(groups.find(g => g.id === id));
  else if (does === 'delete') void deleteGroup(id);
  else openGroupInfo(id);
  if (does === 'rename') $('.group-rename input').select();
});
$('#group-chips').addEventListener('toggle', placeRowMenu, true);
$('#group-chips').addEventListener('scroll', () => closeRowMenu());
document.addEventListener('pointerdown', e => closeRowMenu(e.target.closest('.row-menu')));
document.addEventListener('keydown', e => {
  const menu = e.key === 'Escape' && document.activeElement?.closest('.row-menu[open]');
  if (!menu) return;
  e.preventDefault();
  menu.open = false;
  menu.firstElementChild.focus();
});
$('#live-list-dialog').addEventListener('close', () => { if (document.contains(liveReturnFocus)) liveReturnFocus.focus(); liveReturnFocus = null; });
$('#bot-drawer-body').addEventListener('click', e => {
  const doomed = e.target.closest('[data-delete-group]');
  if (doomed) { void deleteGroup(doomed.dataset.deleteGroup); return; }
  const profile = e.target.closest('[data-open-profile]'), session = e.target.closest('[data-conversation]');
  if (!profile && !session) return;
  $('#bot-drawer').close();
  $('#team-dialog').close();
  if (profile) void ThycaRouter.navigate('profile', { search: '?bot=' + encodeURIComponent(profile.dataset.openProfile), hash: '' });
  else ThycaRouter.dispatch('loadConversation', session.dataset.conversation, session.dataset.bot);
});
dock = Dock.create($('#dock'), { onPick: pickBot, onPeek: announceNow, onDark: darkenPage, captions: () => idleOptions.captions });

'use strict';

function selectBot(id) { return ThycaRouter.dispatch('selectBot', id); }
function loadConversation(id, botId) { return ThycaRouter.dispatch('loadConversation', id, botId); }

function setupLocked() {
  return window.ThycaRouter?.setupState() !== 'ready';
}

function rebuildExpressionBots() {
  $('#expression-bot').replaceChildren(...bots.map(b => Object.assign(document.createElement('option'), { value: b.id, textContent: b.name })));
}

const EVENT_STATES = { 'turn.accepted': 'waiting', 'input.waiting': 'waiting', 'llm.started': 'thinking', 'llm.thinking': 'thinking', 'tool.started': 'working', 'skill.started': 'working', 'llm.content': 'writing', 'turn.completed': 'done', 'turn.failed': 'error', 'turn.cancelled': 'idle', 'connection.lost': 'offline', 'connection.restored': 'idle', 'input.required': 'confused' };
function handleEvent(id, type, payload = {}) {
  const b = getBot(id), state = EVENT_STATES[type];
  if (!b) return false;
  if (b.state === 'offline' && type !== 'connection.restored') return false;
  if (b.state === 'error' && ['llm.started', 'llm.thinking', 'llm.content', 'tool.started', 'turn.completed'].includes(type)) return false;
  if (type === 'bot.mentioned') return mentionBot(id);
  if (type === 'group.speaker') return setGroupActivity(payload.groupId, id);
  if (!state) return false;
  if (type === 'llm.content' && b.state === 'writing') return true;
  return setState(id, state, payload.summary, payload.elapsed);
}

function wearNewLook(b) {
  updateCards();
  if ($('#expressions-dialog').open && lab.botId === b.id) buildExpressions();
  return true;
}
function setBotPlanet(id, planet) {
  const b = getBot(id);
  if (!b || !SOLAR_PLANET_BY_ID[planet]) return false;
  localStorage.setItem('thyca.planet.' + id, planet);
  wearPlanet(b, planet);
  b.ringEnabled = ringEnabledFor({ id, planet }, planet);
  b.moonsEnabled = moonsEnabledFor({ id, planet }, planet);
  return wearNewLook(b);
}
function setBotRing(id, enabled) {
  const b = getBot(id);
  if (!b || !SOLAR_PLANET_BY_ID[planetFor(b)].ringCapable) return false;
  b.ringEnabled = Boolean(enabled);
  localStorage.setItem('thyca.ring.' + id, b.ringEnabled ? 'on' : 'off');
  return wearNewLook(b);
}
function setBotMoons(id, enabled) {
  const b = getBot(id);
  if (!b || !SOLAR_PLANET_BY_ID[planetFor(b)].hasMoons) return false;
  b.moonsEnabled = Boolean(enabled);
  localStorage.setItem('thyca.moons.' + id, b.moonsEnabled ? 'on' : 'off');
  return wearNewLook(b);
}

function initShellApp() {
  $('#night').innerHTML = Director.NIGHT;
  $$('.dialog-close').forEach(btn => { btn.onclick = () => btn.closest('dialog').close(); });
  $$('dialog').forEach(d => d.addEventListener('click', e => {
    if (e.target !== d) return;
    const r = d.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close();
  }));

  const menu = $('#menu'), flipTheme = () => setPrefs({ theme: themeMode() === 'dark' ? 'light' : 'dark' });
  menu.addEventListener('click', e => { if (e.target.closest('a,#vault-open-btn')) menu.hidePopover(); });
  $('#theme-toggle').onclick = flipTheme;
  $('#vault-gate-theme-toggle').onclick = flipTheme;
  $('#menu-shows').onclick = () => setIdleOptions({ autoComic: !idleOptions.autoComic });
  syncIdleControls();
  syncShows();

  window.ThycaThemeSync = () => {
    refreshAllBotPalettes();
    renderTeam();
    if ($('#expressions-dialog').open) buildExpressions();
  };

  document.addEventListener('visibilitychange', () => { if (!document.hidden) scheduleRosterSync(); });
  addEventListener('focus', () => scheduleRosterSync());
  setInterval(() => scheduleRosterSync(), 45000);

  window.ThycaShell = {
    setState, mention: mentionBot, handleEvent, setGroupActivity, setPeerExchange, setIdleOptions, setBotPlanet, setBotRing, setBotMoons,
    getIdleOptions: () => ({ ...idleOptions }),
    playScene: id => dock.play(id),
    setTheme(mode) { return setPrefs({ theme: mode === 'dark' ? 'dark' : 'light' }).theme; },
    getTheme: themeMode,
    getPeerExchange() { return window.ThycaPeerExchange ? structuredClone(window.ThycaPeerExchange) : null; },
    getState() { return bots.map(b => ({ id: b.id, state: b.state, expression: expressionFor(b), color: b.color, planet: planetFor(b), ringEnabled: ringEnabledFor(b), moonsEnabled: moonsEnabledFor(b), elapsed: b.elapsed })); },
    getGroupActivity() { return activeGroup ? { groupId: activeGroup.id, speaker: activeGroup.speaker, startedAt: activeGroup.start } : null; },
  };
}

initShellApp();

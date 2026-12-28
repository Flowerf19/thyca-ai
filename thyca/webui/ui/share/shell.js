'use strict';

const PREFS_KEY = 'thyca.ui.preferences';
const PREF_DEFAULTS = { typeScale: 'medium', reduceMotion: false, ornaments: true, theme: 'light' };
const DAWN_MS = 640, DUSK = 0.45;
let sunrise = null, worn = null;

function readPrefs() {
  try {
    const saved = JSON.parse(localStorage.getItem(PREFS_KEY) || 'null');
    const next = saved && typeof saved === 'object' ? { ...PREF_DEFAULTS, ...saved } : { ...PREF_DEFAULTS };
    if (!['small', 'medium', 'large'].includes(next.typeScale)) next.typeScale = 'medium';
    if (!['light', 'dark'].includes(next.theme)) next.theme = 'light';
    return next;
  } catch { return { ...PREF_DEFAULTS }; }
}
let prefs = readPrefs();

function syncThemeChrome() {
  themeSwitch.follow(themeMode());
}

function applyPrefs(next = prefs, { save = true } = {}) {
  const normalized = next && typeof next === 'object' ? { ...PREF_DEFAULTS, ...next } : { ...PREF_DEFAULTS };
  if (!['small', 'medium', 'large'].includes(normalized.typeScale)) normalized.typeScale = 'medium';
  if (!['light', 'dark'].includes(normalized.theme)) normalized.theme = 'light';
  const { dataset } = document.documentElement, themeChanged = normalized.theme !== dataset.theme;
  prefs = normalized;
  Object.assign(dataset, { typeScale: normalized.typeScale, ornaments: normalized.ornaments ? 'on' : 'off', theme: normalized.theme });
  motionPaused = Boolean(normalized.reduceMotion) || reduced.matches;
  document.body.classList.toggle('motion-paused', motionPaused);
  Kit.Motion.pause(motionPaused);
  syncThemeChrome();
  if (themeChanged) window.ThycaThemeSync?.();
  if (save) try { localStorage.setItem(PREFS_KEY, JSON.stringify(normalized)); } catch {}
}
function setPrefs(patch = {}) { applyPrefs({ ...prefs, ...patch }); return prefs; }
const themeSwitch = EclipseSwitch.mount([$('#theme-toggle'), $('#vault-gate-theme-toggle')], {
  apply: theme => setPrefs({ theme }),
  home: () => ($('#vault-unlock-gate').hidden ? $('#night') : $('#vault-unlock-gate .gate-orbit')),
});
applyPrefs(prefs, { save: false });

function endDawn() {
  if (!sunrise) return;
  sunrise.onfinish = null;
  sunrise.cancel();
  sunrise = null;
  $('#app').style.background = '';
  $('#dawn').style.cssText = '';
}
function dressPage(palette, from) {
  if (worn === palette) return;
  const first = !worn, app = $('#app'), dawn = $('#dawn');
  worn = palette;
  endDawn();
  const before = getComputedStyle(app).backgroundColor;
  paint(document.documentElement, { palette });
  $('meta[name="theme-color"]').setAttribute('content', palette.sky);
  if (first || !from || motionPaused || reduced.matches || themeSwitch.isTurning()) return;
  app.style.background = before;
  dawn.style.cssText = `background:${palette.sky};visibility:visible`;
  const at = `${from.x.toFixed(0)}px ${from.y.toFixed(0)}px`, far = Math.hypot(Math.max(from.x, app.offsetWidth - from.x), Math.max(from.y, app.offsetHeight - from.y));
  sunrise = dawn.animate([{ clipPath: `circle(0px at ${at})` }, { clipPath: `circle(${far.toFixed(0)}px at ${at})` }], { duration: DAWN_MS, easing: 'cubic-bezier(.4,0,.3,1)' });
  sunrise.onfinish = endDawn;
}
function darkenPage(share) {
  $('#night').style.opacity = share;
  $('#app').classList.toggle('is-night', share > DUSK);
}

async function bootShell() {
  applyPrefs(readPrefs(), { save: false });
  await loadRoster();
  try { await refreshConversations(); } catch {}
  renderTeam();
  rebuildExpressionBots();
}

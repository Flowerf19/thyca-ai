'use strict';
const IDLE_PREF_KEY = 'thyca.solar.idle';
function readIdleOptions() {
  const defaults = { autoComic: true, captions: true };
  try {
    const saved = JSON.parse(localStorage.getItem(IDLE_PREF_KEY)) || {};
    return Object.fromEntries(Object.entries(defaults).map(([key, value]) => [key, typeof saved[key] === 'boolean' ? saved[key] : value]));
  } catch { return defaults; }
}
const idleOptions = readIdleOptions();

function idleEligible(b) {
  return b.state === 'idle' && !b.mentioned && !activeGroup?.ids.includes(b.id);
}

function syncIdleControls() {
  $('#menu-shows').setAttribute('aria-checked', String(idleOptions.autoComic));
  $('#comic-auto-toggle').checked = idleOptions.autoComic;
  $('#comic-captions-toggle').checked = idleOptions.captions;
}

function setIdleOptions(options = {}) {
  Object.keys(idleOptions).forEach(key => { if (typeof options[key] === 'boolean') idleOptions[key] = options[key]; });
  try { localStorage.setItem(IDLE_PREF_KEY, JSON.stringify(idleOptions)); } catch {}
  syncIdleControls();
  syncShows();
  return { ...idleOptions };
}

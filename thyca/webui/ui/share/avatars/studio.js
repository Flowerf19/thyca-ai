'use strict';
const lab = { timers: [], mode: null, botId: null, lastChoice: 'idle', sample: '', ownsGroup: false, tab: 'work', idleTab: false, lastIdle: 'look' };

function studioTab(tabName) {
  const next = tabName === true ? 'idle' : (tabName === false ? 'work' : (['work', 'sig', 'idle'].includes(tabName) ? tabName : 'work'));
  lab.tab = next;
  lab.idleTab = next === 'idle';
  if ($('#lifecycle-panel')) $('#lifecycle-panel').hidden = next !== 'work';
  if ($('#signature-panel')) $('#signature-panel').hidden = next !== 'sig';
  if ($('#idle-panel')) $('#idle-panel').hidden = next !== 'idle';
  if ($('#lab-play')) $('#lab-play').hidden = next !== 'work';
  [['work', '#work-tab'], ['sig', '#sig-tab'], ['idle', '#idle-tab']].forEach(([key, sel]) => {
    const el = $(sel);
    if (!el) return;
    const active = key === next;
    el.setAttribute('aria-selected', String(active));
    el.tabIndex = active ? 0 : -1;
  });
  if ($('#lab-playback-note')) {
    $('#lab-playback-note').textContent = next === 'idle'
      ? 'Chỉ hành tinh đang rảnh mới tự tương tác; nhận việc thật sẽ ngắt tức thì.'
      : next === 'sig'
        ? 'Mỗi thiên thể có 2 biểu cảm thiên văn riêng biệt (Stage 3).'
        : 'Chọn biểu cảm để xem chuyển động trực tiếp.';
  }
}

function buildPlanetPicker(b) {
  const picker = $('#planet-picker');
  if (!picker || !b) return;
  const cur = planetFor(b);
  picker.innerHTML = SOLAR_PLANETS.map(p => {
    const isPressed = cur === p.id;
    const previewPal = typeof derivePalette === 'function' ? derivePalette(planetAccentHex(p.id), typeof isDarkMode === 'function' && isDarkMode()) : b.palette;
    const styleStr = previewPal && typeof paletteStyle === 'function' ? paletteStyle({ palette: previewPal }) : '';
    return `<button type="button" data-planet-choice="${p.id}" style="${styleStr}" aria-pressed="${isPressed}" aria-label="Thiên thể ${escapeHTML(p.name)} — ${escapeHTML(p.labelVi)}" title="${escapeHTML(p.desc)}"><span class="planet-preview">${avatar({ ...b, planet: p.id, palette: previewPal }, 'idle', 'expression-preview size-pick', { planet: p.id, compact: true, preview: true })}</span><strong>${escapeHTML(p.name)}</strong><small>${escapeHTML(p.labelVi)}</small></button>`;
  }).join('');
}

function syncAstronomyControls(b) {
  if (!b) return;
  const planet = planetFor(b);
  const meta = SOLAR_PLANET_BY_ID[planet];
  const ringEl = $('#studio-ring-toggle');
  const moonsEl = $('#studio-moons-toggle');
  if (ringEl) {
    ringEl.disabled = !meta?.ringCapable;
    ringEl.checked = ringEnabledFor(b, planet);
  }
  if (moonsEl) {
    moonsEl.disabled = !meta?.hasMoons;
    moonsEl.checked = moonsEnabledFor(b, planet);
  }
}

function buildSignatureGallery(b) {
  const grid = $('#signature-expression-grid');
  if (!grid || !b) return;
  const planet = planetFor(b);
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const pack = g.SolarPlanetPacks?.[planet];
  if (!pack || !pack.expressions) {
    grid.innerHTML = '';
    return;
  }
  grid.innerHTML = Object.values(pack.expressions).map((expr, i) =>
    `<button type="button" class="expression-tile" data-signature-choice="${escapeHTML(expr.id)}" style="${paletteStyle(b)}" aria-label="Thử tuyệt chiêu ${escapeHTML(expr.labelVi || expr.id)}"><span class="expression-index">${String(i + 1).padStart(2, '0')}</span>${avatar(b, 'idle', 'expression-preview', { planet, signature: expr.id, preview: true })}<strong>${escapeHTML(expr.labelVi || expr.id)}</strong><small>${escapeHTML(expr.id)}</small></button>`
  ).join('');
}

function buildComicGallery() {
  const grid = $('#comic-event-grid');
  if (!grid) return;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const catalog = g.SolarInteractions?.INTERACTION_CATALOG || {};
  const ids = g.SolarInteractions?.INTERACTION_IDS || [];
  grid.innerHTML = ids.map(id => {
    const def = catalog[id];
    return `<button type="button" class="comic-event-btn" data-comic-trigger="${escapeHTML(id)}"><strong>${escapeHTML(def.labelVi || id)}</strong><small>${escapeHTML(def.source)}</small></button>`;
  }).join('');
}

function buildIdleGallery(b) {
  if (!b) return;
  const grid = $('#idle-expression-grid');
  if (grid) {
    grid.innerHTML = Object.entries(idleCatalog).map(([key, v], i) => `<button type="button" class="expression-tile" data-idle-choice="${key}" style="${paletteStyle(b)}" aria-label="Thử cử chỉ ${v.label}" aria-pressed="${b.idle?.active === key}"><span class="expression-index">${String(i + 1).padStart(2, '0')}</span>${avatar(b, 'idle', 'expression-preview', { preview: true })}<strong>${v.label}</strong><small>${v.hint}</small></button>`).join('');
  }
  if ($('#idle-auto-toggle')) $('#idle-auto-toggle').checked = idleOptions.enabled;
  if ($('#rare-idle-toggle')) $('#rare-idle-toggle').checked = idleOptions.rareIdle;
  if ($('#comic-auto-toggle')) $('#comic-auto-toggle').checked = idleOptions.autoComic;
  if ($('#comic-captions-toggle')) $('#comic-captions-toggle').checked = idleOptions.captions;
  buildComicGallery();
}

function chooseIdle(key = null) {
  if (typeof run !== 'undefined' && run) {
    if (typeof toast === 'function') toast('Dừng lượt trả lời đang chạy trước khi thử cử chỉ rảnh.');
    return false;
  }
  stopLab(false);
  lab.botId = $('#expression-bot')?.value || null;
  lab.mode = 'idle-preview';
  lab.sample = '';
  studioTab('idle');
  const b = getBot(lab.botId);
  if (!b) return false;
  setState(b.id, 'idle', undefined, 0);
  const chosen = beginIdle(b.id, key, true);
  lab.lastIdle = chosen;
  if ($('#lab-stop')) $('#lab-stop').hidden = false;
  if (chosen && typeof announce === 'function') announce(b.name + ': ' + idleCatalog[chosen].label);
  return chosen;
}

function previewSignature(sigId) {
  const b = getBot($('#expression-bot')?.value || lab.botId);
  if (!b || !sigId) return false;
  stopLab(false);
  studioTab('sig');
  lab.botId = b.id;
  lab.mode = 'signature';
  const por = $('#lab-portrait .solar-host');
  if (por) syncAvatar(por, b, { signature: sigId, livePreview: true });
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const def = g.SolarPlanetPacks?.[planetFor(b)]?.expressions?.[sigId];
  if ($('#lab-state')) $('#lab-state').textContent = def?.labelVi || sigId;
  if ($('#lab-description')) $('#lab-description').textContent = def?.astronomyNote || 'Biểu cảm thiên văn đặc trưng của hành tinh này.';
  if ($('#lab-speech')) $('#lab-speech').textContent = sigId;
  if ($('#lab-stop')) $('#lab-stop').hidden = false;
  return true;
}

function buildExpressions() {
  const id = $('#expression-bot')?.value || (typeof selectedBot !== 'undefined' ? selectedBot : '') || bots[0]?.id || '';
  const b = getBot(id);
  if (!b) return;
  lab.botId = b.id;
  buildPlanetPicker(b);
  syncAstronomyControls(b);
  if ($('#expression-stage')) paint($('#expression-stage'), b);
  if ($('#group-preview')) paint($('#group-preview'), b);
  if ($('#lab-portrait')) $('#lab-portrait').innerHTML = avatar(b, b.state, 'lab-avatar size-xl', { livePreview: true });
  const tile = (s, i) => `<button type="button" class="expression-tile" data-expression="${s}" style="${paletteStyle(b)}" aria-pressed="${expressionFor(b) === s}" aria-label="Thử biểu cảm ${states[s][0]}"><span class="expression-index">${String(i + 1).padStart(2, '0')}</span>${avatar(b, s, 'expression-preview', { preview: true })}<strong>${states[s][0]}</strong><small>${states[s][2]}</small></button>`;
  if ($('#expression-grid')) $('#expression-grid').innerHTML = primaryStates.map(tile).join('');
  if ($('#expression-extras')) $('#expression-extras').innerHTML = extraStates.map((s, i) => tile(s, i + 8)).join('');
  const gpm = $('#group-preview-members');
  if (gpm) {
    const allBtn = `<button type="button" class="group-preview-member" data-speaker="" style="${paletteStyle(b)}" aria-label="Cả đội cùng làm" aria-pressed="${!activeGroup?.speaker}"><span>Cả đội cùng làm</span><small>Song song</small></button>`;
    gpm.innerHTML = allBtn + bots.map(x => `<button type="button" class="group-preview-member" data-speaker="${x.id}" style="${paletteStyle(x)}" aria-label="Cho ${x.name} nói" aria-pressed="false">${avatar(x, x.state, 'size-sm', { compact: true })}<span>${x.name}</span><small>Đang lắng nghe</small></button>`).join('');
  }
  buildSignatureGallery(b);
  buildIdleGallery(b);
  studioTab(lab.tab);
  refreshLab(b);
  if (typeof syncGroupAvatars === 'function') syncGroupAvatars();
}

function refreshLab(b) {
  if (!b || !$('#lab-state') || lab.botId !== b.id) return;
  if (lab.mode === 'signature') return;
  const state = expressionFor(b);
  const moment = state === 'idle' && b.idle?.active ? idleCatalog[b.idle.active] : null;
  const meta = SOLAR_PLANET_BY_ID[planetFor(b)];
  $('#lab-state').textContent = moment ? moment.label : states[state][1];
  if ($('#lab-description')) $('#lab-description').textContent = moment ? moment.detail : stateDetails[state];
  if ($('#lab-bot-name')) $('#lab-bot-name').textContent = meta ? `${b.name} · ${meta.name}` : b.name;
  $$('#idle-expression-grid [data-idle-choice]').forEach(t => t.setAttribute('aria-pressed', String(t.dataset.idleChoice === b.idle?.active)));
  $$('#expressions-dialog .expression-tile[data-expression]').forEach(t => t.setAttribute('aria-pressed', String(t.dataset.expression === state)));
  if ($('#lab-speech')) $('#lab-speech').textContent = lab.sample || (state === 'idle' && b.idle?.comment) || stateSummaries[state];
  const por = $('#lab-portrait .solar-host');
  if (por) syncAvatar(por, b, { livePreview: true });
  if ($('#group-preview')) $('#group-preview').hidden = lab.mode !== 'group';
  registerLiveRigs();
}

function stopLab(reset = true) {
  lab.timers.forEach(t => { clearTimeout(t); clearInterval(t); });
  lab.timers = [];
  if (lab.ownsGroup) {
    setGroupActivity(null);
    lab.ownsGroup = false;
  }
  const b = lab.botId ? getBot(lab.botId) : null;
  if (reset && b) {
    if (b.state !== 'idle') setState(b.id, 'idle', undefined, 0);
    if (typeof clearIdle === 'function') clearIdle(b, true);
  }
  lab.mode = null;
  lab.sample = '';
  if ($('#lab-stop')) $('#lab-stop').hidden = true;
  studioTab(lab.tab);
  if (b) refreshLab(b);
}

function labDelay(ms, fn) { lab.timers.push(setTimeout(fn, ms)); }

function labWriting() {
  const b = getBot($('#expression-bot')?.value || lab.botId);
  if (!b) return;
  const sample = 'Từng ý tưởng nhỏ ghép lại thành bản nháp rõ ràng.';
  let position = 0;
  setState(b.id, 'writing', undefined, 0);
  const timer = setInterval(() => {
    if (b.state !== 'writing') { clearInterval(timer); return; }
    const delta = sample.slice(position, position + 2);
    position += 2;
    lab.sample = sample.slice(0, position);
    if ($('#lab-speech')) $('#lab-speech').textContent = lab.sample;
    notifyText(b.id, delta);
    if (position >= sample.length) {
      clearInterval(timer);
      labDelay(350, () => {
        if (b.state === 'writing') {
          lab.mode = null;
          setState(b.id, 'done', undefined, 0);
          if ($('#lab-stop')) $('#lab-stop').hidden = true;
          if ($('#lab-playback-note')) $('#lab-playback-note').textContent = 'Đã xong một lượt · tự trở về nghỉ.';
        }
      });
    }
  }, 65);
  lab.timers.push(timer);
}

function chooseExpression(state) {
  const b = getBot($('#expression-bot')?.value || lab.botId);
  if (!b) return;
  if (typeof run !== 'undefined' && run) {
    if (typeof toast === 'function') toast('Dừng lượt minh họa đang chạy trước khi thử biểu cảm.');
    return;
  }
  stopLab(false);
  studioTab('work');
  lab.botId = b.id;
  lab.lastChoice = state;
  lab.sample = '';
  if (state === 'mention') {
    if (['offline', 'error'].includes(b.state)) setState(b.id, 'idle');
    mentionBot(b.id);
  } else if (state === 'writing') {
    lab.mode = 'writing';
    if ($('#lab-stop')) $('#lab-stop').hidden = false;
    labWriting();
  } else if (state === 'group') {
    lab.mode = 'group';
    lab.ownsGroup = true;
    const matchGroup = groups.find(g => Array.isArray(g.bots) && g.bots.includes(b.id));
    setState(b.id, 'group', undefined, 0);
    if (matchGroup) {
      setGroupActivity(matchGroup.id, b.id);
    } else if (typeof window !== 'undefined') {
      window.ThycaGroupSpeaker = b.id;
      if (typeof activeGroup !== 'undefined') activeGroup = { id: '__studio__', ids: bots.map(x => x.id), speaker: b.id, start: Date.now() };
      if (typeof syncGroupAvatars === 'function') syncGroupAvatars();
    }
    if ($('#lab-stop')) $('#lab-stop').hidden = false;
    if ($('#lab-playback-note')) $('#lab-playback-note').textContent = 'Chọn cả đội hoặc từng hành tinh đang nói.';
  } else {
    setState(b.id, state, undefined, state === 'thinking' ? 8 : 0);
  }
  refreshLab(b);
  if (typeof announce === 'function') announce(b.name + ': ' + states[state][0]);
}

function playLabSequence() {
  if (typeof run !== 'undefined' && run) {
    if (typeof toast === 'function') toast('Dừng lượt minh họa đang chạy trước khi thử biểu cảm.');
    return;
  }
  stopLab(false);
  studioTab('work');
  lab.botId = $('#expression-bot')?.value || null;
  lab.mode = 'sequence';
  lab.sample = '';
  setState(lab.botId, 'idle', undefined, 0);
  if ($('#lab-stop')) $('#lab-stop').hidden = false;
  if ($('#lab-playback-note')) $('#lab-playback-note').textContent = 'Nghỉ → chờ → nghĩ → làm → viết → xong';
  labDelay(650, () => setState(lab.botId, 'waiting', undefined, 0));
  labDelay(2300, () => setState(lab.botId, 'thinking', undefined, 1));
  labDelay(4800, () => setState(lab.botId, 'working', undefined, 3));
  labDelay(6800, labWriting);
}

function openExpressionStudio(pick) {
  const id = pick && getBot(pick) ? pick : (selectedBot || bots[0]?.id || '');
  const target = getBot(id);
  if (!target) return;
  stopLab(false);
  if ($('#expression-bot')) {
    $('#expression-bot').innerHTML = bots.map(b => `<option value="${b.id}"${b.id === id ? ' selected' : ''}>${b.name}</option>`).join('');
    $('#expression-bot').value = id;
  }
  lab.lastChoice = expressionFor(target);
  buildExpressions();
  $('#expressions-dialog')?.showModal();
  if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
}

$('#expression-bot')?.addEventListener('change', () => {
  stopLab();
  const b = getBot($('#expression-bot')?.value);
  if (!b) return;
  lab.lastChoice = expressionFor(b);
  buildExpressions();
});
$('#planet-picker')?.addEventListener('click', e => {
  const btn = e.target.closest('[data-planet-choice]');
  if (!btn) return;
  const id = $('#expression-bot')?.value;
  if ((window.ThycaShell || window.ThycaPrototype)?.setBotPlanet?.(id, btn.dataset.planetChoice)) buildExpressions();
});
$('#studio-ring-toggle')?.addEventListener('change', e => {
  const id = $('#expression-bot')?.value;
  if ((window.ThycaShell || window.ThycaPrototype)?.setBotRing?.(id, e.target.checked)) buildExpressions();
});
$('#studio-moons-toggle')?.addEventListener('change', e => {
  const id = $('#expression-bot')?.value;
  if ((window.ThycaShell || window.ThycaPrototype)?.setBotMoons?.(id, e.target.checked)) buildExpressions();
});
['#expression-grid', '#expression-extras'].forEach(selector => $(selector)?.addEventListener('click', e => {
  const button = e.target.closest('button[data-expression]');
  if (button) chooseExpression(button.dataset.expression);
}));
$('#signature-expression-grid')?.addEventListener('click', e => {
  const btn = e.target.closest('[data-signature-choice]');
  if (btn) previewSignature(btn.dataset.signatureChoice);
});
$('#comic-event-grid')?.addEventListener('click', e => {
  const btn = e.target.closest('[data-comic-trigger]');
  if (!btn) return;
  const ev = btn.dataset.comicTrigger;
  $('#expressions-dialog')?.close();
  if (typeof triggerSolarComic === 'function') triggerSolarComic(ev, { force: true });
});
$('#studio-a2a-demo')?.addEventListener('click', () => {
  if (bots.length < 2) return;
  $('#expressions-dialog')?.close();
  const a = bots[0].id;
  const b = bots[1].id;
  if (typeof triggerA2APingPong === 'function') {
    triggerA2APingPong(a, b, { isPong: false, showCaption: true });
    setTimeout(() => triggerA2APingPong(b, a, { isPong: true, showCaption: true }), 820);
  }
});
if ($('#lab-play')) $('#lab-play').onclick = playLabSequence;
if ($('#lab-replay')) $('#lab-replay').onclick = () => (lab.idleTab ? chooseIdle(lab.lastIdle) : chooseExpression(lab.lastChoice));
if ($('#lab-stop')) $('#lab-stop').onclick = () => stopLab();
if ($('#lab-done')) $('#lab-done').onclick = () => chooseExpression('done');
if ($('#work-tab')) $('#work-tab').onclick = () => { stopLab(false); studioTab('work'); };
if ($('#sig-tab')) $('#sig-tab').onclick = () => { stopLab(false); studioTab('sig'); };
if ($('#idle-tab')) $('#idle-tab').onclick = () => { stopLab(false); studioTab('idle'); };
$$('.studio-tab').forEach(tab => tab.addEventListener('keydown', e => {
  const order = ['#work-tab', '#sig-tab', '#idle-tab'].map(s => $(s)).filter(Boolean);
  const idx = order.indexOf(tab);
  if (idx === -1) return;
  let nextIdx = -1;
  if (e.key === 'ArrowRight') nextIdx = (idx + 1) % order.length;
  else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + order.length) % order.length;
  else if (e.key === 'Home') nextIdx = 0;
  else if (e.key === 'End') nextIdx = order.length - 1;
  if (nextIdx >= 0) {
    e.preventDefault();
    order[nextIdx].focus();
    order[nextIdx].click();
  }
}));
if ($('#idle-auto-toggle')) $('#idle-auto-toggle').onchange = e => setIdleOptions({ enabled: e.target.checked });
if ($('#rare-idle-toggle')) $('#rare-idle-toggle').onchange = e => setIdleOptions({ rareIdle: e.target.checked });
if ($('#comic-auto-toggle')) $('#comic-auto-toggle').onchange = e => setIdleOptions({ autoComic: e.target.checked });
if ($('#comic-captions-toggle')) $('#comic-captions-toggle').onchange = e => setIdleOptions({ captions: e.target.checked });
if ($('#idle-random')) $('#idle-random').onclick = () => chooseIdle();
if ($('#idle-expression-grid')) {
  $('#idle-expression-grid').onclick = e => {
    const btn = e.target.closest('[data-idle-choice]');
    if (btn) chooseIdle(btn.dataset.idleChoice);
  };
}
if ($('#group-preview-members')) {
  $('#group-preview-members').onclick = e => {
    const btn = e.target.closest('[data-speaker]');
    if (!btn || lab.mode !== 'group') return;
    const spk = btn.dataset.speaker || null;
    const matchGroup = spk
      ? groups.find(g => Array.isArray(g.bots) && g.bots.includes(spk))
      : groups[0];
    if (matchGroup) {
      setGroupActivity(matchGroup.id, spk);
    } else {
      if (typeof window !== 'undefined') window.ThycaGroupSpeaker = spk;
      if (typeof activeGroup !== 'undefined') activeGroup = { id: '__studio__', ids: bots.map(x => x.id), speaker: spk, start: activeGroup?.start || Date.now() };
      if (typeof syncGroupAvatars === 'function') syncGroupAvatars();
    }
    if (typeof announce === 'function') announce(spk ? getBot(spk).name + ' đang nói.' : 'Cả đội đang cùng làm.');
  };
}
$('#expressions-dialog')?.addEventListener('close', () => {
  stopLab();
  if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
});

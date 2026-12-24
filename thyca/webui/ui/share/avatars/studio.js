'use strict';
const MOODS = ['love', 'cold', 'scared', 'angry', 'dizzy', 'yawn'];
const MOOD_NOTES = { love: 'Khi được tặng trái tim.', cold: 'Khi dính mưa băng.', scared: 'Khi bị dọa.', angry: 'Khi bị trêu.', dizzy: 'Khi bị quay vòng.', yawn: 'Khi ngáp lây.' };
const lab = { timers: [], mode: null, botId: null, lastChoice: 'idle', sample: '', mood: '', staged: false, ownsGroup: false };
const labBot = () => getBot($('#expression-bot').value) || getBot(selectedBot) || bots[0];

function studioTab(name) {
  const scenes = name === 'scene';
  $('#lifecycle-panel').hidden = scenes;
  $('#scene-panel').hidden = !scenes;
  [['#work-tab', !scenes], ['#scene-tab', scenes]].forEach(([id, on]) => {
    $(id).setAttribute('aria-selected', String(on));
    $(id).tabIndex = on ? 0 : -1;
  });
}

const tileMarkup = (b, data, face, title, note) => `<button type="button" class="expression-tile" ${data} style="${paletteStyle(b)}" aria-pressed="false" aria-label="${escapeHTML(`Thử biểu cảm ${title}`)}">${avatar(b, 'idle', 'expression-preview size-md', { expression: face })}<strong>${escapeHTML(title)}</strong><small>${escapeHTML(note)}</small></button>`;
function buildPlanetPicker(b) {
  const worn = planetFor(b);
  $('#planet-picker').innerHTML = SOLAR_PLANETS.map(p => `<button type="button" data-planet-choice="${p.id}" style="${paletteStyle({ palette: AgentTheme.themeOf(p.color, themeMode()) })}" aria-pressed="${p.id === worn}" title="${escapeHTML(p.desc)}">${avatar({ id: b.id, planet: p.id }, 'idle', 'expression-preview size-pick')}<span>${escapeHTML(p.labelVi)}</span></button>`).join('');
}
function syncAstronomyControls(b) {
  const meta = SOLAR_PLANET_BY_ID[planetFor(b)], ring = $('#studio-ring-toggle'), moons = $('#studio-moons-toggle');
  Object.assign(ring, { disabled: !meta.ringCapable, checked: ringEnabledFor(b) });
  Object.assign(moons, { disabled: !meta.hasMoons, checked: moonsEnabledFor(b) });
}
function buildScenes() {
  $('#scene-grid').innerHTML = Object.entries(SCENES).map(([id, scene]) => {
    const source = scene.source || 'sun', who = bots.find(b => planetFor(b) === scene.source);
    return `<button type="button" class="expression-tile" data-scene="${id}" style="${paletteStyle({ palette: AgentTheme.themeOf(planetColor(source), themeMode()) })}"${dock.able(id) ? '' : ' disabled'}>${avatar(who || { id: source, planet: source }, 'idle', 'expression-preview size-md', { expression: scene.source ? 'happy' : 'yawn' })}<strong>${escapeHTML(scene.label)}</strong><small>${escapeHTML(!scene.source ? 'Ai cũng diễn được' : who ? who.name : `Cần ${SOLAR_PLANET_BY_ID[source].labelVi}`)}</small></button>`;
  }).join('');
}
function buildExpressions() {
  const b = labBot();
  if (!b) return;
  lab.botId = b.id;
  buildPlanetPicker(b);
  syncAstronomyControls(b);
  paint($('#expression-stage'), b);
  $('#lab-portrait').innerHTML = avatar(b, b.state, 'size-xl', { live: true });
  const tile = s => tileMarkup(b, `data-expression="${s}"`, s, states[s][0], states[s][2]);
  $('#expression-grid').innerHTML = primaryStates.map(tile).join('');
  $('#expression-extras').innerHTML = extraStates.map(tile).join('');
  $('#expression-moods').innerHTML = MOODS.map(id => tileMarkup(b, `data-mood="${id}"`, id, EXPRESSIONS.LIST[id].label, MOOD_NOTES[id])).join('');
  $('#group-preview-members').innerHTML = `<button type="button" class="group-preview-member" data-speaker=""><span>Cả đội cùng làm</span></button>${bots.map(x => `<button type="button" class="group-preview-member" data-speaker="${x.id}" style="${paletteStyle(x)}" aria-label="${escapeHTML(`Cho ${x.name} nói`)}">${avatar(x, 'idle', 'size-sm expression-preview')}<span>${escapeHTML(x.name)}<small>Đang lắng nghe</small></span></button>`).join('')}`;
  buildScenes();
  refreshLab(b);
}

function refreshLab(b) {
  if (lab.botId !== b.id || !$('#expressions-dialog').open) return;
  if (b.state !== 'idle') lab.mood = '';
  const state = expressionFor(b), mood = lab.mood && EXPRESSIONS.LIST[lab.mood], cat = $('#lab-portrait planet-cat');
  $('#lab-bot-name').textContent = `${b.name} · ${SOLAR_PLANET_BY_ID[planetFor(b)].labelVi}`;
  $('#lab-state').textContent = mood ? mood.label : states[state][1];
  $('#lab-description').textContent = mood ? MOOD_NOTES[lab.mood] : stateDetails[state];
  $('#lab-speech').textContent = lab.sample || (mood ? '' : stateSummaries[state]);
  if (cat) syncAvatar(cat, b, mood ? { expression: lab.mood } : {});
  $$('#expressions-dialog .expression-tile:not([data-scene])').forEach(t => t.setAttribute('aria-pressed', String(mood ? t.dataset.mood === lab.mood : t.dataset.expression === state)));
  $('#group-preview').hidden = lab.mode !== 'group';
  $('#lab-stop').hidden = !lab.mode;
}

function stopLab(reset = true) {
  lab.timers.forEach(t => { clearTimeout(t); clearInterval(t); });
  const { staged } = lab;
  Object.assign(lab, { timers: [], mode: null, sample: '', mood: '', staged: false });
  if (lab.ownsGroup) {
    lab.ownsGroup = false;
    setGroupActivity(null);
  }
  const b = getBot(lab.botId);
  if (!b) return;
  if (reset && staged && b.state !== 'idle' && !botHasRun(b.id)) setState(b.id, 'idle', undefined, 0);
  refreshLab(b);
}
function labFree() {
  if (!run) return true;
  toast('Dừng lượt trả lời đang chạy trước khi thử biểu cảm.');
  return false;
}
function labState(id, state, elapsed = 0) {
  lab.staged = true;
  setState(id, state, undefined, elapsed);
}
const labDelay = (ms, fn) => lab.timers.push(setTimeout(fn, ms));

function labWriting() {
  const b = labBot(), sample = 'Từng ý tưởng nhỏ ghép lại thành bản nháp rõ ràng.';
  let position = 0;
  labState(b.id, 'writing');
  const timer = setInterval(() => {
    if (b.state !== 'writing') { clearInterval(timer); return; }
    position += 2;
    lab.sample = sample.slice(0, position);
    $('#lab-speech').textContent = lab.sample;
    if (position < sample.length) return;
    clearInterval(timer);
    labDelay(350, () => {
      if (b.state !== 'writing') return;
      lab.mode = null;
      labState(b.id, 'done');
      $('#lab-playback-note').textContent = 'Đã xong một lượt · tự trở về nghỉ.';
    });
  }, 65);
  lab.timers.push(timer);
}
function labGroup(speaker) {
  const g = speaker ? groups.find(x => x.bots.includes(speaker)) : groups[0];
  if (g) { setGroupActivity(g.id, speaker); return; }
  activeGroup = { id: '__studio__', ids: bots.map(x => x.id), speaker, start: Date.now() };
  updateCards();
}

function chooseExpression(state) {
  const b = labBot();
  if (!b || !labFree()) return;
  stopLab(false);
  lab.botId = b.id;
  lab.lastChoice = state;
  if (state === 'mention') {
    if (['offline', 'error'].includes(b.state)) labState(b.id, 'idle');
    mentionBot(b.id);
  } else if (state === 'writing') {
    lab.mode = 'writing';
    labWriting();
  } else if (state === 'group') {
    Object.assign(lab, { mode: 'group', ownsGroup: true });
    labState(b.id, 'group');
    labGroup(b.id);
  } else labState(b.id, state, state === 'thinking' ? 8 : 0);
  refreshLab(b);
  announce(b.name + ': ' + states[state][0]);
}
function chooseMood(id) {
  const b = labBot();
  if (!b || !labFree()) return;
  stopLab();
  Object.assign(lab, { botId: b.id, mood: id });
  refreshLab(b);
  announce(`${b.name}: ${EXPRESSIONS.LIST[id].label}`);
}

function playLabSequence() {
  const b = labBot();
  if (!b || !labFree()) return;
  stopLab(false);
  Object.assign(lab, { botId: b.id, mode: 'sequence' });
  labState(b.id, 'idle');
  $('#lab-playback-note').textContent = 'Nghỉ → chờ → nghĩ → làm → viết → xong';
  labDelay(650, () => labState(b.id, 'waiting'));
  labDelay(2300, () => labState(b.id, 'thinking', 1));
  labDelay(4800, () => labState(b.id, 'working', 3));
  labDelay(6800, labWriting);
}

function openExpressionStudio(pick) {
  const b = getBot(pick) || labBot();
  if (!b) return;
  stopLab(false);
  rebuildExpressionBots();
  $('#expression-bot').value = b.id;
  lab.lastChoice = expressionFor(b);
  $('#lab-playback-note').textContent = 'Chọn biểu cảm để xem chuyển động trực tiếp.';
  $('#expressions-dialog').showModal();
  buildExpressions();
}

const restyle = change => { if (change($('#expression-bot').value)) buildExpressions(); };
$('#expression-bot').addEventListener('change', () => { stopLab(); buildExpressions(); });
$('#planet-picker').addEventListener('click', e => { const btn = e.target.closest('[data-planet-choice]'); if (btn) restyle(id => window.ThycaShell.setBotPlanet(id, btn.dataset.planetChoice)); });
$('#studio-ring-toggle').addEventListener('change', e => restyle(id => window.ThycaShell.setBotRing(id, e.target.checked)));
$('#studio-moons-toggle').addEventListener('change', e => restyle(id => window.ThycaShell.setBotMoons(id, e.target.checked)));
$('#lifecycle-panel').addEventListener('click', e => {
  const tile = e.target.closest('.expression-tile'), member = e.target.closest('[data-speaker]');
  if (tile?.dataset.mood) chooseMood(tile.dataset.mood);
  else if (tile) chooseExpression(tile.dataset.expression);
  else if (member && lab.mode === 'group') labGroup(member.dataset.speaker || null);
});
$('#scene-grid').addEventListener('click', e => {
  const tile = e.target.closest('[data-scene]');
  if (!tile) return;
  $('#expressions-dialog').close();
  dock.play(tile.dataset.scene);
});
$('#lab-play').onclick = playLabSequence;
$('#lab-replay').onclick = () => (lab.mood ? chooseMood(lab.mood) : chooseExpression(lab.lastChoice));
$('#lab-stop').onclick = () => stopLab();
$('#work-tab').onclick = () => studioTab('work');
$('#scene-tab').onclick = () => { stopLab(); studioTab('scene'); };
$('.studio-tabs').addEventListener('keydown', e => {
  const next = { ArrowRight: '#scene-tab', End: '#scene-tab', ArrowLeft: '#work-tab', Home: '#work-tab' }[e.key];
  if (!next) return;
  e.preventDefault();
  $(next).focus();
  $(next).click();
});
$('#comic-auto-toggle').onchange = e => setIdleOptions({ autoComic: e.target.checked });
$('#comic-captions-toggle').onchange = e => setIdleOptions({ captions: e.target.checked });
$('#expressions-dialog').addEventListener('close', () => { stopLab(); lab.botId = null; });

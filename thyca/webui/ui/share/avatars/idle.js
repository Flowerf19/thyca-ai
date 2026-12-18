'use strict';
const idleCatalog = {
  look: { label: 'Nhìn quanh', hint: 'Trái, phải, lên, xuống', detail: 'Đảo mắt quan sát xung quanh nhẹ nhàng cùng nhịp thở tự nhiên.', duration: 5200, weight: 28, quiet: 0, lines: ['Mình vẫn ở đây, cạnh ô chat này.', 'Ngó quanh trạm một chút nhé.'] },
  peek: { label: 'Tò mò', hint: 'Nghiêng sang ô chat', detail: 'Hơi nghiêng sang phía ô chat xem bạn sắp viết gì.', duration: 4400, weight: 16, quiet: 0, lines: ['Bạn đang nghĩ gì thế?', 'Chỗ này luôn sẵn sàng cho ý tưởng mới.'] },
  hum: { label: 'Vui vẻ', hint: 'Nhịp nhún nhẹ', detail: 'Đung đưa nhẹ đầy năng lượng trong lúc nghỉ.', duration: 4800, weight: 14, quiet: 8000, lines: ['Một nhịp nghỉ nhẹ nhàng.', 'Quỹ đạo hôm nay thật êm.'] },
  dream: { label: 'Mơ màng', hint: 'Nhìn lên khoảng xa', detail: 'Ngước nhìn khoảng không vũ trụ đầy sao.', duration: 5400, weight: 12, quiet: 0, lines: ['Một đám sao băng vừa lướt qua.', 'Ý tưởng hay hay ghé lúc yên tĩnh.'] },
  stretch: { label: 'Vươn vai', hint: 'Duỗi nhẹ rồi thả lỏng', detail: 'Co giãn nhẹ rồi quay lại trạng thái sẵn sàng.', duration: 4200, weight: 9, quiet: 16000, lines: ['Vươn vai một cái cho tỉnh táo.', 'Sẵn sàng vào việc bất cứ lúc nào.'] },
  sleepy: { label: 'Lim dim', hint: 'Gật gù một nhịp', detail: 'Chợp mắt nhẹ sau một khoảng yên tĩnh dài, gọi là tỉnh ngay.', duration: 5800, weight: 7, quiet: 55000, lines: ['Lim dim một nhịp nhỏ thôi…', 'Gọi @tên là mình tỉnh ngay.'] },
  wink: { label: 'Nháy mắt', hint: 'Nháy mắt thân thiện', detail: 'Nháy mắt tinh nghịch rồi trở lại ánh nhìn bình thường.', duration: 3400, weight: 8, quiet: 0, lines: ['Nháy mắt một cái cho vui!', 'Có mình trực ở đây rồi.'] },
  spark: { label: 'Lóe ý tưởng', hint: 'Lóe tia sáng nhỏ', detail: 'Ánh mắt sáng lên như vừa nảy ra ý tưởng thú vị.', duration: 4000, weight: 6, quiet: 14000, lines: ['Một tia sáng vừa lóe lên!', 'Biết đâu sắp có ý hay.'] },
};
const idleModes = Object.keys(idleCatalog);
const idleLabels = Object.fromEntries(idleModes.map(k => [k, idleCatalog[k].label]));
const idleNotes = Object.fromEntries(idleModes.map(k => [k, idleCatalog[k].detail]));
const IDLE_PREF_KEY = 'thyca.solar.idle';
function readIdleOptions() {
  const defaults = { enabled: true, comments: false, rareIdle: true, autoComic: true, captions: true };
  try {
    const raw = typeof localStorage !== 'undefined' ? JSON.parse(localStorage.getItem(IDLE_PREF_KEY) || 'null') : null;
    return raw && typeof raw === 'object' ? { ...defaults, ...raw } : defaults;
  } catch {
    return defaults;
  }
}
const idleOptions = readIdleOptions();
const idleClock = { lastCommentAt: Date.now() - 15000, lastInputAt: 0, nextComicAt: Date.now() + 24000 };
const between = (min, max) => min + Math.random() * (max - min);
bots.forEach((b, i) => {
  b.idle = { since: Date.now(), nextAt: Date.now() + between(3400, 6200) + i * 900, nextGaze: Date.now() + 1200 + i * 850, active: null, endsAt: 0, comment: '', commentUntil: 0, last: null, lastGaze: -1, recentComments: [] };
});

function idleEligible(b) {
  if (!b) return false;
  const away = typeof awayGroupFor === 'function' ? Boolean(awayGroupFor(b)) : Boolean(typeof activeGroup !== 'undefined' && activeGroup?.ids?.includes(b.id));
  return b.state === 'idle' && !b.mentioned && !away;
}

function paintIdle(b, mode) {
  if (mode !== undefined && b?.idle && typeof b.idle === 'object') b.idle.active = mode || null;
  if (typeof document === 'undefined' || !document.querySelectorAll) return;
  $$('.solar-host[data-bot-avatar="' + b.id + '"]:not(.expression-preview)').forEach(a => {
    const active = typeof b.idle === 'string' ? b.idle : b.idle?.active;
    if (idleEligible(b) && active) a.dataset.idle = active;
    else delete a.dataset.idle;
  });
}

function clearIdle(b, render = false) {
  if (!b?.idle || typeof b.idle !== 'object') return false;
  const changed = Boolean(b.idle.active || b.idle.comment);
  b.idle.active = null;
  b.idle.endsAt = 0;
  b.idle.comment = '';
  b.idle.commentUntil = 0;
  b.idle.nextAt = Date.now() + between(7000, 13000);
  b.idle.nextGaze = Date.now() + between(1100, 2600);
  if (typeof document !== 'undefined' && document.querySelectorAll) {
    $$('.solar-host[data-bot-avatar="' + b.id + '"]:not(.expression-preview)').forEach(a => {
      delete a.dataset.idle;
    });
  }
  if (render && changed && typeof updateCard === 'function') updateCard(b);
  return changed;
}

function randomIdle(b, forced = false) {
  const busyKinds = bots.filter(x => x !== b).map(x => x.idle?.active);
  const quiet = Date.now() - Math.max(b.idle.since, idleClock.lastInputAt);
  let choices = Object.entries(idleCatalog).filter(([key, v]) => key !== b.idle.last && !busyKinds.includes(key) && (forced || quiet >= v.quiet));
  if (!choices.length) choices = Object.entries(idleCatalog).filter(([key]) => key !== b.idle.last);
  let value = Math.random() * choices.reduce((sum, [, v]) => sum + v.weight, 0);
  return choices.find(([, v]) => (value -= v.weight) < 0)?.[0] || choices[0][0];
}

function idleComment(b, key) {
  const all = idleCatalog[key].lines;
  let choices = all.filter(line => !b.idle.recentComments.includes(line));
  if (!choices.length) choices = all.filter(line => line !== b.idle.recentComments.at(-1));
  const line = choices[Math.floor(Math.random() * choices.length)];
  b.idle.recentComments.push(line);
  b.idle.recentComments = b.idle.recentComments.slice(-3);
  return line;
}

function beginIdle(id, key = null, forced = false) {
  const b = getBot(id);
  if (!b || !idleEligible(b) || (key && !idleCatalog[key])) return false;
  if (!forced && !idleOptions.enabled) return false;
  key = key || randomIdle(b, forced);
  clearIdle(b);
  const moment = idleCatalog[key];
  const now = Date.now();
  b.idle.active = key;
  b.idle.last = key;
  b.idle.endsAt = now + moment.duration;
  b.idle.nextAt = b.idle.endsAt + between(8000, 17000);
  if (idleOptions.comments && (forced || (now - idleClock.lastCommentAt > 10000 && now - idleClock.lastInputAt > 5000 && Math.random() < 0.6))) {
    b.idle.comment = idleComment(b, key);
    b.idle.commentUntil = now + Math.max(7600, moment.duration + 1800);
    idleClock.lastCommentAt = now;
  }
  if (typeof updateCard === 'function') updateCard(b);
  return key;
}

function setIdleOptions(options = {}) {
  if (typeof options.enabled === 'boolean') idleOptions.enabled = options.enabled;
  if (typeof options.comments === 'boolean') idleOptions.comments = options.comments;
  if (typeof options.rareIdle === 'boolean') idleOptions.rareIdle = options.rareIdle;
  if (typeof options.autoComic === 'boolean') idleOptions.autoComic = options.autoComic;
  if (typeof options.captions === 'boolean') idleOptions.captions = options.captions;
  try {
    if (typeof localStorage !== 'undefined') localStorage.setItem(IDLE_PREF_KEY, JSON.stringify(idleOptions));
  } catch {}
  if (typeof ensureSolarDirector === 'function') {
    ensureSolarDirector()?.setCaptionsEnabled?.(idleOptions.captions);
  }
  bots.forEach(b => {
    if (options.enabled === false) {
      clearIdle(b);
      if (typeof interruptBotInteraction === 'function') interruptBotInteraction(b.id);
    }
    if (!idleOptions.comments) { b.idle.comment = ''; b.idle.commentUntil = 0; }
    if (typeof updateCard === 'function') updateCard(b);
  });
  if ($('#idle-auto-toggle')) $('#idle-auto-toggle').checked = idleOptions.enabled;
  if ($('#rare-idle-toggle')) $('#rare-idle-toggle').checked = idleOptions.rareIdle;
  if ($('#comic-auto-toggle')) $('#comic-auto-toggle').checked = idleOptions.autoComic;
  if ($('#comic-captions-toggle')) $('#comic-captions-toggle').checked = idleOptions.captions;
  return { ...idleOptions };
}

function idleInput(id) {
  idleClock.lastInputAt = Date.now();
  idleClock.nextComicAt = Math.max(idleClock.nextComicAt, Date.now() + 14000);
  const b = getBot(id);
  if (b && b.state === 'idle') clearIdle(b, true);
}

function idleTick() {
  if (typeof document === 'undefined' || document.hidden || motionPaused) return;
  if (typeof isVaultGateOpen === 'function' && isVaultGateOpen()) return;
  if (typeof isSidebarHidden === 'function' && isSidebarHidden()) return;
  const now = Date.now();
  bots.forEach(b => {
    if (!b.idle) return;
    if (!idleEligible(b)) {
      if (b.idle.active || b.idle.comment) clearIdle(b, true);
      return;
    }
    let changed = false;
    if (b.idle.active && now >= b.idle.endsAt) { b.idle.active = null; b.idle.nextGaze = now + between(1000, 2200); changed = true; }
    if (b.idle.comment && now >= b.idle.commentUntil) { b.idle.comment = ''; changed = true; }
    if (changed && typeof updateCard === 'function') updateCard(b);
    if (!idleOptions.enabled || ($('#expressions-dialog')?.open && typeof lab !== 'undefined' && lab.botId === b.id && !lab.idleTab) || (typeof lab !== 'undefined' && lab.botId === b.id && lab.mode && lab.mode !== 'idle-preview')) return;
    if (b.id === selectedBot && now - idleClock.lastInputAt < 6000) return;
    if (!b.idle.active && now >= b.idle.nextAt) {
      if (bots.filter(x => x.idle?.active).length >= 2) { b.idle.nextAt = now + between(1800, 3400); return; }
      beginIdle(b.id);
      return;
    }
  });
  if (idleOptions.enabled && idleOptions.autoComic && now >= idleClock.nextComicAt && now - idleClock.lastInputAt >= 12000 && !$('#expressions-dialog')?.open) {
    idleClock.nextComicAt = now + between(24000, 42000);
    const hasIdlePeers = bots.filter(idleEligible).length >= 2;
    const anyStreaming = typeof runs !== 'undefined' && runs && runs.size > 0;
    if (hasIdlePeers && !anyStreaming && typeof triggerSolarComic === 'function') {
      triggerSolarComic();
    }
  }
}

'use strict';
const states = {
  idle: ['Nghỉ', 'Sẵn sàng', 'Thở nhẹ · chớp mắt'],
  waiting: ['Đang chờ', 'Chờ bạn', 'Chờ tín hiệu kế tiếp'],
  thinking: ['Đang nghĩ', 'Đang suy nghĩ', 'Đeo kính · sắp xếp ý tưởng'],
  writing: ['Đang viết', 'Đang viết', 'Tập trung theo nhịp chữ'],
  working: ['Chạy việc', 'Đang làm việc', 'Tăng tốc xử lý công cụ'],
  done: ['Xong', 'Đã hoàn tất', 'Mắt cười ^ ^ · sao lóe sáng ✦'],
  error: ['Lỗi', 'Có lỗi xảy ra', 'Mắt X · báo sự cố'],
  offline: ['Offline', 'Mất kết nối', 'Ngủ say zZz · tạm nghỉ'],
  mention: ['Được gọi @', 'Bạn gọi mình?', 'Giật mình bật chấm than !'],
  confused: ['Bối rối', 'Cần làm rõ', 'Đổ mồ hôi · chờ xác nhận'],
  group: ['Phối hợp', 'Đang phối hợp', 'Hào hứng cùng đội'],
};
const STATES = states;
const primaryStates = ['idle', 'waiting', 'thinking', 'writing', 'working', 'done', 'error', 'offline'];
const extraStates = ['mention', 'confused', 'group'];
const stateAliases = {
  listening: 'waiting',
  resting: 'idle',
};
const internalStateAliases = {
  ...stateAliases,
  running: 'working',
  busy: 'working',
  streaming: 'writing',
  pause: 'waiting',
  paused: 'waiting',
  stuck: 'confused',
  stuck_retry: 'error',
  clarify: 'confused',
  ask_user: 'confused',
  private_followup: 'confused',
  disconnected: 'offline',
};
const stateSummaries = {
  idle: 'Sẵn sàng khi bạn cần',
  thinking: 'Đang suy nghĩ câu trả lời…',
  working: 'Đang xử lý công cụ…',
  writing: 'Đang viết phản hồi…',
  waiting: 'Đang chờ bước kế tiếp…',
  done: 'Hoàn tất lượt này',
  error: 'Gặp sự cố khi chạy',
  confused: 'Cần bạn làm rõ thêm',
  mention: 'Vừa được gọi tên',
  offline: 'Chưa kết nối',
  group: 'Đang trao đổi trong nhóm',
};
const stateDetails = {
  idle: 'Thở nhẹ, chớp mắt và thi thoảng đảo nhìn xung quanh cùng các vệ tinh.',
  thinking: 'Đeo kính suy ngẫm, mắt hướng lên khi sắp xếp ý tưởng.',
  working: 'Tăng nhịp tập trung cao độ khi chạy công cụ.',
  writing: 'Mắt đọc theo từng nhịp chữ đang gửi ra.',
  waiting: 'Lắng nghe êm dịu chờ tín hiệu kế tiếp.',
  done: 'Mắt cong vui vẻ và sao nhỏ lóe sáng.',
  error: 'Mắt X báo sự cố cần kiểm tra.',
  confused: 'Nhíu mày cùng giọt mồ hôi chờ bạn làm rõ hướng đi.',
  mention: 'Phản xạ bật chấm than khi được nhắc @tên.',
  offline: 'Ngủ say cùng zZz khi tạm nghỉ hoặc mất kết nối.',
  group: 'Phối hợp hào hứng trên mặt phẳng Hệ Mặt Trời cùng đồng đội.',
};

const SOLAR_PLANET_IDS = ['sun', 'mercury', 'venus', 'earth', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto'];
const SOLAR_PLANETS = [
  { id: 'sun', name: 'Sun', labelVi: 'Mặt Trời', desc: 'Ngôi sao trung tâm điều phối', accentLight: '#d07a14', accentDark: '#f2b449', hasDefaultRing: false, ringCapable: false, hasMoons: false },
  { id: 'mercury', name: 'Mercury', labelVi: 'Sao Thủy', desc: 'Nhanh nhẹn nhất hệ', accentLight: '#7b6e64', accentDark: '#b5a79b', hasDefaultRing: false, ringCapable: false, hasMoons: false },
  { id: 'venus', name: 'Venus', labelVi: 'Sao Kim', desc: 'Rực rỡ & ấm áp', accentLight: '#b87d2c', accentDark: '#e4b165', hasDefaultRing: false, ringCapable: false, hasMoons: false },
  { id: 'earth', name: 'Earth', labelVi: 'Trái Đất', desc: 'Cùng Mặt Trăng đồng hành', accentLight: '#287a8c', accentDark: '#5ac0d4', hasDefaultRing: false, ringCapable: false, hasMoons: true },
  { id: 'mars', name: 'Mars', labelVi: 'Sao Hỏa', desc: 'Phobos & Deimos quay quanh', accentLight: '#c44b2f', accentDark: '#ee7b5c', hasDefaultRing: false, ringCapable: true, hasMoons: true },
  { id: 'jupiter', name: 'Jupiter', labelVi: 'Sao Mộc', desc: 'Vệ tinh Galilean hùng hậu', accentLight: '#bf6930', accentDark: '#e8965d', hasDefaultRing: false, ringCapable: true, hasMoons: true },
  { id: 'saturn', name: 'Saturn', labelVi: 'Sao Thổ', desc: 'Vành đai Cassini & Titan', accentLight: '#9f7634', accentDark: '#dbb36d', hasDefaultRing: true, ringCapable: true, hasMoons: true },
  { id: 'uranus', name: 'Uranus', labelVi: 'Sao Thiên Vương', desc: 'Vành băng nghiêng 98°', accentLight: '#2f8290', accentDark: '#7fb2cc', hasDefaultRing: true, ringCapable: true, hasMoons: true },
  { id: 'neptune', name: 'Neptune', labelVi: 'Sao Hải Vương', desc: 'Gió siêu thanh & Triton', accentLight: '#315eb0', accentDark: '#6c9af0', hasDefaultRing: false, ringCapable: true, hasMoons: true },
  { id: 'pluto', name: 'Pluto', labelVi: 'Sao Diêm Vương', desc: 'Trái tim băng & Charon', accentLight: '#7b617b', accentDark: '#b89bb8', hasDefaultRing: false, ringCapable: false, hasMoons: true },
];
const SOLAR_PLANET_BY_ID = Object.fromEntries(SOLAR_PLANETS.map(p => [p.id, p]));
const DEFAULT_PLANET_POOL = ['earth', 'saturn', 'mars', 'jupiter', 'uranus', 'neptune', 'venus', 'mercury', 'pluto'];
const WELL_KNOWN_BOT_PLANETS = {
  thyca: 'sun',
  coder: 'earth',
  researcher: 'saturn',
  debugger: 'mars',
  architect: 'jupiter',
  ops: 'uranus',
  scribe: 'neptune',
  writer: 'venus',
  scout: 'mercury',
  archivist: 'pluto',
};

const stateTimers = new Map();
const mentionTimers = new Map();
const streamBoxes = new Map();
const rareIdleTimers = new Map();
let solarUidCounter = 0;
let solarMotionCtrl = null;
let solarDirector = null;
const directorBotByPlanet = new Map();
const directorPlanetByBot = new Map();
const shySavedExprs = new WeakMap();

function normalizeState(st) {
  const key = String(st || 'idle');
  return states[key] ? key : (internalStateAliases[key] || 'idle');
}

function expressionFor(b) {
  if (!b) return 'idle';
  if (b.mentioned && !['offline', 'error'].includes(b.state)) return 'mention';
  return normalizeState(b.state);
}

function stableIdHash(str) {
  let h = 2166136261;
  const s = String(str || '');
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function safeStorageGet(key) {
  try {
    return typeof localStorage !== 'undefined' ? localStorage.getItem(key) : null;
  } catch {
    return null;
  }
}

function planetFor(b) {
  if (!b) return 'sun';
  if (b.planet && SOLAR_PLANET_BY_ID[b.planet]) return b.planet;
  const saved = safeStorageGet('thyca.planet.' + b.id);
  if (saved && SOLAR_PLANET_BY_ID[saved]) return saved;
  if (b.system === true || b.id === 'thyca') return 'sun';
  if (b.avatar && b.avatar !== 'sun' && SOLAR_PLANET_BY_ID[b.avatar]) return b.avatar;
  const lowId = String(b.id || '').toLowerCase();
  if (WELL_KNOWN_BOT_PLANETS[lowId]) return WELL_KNOWN_BOT_PLANETS[lowId];
  return DEFAULT_PLANET_POOL[stableIdHash(lowId) % DEFAULT_PLANET_POOL.length];
}

function planetAccentHex(planetId, darkOverride) {
  const meta = SOLAR_PLANET_BY_ID[planetId] || SOLAR_PLANET_BY_ID.sun;
  const dark = typeof isDarkMode === 'function' ? isDarkMode(darkOverride) : false;
  return dark ? meta.accentDark : meta.accentLight;
}

function ringEnabledFor(b, planetId) {
  const p = planetId || planetFor(b);
  const meta = SOLAR_PLANET_BY_ID[p];
  if (!meta || !meta.ringCapable) return false;
  if (b && typeof b.ringEnabled === 'boolean') return b.ringEnabled;
  const saved = b ? safeStorageGet('thyca.ring.' + b.id) : null;
  if (saved === 'on') return true;
  if (saved === 'off') return false;
  return Boolean(meta.hasDefaultRing);
}

function moonsEnabledFor(b, planetId) {
  const p = planetId || planetFor(b);
  const meta = SOLAR_PLANET_BY_ID[p];
  if (!meta || !meta.hasMoons) return false;
  if (b && typeof b.moonsEnabled === 'boolean') return b.moonsEnabled;
  const saved = b ? safeStorageGet('thyca.moons.' + b.id) : null;
  if (saved === 'off') return false;
  return true;
}

function scopeBaseSvgString(rawSvg, uid) {
  const suffix = '-u' + String(uid);
  const ids = [];
  rawSvg.replace(/<(?:clipPath|radialGradient|linearGradient)\b[^>]*\bid="([^"]+)"/g, (m, id) => {
    ids.push(id);
    return m;
  });
  if (!ids.length) return rawSvg;
  let out = rawSvg;
  for (const oldId of ids) {
    const newId = oldId + suffix;
    out = out.split('id="' + oldId + '"').join('id="' + newId + '"');
    out = out.split('url(#' + oldId + ')').join('url(#' + newId + ')');
  }
  return out;
}

function injectSvgAttrs(svgText, attrs) {
  const idx = svgText.indexOf('<svg');
  if (idx === -1) return svgText;
  const end = svgText.indexOf('>', idx);
  if (end === -1) return svgText;
  let openTag = svgText.slice(idx, end);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === '') continue;
    const re = new RegExp('\\s' + k + '="[^"]*"');
    if (re.test(openTag)) {
      openTag = openTag.replace(re, ' ' + k + '="' + escapeHTML(String(v)) + '"');
    } else {
      openTag += ' ' + k + '="' + escapeHTML(String(v)) + '"';
    }
  }
  return svgText.slice(0, idx) + openTag + svgText.slice(end);
}

function composeSolarSvgMarkup(planetId, exprOrState, opts = {}) {
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const baseMap = g.SOLAR_BASE_SVGS || {};
  const composer = g.SolarAvatarComposer;
  const shared = g.SolarSharedExpressions;
  const raw = baseMap[planetId] || baseMap.sun || '';
  if (!raw || !composer) {
    return `<svg class="solar-avatar" viewBox="0 0 200 200" data-planet="${escapeHTML(planetId)}" aria-hidden="true"></svg>`;
  }
  const uid = ++solarUidCounter;
  const scoped = scopeBaseSvgString(raw, uid);
  const requested = opts.signature || exprOrState || 'idle';
  let composed;
  let resolvedExpr = requested;
  try {
    resolvedExpr = composer.resolveExpressionId(requested, planetId);
    composed = composer.composeSvgString(planetId, scoped, resolvedExpr);
  } catch {
    resolvedExpr = 'happy';
    composed = composer.composeSvgString(planetId, scoped, 'happy');
  }
  const thycaState = shared && Object.prototype.hasOwnProperty.call(shared.THYCA_STATE_MAP, String(exprOrState || ''))
    ? String(exprOrState)
    : (shared && shared.SHARED_EXPRESSIONS[resolvedExpr]?.thycaStates?.[0]) || '';
  const attrs = {
    'data-planet': planetId,
    'data-expression': resolvedExpr,
    'data-thyca-state': thycaState || null,
    'data-density': opts.compact ? 'compact' : null,
    'data-moons': opts.moonsEnabled === false ? 'off' : null,
    'data-motion': opts.staticMotion ? 'off' : 'on',
  };
  return injectSvgAttrs(composed, attrs);
}

function awayOrbitSvgMarkup() {
  return '<svg class="away-orbit-svg" viewBox="0 0 100 100" aria-hidden="true"><ellipse class="away-orbit-ring" cx="50" cy="50" rx="38" ry="17" transform="rotate(-14 50 50)"/><circle class="away-orbit-core" cx="50" cy="50" r="21"/></svg>';
}

function isCompactAvatar(extra, opts) {
  if (opts && typeof opts.compact === 'boolean') return opts.compact;
  const ex = String(extra || '') + ' ' + String(opts?.sizeClass || '');
  return /\b(size-sm|size-xs|size-pick|is-compact)\b/.test(ex);
}

function avatar(b, state = b?.state, extra = '', opts = {}) {
  const bot = b || { id: 'thyca', name: 'Thyca', state: 'idle' };
  const st = normalizeState(state || bot.state);
  const preview = Boolean(opts.preview || String(extra).includes('expression-preview'));
  const away = Boolean(opts.away);
  const expr = opts.signature
    ? String(opts.signature)
    : (opts.expression ? normalizeState(opts.expression) : (preview || away ? st : expressionFor(bot)));
  const planet = opts.planet && SOLAR_PLANET_BY_ID[opts.planet] ? opts.planet : planetFor(bot);
  const compact = isCompactAvatar(extra, opts);
  const moonsOn = opts.moonsEnabled !== undefined ? Boolean(opts.moonsEnabled) : moonsEnabledFor(bot, planet);
  const ringOn = opts.ringEnabled !== undefined ? Boolean(opts.ringEnabled) : ringEnabledFor(bot, planet);
  const variant = opts.variant || 'circle';
  const sizeCls = variant === 'stage' ? 'is-stage' : `is-circle ${opts.sizeClass || 'size-md'}`;
  const cls = [
    'solar-host',
    `variant-${variant}`,
    sizeCls,
    compact ? 'is-compact' : '',
    preview && !String(extra).includes('expression-preview') ? 'expression-preview' : '',
    extra || '',
  ].filter(Boolean).join(' ');
  const activeId = typeof activeSidebarBot === 'function' ? activeSidebarBot() : (typeof selectedBot !== 'undefined' ? selectedBot : null);
  const selAttr = activeId !== null ? ` data-selected="${bot.id === activeId}"` : '';
  const speakAttr = opts.speaking !== undefined ? ` data-speaking="${opts.speaking}"` : '';
  const awayAttr = away ? ' data-away="group"' : ' data-away="false"';
  const pal = bot.palette || (typeof derivePalette === 'function' ? derivePalette(bot.color || planetAccentHex(planet), typeof isDarkMode === 'function' && isDarkMode()) : null);
  const pStyle = pal && typeof paletteStyle === 'function' ? paletteStyle({ palette: pal }) : '';
  const inner = away
    ? awayOrbitSvgMarkup()
    : composeSolarSvgMarkup(planet, expr, {
      signature: opts.signature,
      compact,
      moonsEnabled: moonsOn,
      staticMotion: preview && !opts.livePreview,
    });
  return `<span class="${cls}" data-bot-avatar="${escapeHTML(bot.id)}" data-planet="${escapeHTML(planet)}" data-ring-pref="${ringOn ? 'on' : 'off'}" data-moons-pref="${moonsOn ? 'on' : 'off'}" data-state="${escapeHTML(st)}" data-expression="${escapeHTML(expr)}"${selAttr}${speakAttr}${awayAttr}${pStyle ? ` style="${pStyle}"` : ''} aria-hidden="true">${inner}</span>`;
}

function selectGroupDisplayMembers(members, opts = {}) {
  const list = Array.isArray(members) ? members.filter(Boolean) : [];
  const maxVisible = Number(opts.maxVisible) > 0 ? Number(opts.maxVisible) : 5;
  const speakerId = opts.speakerId || null;
  let chosen;
  if (list.length <= maxVisible) {
    chosen = [...list];
  } else {
    const score = (m) => {
      if (speakerId && m.id === speakerId) return 4;
      if (['working', 'thinking', 'writing', 'group'].includes(m.state)) return 3;
      if (planetFor(m) === 'sun') return 2;
      return 1;
    };
    chosen = [...list]
      .sort((a, b) => score(b) - score(a) || SOLAR_PLANET_IDS.indexOf(planetFor(a)) - SOLAR_PLANET_IDS.indexOf(planetFor(b)))
      .slice(0, maxVisible);
  }
  chosen.sort((a, b) => SOLAR_PLANET_IDS.indexOf(planetFor(a)) - SOLAR_PLANET_IDS.indexOf(planetFor(b)));
  return { shown: chosen, extra: Math.max(0, list.length - chosen.length) };
}

function renderGroupStageAvatar(members, opts = {}) {
  const { shown, extra } = selectGroupDisplayMembers(members, opts);
  const coordinating = Boolean(opts.coordinating || opts.active);
  const state = coordinating ? 'group' : 'idle';
  const speakerId = opts.speakerId || null;
  const presentSet = opts.presentIds instanceof Set
    ? opts.presentIds
    : (Array.isArray(opts.presentIds) ? new Set(opts.presentIds) : null);
  const hasSpeaker = Boolean(speakerId && shown.some(x => x.id === speakerId && (!presentSet || presentSet.has(x.id))));
  const slotsMarkup = shown.map((m) => {
    const planet = planetFor(m);
    const present = presentSet ? presentSet.has(m.id) : true;
    const isSpeaker = coordinating && present && hasSpeaker && speakerId === m.id;
    const isListener = coordinating && present && hasSpeaker && speakerId !== m.id;
    const pal = m.palette || (typeof derivePalette === 'function' ? derivePalette(m.color || planetAccentHex(planet), typeof isDarkMode === 'function' && isDarkMode()) : null);
    const pStyle = pal && typeof paletteStyle === 'function' ? paletteStyle({ palette: pal }) : '';
    const slotCls = [
      'group-slot',
      planet === 'sun' ? 'is-sun' : '',
      isSpeaker ? 'is-speaker' : '',
      isListener ? 'is-listener' : '',
    ].filter(Boolean).join(' ');
    const speakAttr = coordinating && present
      ? (hasSpeaker ? ` data-speaking="${isSpeaker}"` : ' data-working-together="true"')
      : '';
    const seatAttr = present ? '' : ' data-seat-empty="true"';
    const body = present
      ? composeSolarSvgMarkup(planet, isSpeaker ? 'group' : (coordinating ? 'idle' : normalizeState(m.state)), {
        compact: true,
        moonsEnabled: false,
        staticMotion: false,
      })
      : `<span class="group-slot-empty" aria-hidden="true"></span>`;
    return `<span class="${slotCls}" data-member-id="${escapeHTML(m.id)}" data-planet="${escapeHTML(planet)}"${speakAttr}${seatAttr}${pStyle ? ` style="${pStyle}"` : ''}>${body}</span>`;
  }).join('');
  const moreBadge = extra > 0
    ? `<span class="group-slot-more" aria-label="+${extra} bot">+${extra}</span>`
    : '';
  const totalShown = shown.length + (extra > 0 ? 1 : 0);
  return `<span class="solar-host variant-stage is-group-stage" data-group-stage="${escapeHTML(opts.groupId || 'group')}" data-state="${state}" data-coordinating="${coordinating}" aria-hidden="true"><span class="group-lineup" data-count="${totalShown}">${slotsMarkup}${moreBadge}</span></span>`;
}

function applyRingPrefToSvg(svg, planetId, enabled) {
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const ringApi = g.SolarRingSystem;
  if (!ringApi || !svg || !SOLAR_PLANET_BY_ID[planetId]?.ringCapable) return;
  try {
    const defSpec = ringApi.getDefaultRingSpec(planetId);
    if (!defSpec) return;
    ringApi.applyRingToSvg(svg, { ...defSpec, enabled: Boolean(enabled) }, planetId);
  } catch {}
}

function syncAvatar(el, b, opts = {}) {
  if (!el || !b) return;
  const st = normalizeState(opts.state || b.state);
  const away = Boolean(opts.away);
  const planet = opts.planet && SOLAR_PLANET_BY_ID[opts.planet] ? opts.planet : planetFor(b);
  const expr = opts.signature
    ? String(opts.signature)
    : (opts.expression ? normalizeState(opts.expression) : (away ? st : expressionFor(b)));
  const ringOn = opts.ringEnabled !== undefined ? Boolean(opts.ringEnabled) : ringEnabledFor(b, planet);
  const moonsOn = opts.moonsEnabled !== undefined ? Boolean(opts.moonsEnabled) : moonsEnabledFor(b, planet);
  const prevAway = el.dataset.away === 'group';
  const prevPlanet = el.dataset.planet;
  const prevRing = el.dataset.ringPref;

  el.dataset.state = st;
  el.dataset.expression = expr;
  el.dataset.planet = planet;
  el.dataset.ringPref = ringOn ? 'on' : 'off';
  el.dataset.moonsPref = moonsOn ? 'on' : 'off';
  el.dataset.away = away ? 'group' : 'false';
  const activeId = typeof activeSidebarBot === 'function' ? activeSidebarBot() : (typeof selectedBot !== 'undefined' ? selectedBot : null);
  if (activeId !== null) el.dataset.selected = String(b.id === activeId);
  if (opts.speaking !== undefined) el.dataset.speaking = String(opts.speaking);
  else delete el.dataset.speaking;
  if (typeof paint === 'function') paint(el, b);

  const svg = el.querySelector ? el.querySelector('svg.solar-avatar') : null;
  const needRebuild = prevAway !== away || prevPlanet !== planet || (!away && !svg);
  if (needRebuild) {
    if (svg && solarMotionCtrl) solarMotionCtrl.unregister(svg);
    const compact = el.classList?.contains('is-compact') || Boolean(opts.compact);
    const preview = el.classList?.contains('expression-preview');
    el.innerHTML = away
      ? awayOrbitSvgMarkup()
      : composeSolarSvgMarkup(planet, expr, {
        signature: opts.signature,
        compact,
        moonsEnabled: moonsOn,
        staticMotion: preview && !opts.livePreview,
      });
    const nextSvg = el.querySelector ? el.querySelector('svg.solar-avatar') : null;
    if (nextSvg) {
      applyRingPrefToSvg(nextSvg, planet, ringOn);
      if (solarMotionCtrl && !preview) {
        solarMotionCtrl.register(nextSvg, {
          state: st,
          autoIdle: st === 'idle' && !away,
          gaze: true,
          container: el,
        });
        if (typeof window !== 'undefined' && window.ThycaPeerExchange) {
          syncPeerGaze();
        }
      }
    }
    return;
  }

  if (away || !svg) return;
  if (moonsOn) svg.removeAttribute('data-moons');
  else svg.setAttribute('data-moons', 'off');
  const ringChanged = prevRing !== (ringOn ? 'on' : 'off');
  if (ringChanged) {
    applyRingPrefToSvg(svg, planet, ringOn);
  }
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const composer = g.SolarAvatarComposer;
  let exprChanged = false;
  if (composer && typeof composer.applyExpressionToSvg === 'function') {
    const targetExpr = opts.signature || expr;
    let resolvedTarget = String(targetExpr);
    if (typeof composer.resolveExpressionId === 'function') {
      try { resolvedTarget = composer.resolveExpressionId(targetExpr, planet); } catch {}
    }
    const curExpr = svg.getAttribute('data-expression');
    const curState = svg.getAttribute('data-thyca-state') || '';
    const isSigTarget = Boolean(opts.signature) || resolvedTarget.includes('/');
    exprChanged = curExpr !== resolvedTarget || (!isSigTarget && curState !== st);
    if (exprChanged) {
      try {
        composer.applyExpressionToSvg(svg, planet, targetExpr);
      } catch {}
    }
  }
  if (solarMotionCtrl && !el.classList?.contains('expression-preview')) {
    const needsMotionRefresh = exprChanged || ringChanged
      || (typeof solarMotionCtrl.getInstanceState === 'function' && !solarMotionCtrl.getInstanceState(svg));
    if (needsMotionRefresh) {
      const isSig = Boolean(opts.signature) || String(svg.getAttribute('data-expression') || '').includes('/');
      solarMotionCtrl.refreshExpression(svg, {
        state: isSig ? undefined : st,
        signatureMode: isSig,
        autoIdle: !isSig && st === 'idle',
        gaze: true,
        transition: 'auto',
        container: el,
      });
    }
  }
}

function ensureSolarMotion() {
  if (solarMotionCtrl || typeof document === 'undefined' || typeof window === 'undefined') return solarMotionCtrl;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const motionApi = g.SolarAvatarMotion;
  if (!motionApi || typeof motionApi.createController !== 'function') return null;

  solarMotionCtrl = motionApi.createController({
    enabled: !isSolarMotionPaused(),
    gazeEnabled: true,
    rareSignatureIdle: true,
    onRareIdle(svgEl, planetId, durationMs) {
      const host = svgEl && svgEl.closest ? svgEl.closest('.solar-host[data-bot-avatar]') : null;
      const botId = host?.dataset?.botAvatar;
      const b = botId && typeof getBot === 'function' ? getBot(botId) : null;
      if (!b || (typeof idleEligible === 'function' && !idleEligible(b))) {
        solarMotionCtrl?.clearRareIdle(svgEl);
        return;
      }
      if (typeof idleOptions === 'object' && (!idleOptions.enabled || idleOptions.rareIdle === false)) {
        solarMotionCtrl?.clearRareIdle(svgEl);
        return;
      }
      if (solarDirector && solarDirector.getState().activeCount > 0) {
        solarMotionCtrl?.clearRareIdle(svgEl);
        return;
      }
      const composer = g.SolarAvatarComposer;
      if (!composer) return;
      try {
        composer.applyExpressionToSvg(svgEl, planetId, 'primary');
        solarMotionCtrl.refreshExpression(svgEl, { signatureMode: true, autoIdle: false, gaze: true, transition: 'auto', container: host });
      } catch {
        return;
      }
      if (rareIdleTimers.has(botId)) clearTimeout(rareIdleTimers.get(botId));
      rareIdleTimers.set(botId, setTimeout(() => {
        rareIdleTimers.delete(botId);
        const cur = typeof getBot === 'function' ? getBot(botId) : null;
        if (!cur || cur.state !== 'idle' || cur.mentioned) return;
        if (typeof awayGroupFor === 'function' && awayGroupFor(cur)) return;
        syncAvatar(host, cur);
      }, durationMs || 2600));
    },
    onPet(svgEl) {
      spawnPetHeartFx(svgEl);
    },
    onPokeCombo(svgEl, level) {
      if (!svgEl || !level) return;
      const host = svgEl.closest ? svgEl.closest('.solar-host[data-bot-avatar]') : null;
      const botId = host?.dataset?.botAvatar;
      const b = botId && typeof getBot === 'function' ? getBot(botId) : null;
      if (!b || b.state !== 'idle') return;
      const planetId = planetFor(b);
      const expr = level === 'dizzy' ? 'confused' : level === 'teased' ? 'smug' : 'excited';
      const composer = g.SolarAvatarComposer;
      if (composer) {
        try {
          composer.applyExpressionToSvg(svgEl, planetId, expr);
          solarMotionCtrl?.refreshExpression(svgEl, { state: 'idle', autoIdle: false, gaze: true, transition: 'auto', container: host });
        } catch {}
      }
      setTimeout(() => {
        const cur = typeof getBot === 'function' ? getBot(botId) : null;
        if (cur && cur.state === 'idle' && host && host.isConnected) syncAvatar(host, cur);
      }, level === 'dizzy' ? 1600 : 1000);
    },
  });
  return solarMotionCtrl;
}

function spawnPetHeartFx(svgEl) {
  if (typeof document === 'undefined' || !svgEl || typeof svgEl.getBoundingClientRect !== 'function') return;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const heartSvg = g.SolarInteractions?.PROJECTILE_SVGS?.['mini-heart'];
  if (!heartSvg) return;
  const rect = svgEl.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const node = document.createElement('div');
  node.className = 'solar-pet-heart';
  node.style.left = Math.round(rect.left + rect.width * (0.38 + Math.random() * 0.24)) + 'px';
  node.style.top = Math.round(rect.top + rect.height * 0.14) + 'px';
  node.innerHTML = heartSvg;
  document.body.appendChild(node);
  setTimeout(() => { if (node.parentNode) node.remove(); }, 1100);
}

function ensureSolarDirector() {
  if (solarDirector || typeof document === 'undefined' || typeof window === 'undefined') return solarDirector;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const interApi = g.SolarInteractions;
  if (!interApi || typeof interApi.createDirector !== 'function') return null;
  const motion = ensureSolarMotion();
  solarDirector = interApi.createDirector({
    ringApi: g.SolarRingSystem || null,
    motionCtrl: motion,
    captionsEnabled: typeof idleOptions === 'object' ? idleOptions.captions !== false : true,
    canParticipate(key) {
      if (isSidebarHidden()) return false;
      const botId = directorBotByPlanet.get(key);
      if (!botId || typeof getBot !== 'function') return false;
      const b = getBot(botId);
      if (!b) return false;
      if (typeof idleEligible === 'function') return idleEligible(b);
      return b.state === 'idle' && !b.mentioned;
    },
  });
  return solarDirector;
}

function isSidebarHidden() {
  if (typeof document === 'undefined') return false;
  const shell = document.querySelector?.('.notebook-shell');
  if (!shell) return false;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const narrow = typeof g.matchMedia === 'function' && g.matchMedia('(max-width:850px)').matches;
  if (narrow) {
    const sb = document.getElementById?.('chat-sidebar');
    return Boolean(sb && !sb.classList?.contains('mobile-open'));
  }
  return shell.dataset?.sidebarCollapsed === 'true';
}

function isVaultGateOpen() {
  if (typeof document === 'undefined') return false;
  const gate = document.getElementById?.('vault-unlock-gate');
  if (gate && !gate.hidden) return true;
  if (document.documentElement?.dataset?.setupState === 'vault_locked') return true;
  return Boolean(document.getElementById?.('vault-dialog')?.open);
}

function isSolarMotionPaused() {
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  if (typeof motionPaused !== 'undefined' && motionPaused) return true;
  if (g.ThycaPaused) return true;
  if (typeof document !== 'undefined' && document.hidden) return true;
  if (typeof g.matchMedia === 'function' && g.matchMedia('(prefers-reduced-motion: reduce)').matches) return true;
  if (isVaultGateOpen()) return true;
  if (isSidebarHidden() && !document.getElementById?.('expressions-dialog')?.open) return true;
  return false;
}

function stopSidebarInteractions() {
  rareIdleTimers.forEach((id) => clearTimeout(id));
  rareIdleTimers.clear();
  if (solarDirector && typeof solarDirector.stopAll === 'function') {
    solarDirector.stopAll();
  }
  if (typeof document !== 'undefined' && document.querySelectorAll) {
    document.querySelectorAll('.solar-comic-callout, .solar-fx-node').forEach((n) => n.remove());
  }
  if (typeof bots !== 'undefined' && Array.isArray(bots) && typeof clearIdle === 'function') {
    bots.forEach((b) => clearIdle(b, false));
  }
}

function bindGentlePetAndPoke(hostEl) {
  if (!hostEl || hostEl.dataset.solarInteractive === '1' || hostEl.classList?.contains('expression-preview')) return;
  hostEl.dataset.solarInteractive = '1';
  let startX = null;
  let lastPet = 0;
  let holdTimer = null;
  hostEl.addEventListener('pointermove', (e) => {
    const motion = ensureSolarMotion();
    if (!motion || isSolarMotionPaused()) return;
    const rect = hostEl.getBoundingClientRect();
    if (!rect.height) return;
    const ly = e.clientY - rect.top;
    if (ly < 0 || ly > rect.height * 0.48) {
      startX = null;
      return;
    }
    if (startX === null) startX = e.clientX;
    const now = Date.now();
    if (Math.abs(e.clientX - startX) >= 28 && now - lastPet >= 1450) {
      startX = e.clientX;
      lastPet = now;
      const svg = hostEl.querySelector('svg.solar-avatar');
      if (svg) motion.pet(svg, 1500);
    }
  }, { passive: true });
  hostEl.addEventListener('pointerdown', (e) => {
    const motion = ensureSolarMotion();
    if (!motion || isSolarMotionPaused()) return;
    const rect = hostEl.getBoundingClientRect();
    if (!rect.height) return;
    const ly = e.clientY - rect.top;
    if (ly >= 0 && ly <= rect.height * 0.48) {
      clearTimeout(holdTimer);
      holdTimer = setTimeout(() => {
        const svg = hostEl.querySelector('svg.solar-avatar');
        if (svg) motion.pet(svg, 1500);
      }, 360);
    }
  }, { passive: true });
  const clearHold = () => {
    clearTimeout(holdTimer);
    holdTimer = null;
    startX = null;
  };
  hostEl.addEventListener('pointerup', clearHold, { passive: true });
  hostEl.addEventListener('pointercancel', clearHold, { passive: true });
  hostEl.addEventListener('pointerleave', clearHold, { passive: true });
  hostEl.addEventListener('click', () => {
    const motion = ensureSolarMotion();
    if (!motion || isSolarMotionPaused()) return;
    const svg = hostEl.querySelector('svg.solar-avatar');
    if (svg) motion.poke(svg);
  });
}

function registerLiveRigs() {
  if (typeof document === 'undefined' || !document.querySelectorAll) return;
  const motion = ensureSolarMotion();
  const dir = ensureSolarDirector();
  if (motion) motion.setEnabled(!isSolarMotionPaused());

  directorBotByPlanet.clear();
  directorPlanetByBot.clear();

  document.querySelectorAll('.solar-host:not(.expression-preview)').forEach((host) => {
    const botId = host.dataset?.botAvatar;
    const isGroupStage = host.classList?.contains('is-group-stage');
    if (isGroupStage) {
      host.querySelectorAll('.group-slot svg.solar-avatar').forEach((svg) => {
        const slot = svg.closest('.group-slot');
        const st = slot?.dataset?.speaking === 'true' ? 'group' : 'idle';
        if (motion) {
          motion.register(svg, { state: st, autoIdle: st === 'idle', gaze: true, container: slot });
        }
      });
      return;
    }
    const svg = host.querySelector ? host.querySelector('svg.solar-avatar') : null;
    if (!svg) return;
    const planet = host.dataset?.planet || svg.getAttribute('data-planet') || 'sun';
    const ringOn = host.dataset?.ringPref === 'on';
    applyRingPrefToSvg(svg, planet, ringOn);
    const st = normalizeState(host.dataset?.state || 'idle');
    if (motion) {
      motion.register(svg, {
        state: st,
        autoIdle: st === 'idle' && host.dataset?.away !== 'group',
        gaze: true,
        container: host,
      });
    }
    if (host.closest?.('.bot-card')) {
      bindGentlePetAndPoke(host);
    }
    if (dir && botId && host.closest?.('.bot-card') && host.dataset?.away !== 'group') {
      const hooks = {
        getMount: () => host,
        getSvg: () => host.querySelector('svg.solar-avatar'),
        getExpression: () => host.querySelector('svg.solar-avatar')?.getAttribute('data-expression') || 'happy',
        setExpression: (nextExpr) => {
          const curSvg = host.querySelector('svg.solar-avatar');
          const g = typeof globalThis !== 'undefined' ? globalThis : window;
          if (!curSvg || !g.SolarAvatarComposer) return;
          try {
            g.SolarAvatarComposer.applyExpressionToSvg(curSvg, planet, nextExpr);
            motion?.refreshExpression(curSvg, {
              signatureMode: String(nextExpr).includes('/'),
              autoIdle: false,
              gaze: true,
              transition: 'auto',
              container: host,
            });
          } catch {}
        },
        restoreExpression: () => {
          const b = typeof getBot === 'function' ? getBot(botId) : null;
          if (b && host.isConnected) syncAvatar(host, b);
        },
      };
      if (!directorBotByPlanet.has(planet)) {
        directorBotByPlanet.set(planet, botId);
        directorPlanetByBot.set(botId, planet);
        dir.registerAvatar(planet, hooks);
      }
    }
  });
  syncPeerGaze();
}

function interruptBotInteraction(botId) {
  if (rareIdleTimers.has(botId)) {
    clearTimeout(rareIdleTimers.get(botId));
    rareIdleTimers.delete(botId);
  }
  if (!solarDirector) return;
  const planet = directorPlanetByBot.get(botId);
  if (planet) solarDirector.interruptParticipant(planet);
}

function triggerSolarComic(eventId = null, opts = {}) {
  const dir = ensureSolarDirector();
  if (!dir || isSolarMotionPaused() || isSidebarHidden()) return null;
  return eventId ? dir.trigger(eventId, opts) : dir.triggerRandom();
}

function syncSolarMotionPause() {
  if (isSidebarHidden() || isVaultGateOpen()) stopSidebarInteractions();
  const paused = isSolarMotionPaused();
  if (solarMotionCtrl) solarMotionCtrl.setEnabled(!paused);
  if (!paused) wakeEyeLoop();
}

function setAvatarPointer(x, y) {
  if (!solarMotionCtrl || isSolarMotionPaused()) return;
  if (typeof solarMotionCtrl.setPointer === 'function') solarMotionCtrl.setPointer(x, y);
}

function visibleAnchorEl(el) {
  if (!el || el.isConnected === false || typeof el.getBoundingClientRect !== 'function') return null;
  const r = el.getBoundingClientRect();
  if (!r || !Number.isFinite(r.left) || !Number.isFinite(r.top)) return null;
  return (r.width > 0 || r.height > 0) ? el : null;
}

function botCommunicationAnchor(botId) {
  if (!botId || typeof document === 'undefined' || typeof document.querySelector !== 'function') return null;
  const card = document.getElementById?.('bot-' + botId) || document.querySelector(`.bot-card[data-bot-id="${botId}"]`);
  const candidates = [
    card?.querySelector?.('.card-stage svg.solar-avatar'),
    document.querySelector(`.group-slot[data-member-id="${botId}"] svg.solar-avatar`),
    card?.querySelector?.('.card-stage'),
    card,
    document.querySelector(`.rail-avatar[data-bot-id="${botId}"] svg.solar-avatar`),
    document.querySelector(`.rail-avatar[data-bot-id="${botId}"]`),
  ];
  for (const el of candidates) {
    if (visibleAnchorEl(el)) return el;
  }
  return candidates.find(Boolean) || null;
}

function peerGazePartnerFor(botId, ex) {
  if (!botId || !ex || !ex.a) return null;
  const peers = Array.isArray(ex.peers) && ex.peers.length ? ex.peers : (ex.b ? [ex.b] : []);
  if (!peers.length) return null;
  if (botId === ex.a) return ex.b || peers[0];
  if (peers.includes(botId)) return ex.a;
  return null;
}

function syncPeerGaze() {
  if (!solarMotionCtrl || typeof solarMotionCtrl.clearAllGazeTargets !== 'function') return;
  solarMotionCtrl.clearAllGazeTargets();
  if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  if (g.ThycaIsShy) return;

  document.querySelectorAll('.solar-host[data-peer-face]').forEach((host) => {
    if (host.classList?.contains('expression-preview')) return;
    const svg = host.querySelector?.('svg.solar-avatar');
    if (!svg) return;
    const side = host.dataset?.peerFace;
    if (side === 'left') solarMotionCtrl.setGazeTarget(svg, { dx: 1, dy: 0 });
    else if (side === 'right') solarMotionCtrl.setGazeTarget(svg, { dx: -1, dy: 0 });
  });

  const ex = g.ThycaPeerExchange;
  if (!ex || !ex.a) return;
  const peers = Array.isArray(ex.peers) && ex.peers.length ? ex.peers : (ex.b ? [ex.b] : []);
  if (!peers.length) return;

  const anchorCache = new Map();
  const anchorOf = (id) => {
    if (!anchorCache.has(id)) anchorCache.set(id, botCommunicationAnchor(id));
    return anchorCache.get(id);
  };

  const applyForBot = (botId) => {
    const targetId = peerGazePartnerFor(botId, ex);
    if (!targetId || targetId === botId) return;
    const targetEl = anchorOf(targetId);
    if (!targetEl) return;
    document.querySelectorAll(`.solar-host[data-bot-avatar="${botId}"]`).forEach((host) => {
      if (host.classList?.contains('expression-preview') || host.dataset?.peerFace) return;
      const svg = host.querySelector?.('svg.solar-avatar');
      if (svg && svg !== targetEl) solarMotionCtrl.setGazeTarget(svg, { el: targetEl });
    });
    document.querySelectorAll(`.group-slot[data-member-id="${botId}"]`).forEach((slot) => {
      const svg = slot.querySelector?.('svg.solar-avatar');
      if (svg && svg !== targetEl) solarMotionCtrl.setGazeTarget(svg, { el: targetEl });
    });
  };

  applyForBot(ex.a);
  peers.forEach(applyForBot);
}

function wakeEyeLoop() {
  if (!solarMotionCtrl) return;
  syncPeerGaze();
  if (isSolarMotionPaused()) return;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  if (g.ThycaChatFocused && typeof document !== 'undefined') {
    const input = document.getElementById('message');
    const r = input?.getBoundingClientRect?.();
    if (r && r.width && r.height) {
      solarMotionCtrl.setFocusPoint(r.left + r.width * 0.35, r.top + r.height * 0.5, 2200);
      return;
    }
  }
  if (g.ThycaGroupSpeaker && typeof document !== 'undefined') {
    const spkEl = document.querySelector(`.group-slot[data-member-id="${g.ThycaGroupSpeaker}"]`);
    const r = spkEl?.getBoundingClientRect?.();
    if (r && r.width && r.height) {
      solarMotionCtrl.setFocusPoint(r.left + r.width * 0.5, r.top + r.height * 0.5, 1800, spkEl.querySelector('svg.solar-avatar'));
    }
  }
}

function clearStreamBox(id) {
  const sb = streamBoxes.get(id);
  if (sb?.timer) clearTimeout(sb.timer);
  streamBoxes.delete(id);
}

function notifyText(id, delta) {
  const b = typeof getBot === 'function' ? getBot(id) : null;
  const text = String(delta || '');
  if (!b || b.state !== 'writing' || !text) return false;
  let sb = streamBoxes.get(id);
  if (!sb) {
    sb = { step: 0, gazeX: -3.2, timer: 0 };
    streamBoxes.set(id, sb);
  }
  sb.step += text.length;
  sb.gazeX = -3.4 + ((sb.step % 28) / 28) * 6.8;
  if (sb.timer) clearTimeout(sb.timer);
  sb.timer = setTimeout(() => {
    const cur = streamBoxes.get(id);
    if (cur) cur.gazeX = 0;
  }, 550);
  return true;
}

function setState(id, st, summary, elapsed) {
  const b = typeof getBot === 'function' ? getBot(id) : null;
  const mapped = internalStateAliases[st] || st;
  if (!b || !states[mapped]) return false;
  if (mapped === 'mention') return mentionBot(id);
  if (mapped !== 'idle') {
    interruptBotInteraction(id);
    if (typeof clearIdle === 'function') clearIdle(b);
  } else if (b.state !== 'idle') {
    if (typeof clearIdle === 'function') clearIdle(b);
    if (b.idle && typeof b.idle === 'object') b.idle.since = Date.now();
  }
  if (['error', 'offline'].includes(mapped) && typeof lab !== 'undefined' && lab.botId === id && lab.mode && typeof stopLab === 'function') {
    stopLab(false);
  }
  if (['error', 'offline'].includes(mapped) && typeof runs !== 'undefined' && runs) {
    const t = [...runs.values()].find(x => x.botId === id);
    if (t && typeof cancelTurn === 'function') {
      cancelTurn(
        t,
        mapped === 'offline' ? 'Kết nối đã ngắt. Phần đã viết được giữ lại.' : 'Lượt trả lời gặp lỗi. Bạn có thể thử lại.',
        mapped === 'offline' ? 'mất kết nối' : 'gặp lỗi',
      );
    }
  }
  clearTimeout(stateTimers.get(id));
  clearTimeout(mentionTimers.get(id));
  b.mentioned = false;
  b.revision = (b.revision || 0) + 1;
  b.state = mapped;
  b.summary = summary !== undefined ? String(summary) : '';
  if (elapsed !== undefined) b.elapsed = elapsed;
  if (mapped !== 'writing') clearStreamBox(id);
  if (['offline', 'error'].includes(mapped) && typeof activeGroup !== 'undefined' && activeGroup?.speaker === id) {
    activeGroup.speaker = null;
  }
  if (typeof updateCard === 'function') {
    updateCard(b);
  } else if (typeof document !== 'undefined' && document.querySelectorAll) {
    document.querySelectorAll(`.solar-host[data-bot-avatar="${id}"]:not(.expression-preview)`).forEach(el => syncAvatar(el, b));
  }
  if (['error', 'offline'].includes(mapped) && typeof announce === 'function') {
    announce(b.name + ': ' + states[mapped][1]);
  }
  if (mapped === 'done') {
    const revision = b.revision;
    stateTimers.set(id, setTimeout(() => {
      if (b.state === 'done' && b.revision === revision) setState(id, 'idle', 'Xong rồi. Mình vẫn ở đây khi bạn cần thêm.', 0);
    }, 1600));
  }
  return true;
}

function mentionBot(id) {
  const b = typeof getBot === 'function' ? getBot(id) : null;
  if (!b || ['offline', 'error'].includes(b.state)) return false;
  clearTimeout(mentionTimers.get(id));
  interruptBotInteraction(id);
  if (typeof clearIdle === 'function') clearIdle(b);
  b.mentioned = true;
  if (typeof updateCard === 'function') updateCard(b);
  mentionTimers.set(id, setTimeout(() => {
    b.mentioned = false;
    if (typeof updateCard === 'function') updateCard(b);
  }, 500));
  if (typeof announce === 'function') announce(b.name + ': Bạn gọi mình?');
  return true;
}

function applyShyStateToAll(shy, reveal) {
  if (typeof document === 'undefined' || !document.querySelectorAll) return;
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const composer = g.SolarAvatarComposer;
  document.querySelectorAll('.solar-host:not(.expression-preview)').forEach((el) => {
    el.classList.toggle('is-shy', shy);
    el.classList.toggle('is-reveal', shy && reveal);
    const svg = el.querySelector?.('svg.solar-avatar');
    if (!svg || !composer) return;
    const planet = el.dataset?.planet || 'sun';
    if (shy) {
      if (!shySavedExprs.has(svg)) shySavedExprs.set(svg, el.dataset?.expression || 'idle');
      const shyExpr = reveal ? 'confused' : 'sleep';
      try {
        composer.applyExpressionToSvg(svg, planet, shyExpr);
        solarMotionCtrl?.refreshExpression(svg, { state: reveal ? 'confused' : 'offline', autoIdle: false, gaze: false, transition: 'settle', container: el });
      } catch {}
    } else if (shySavedExprs.has(svg)) {
      const botId = el.dataset?.botAvatar;
      const b = botId && typeof getBot === 'function' ? getBot(botId) : null;
      shySavedExprs.delete(svg);
      if (b) syncAvatar(el, b);
    }
  });
}

function setAvatarShy(flag) {
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  g.ThycaIsShy = Boolean(flag);
  if (typeof document !== 'undefined') {
    document.body?.classList?.toggle?.('is-shy', g.ThycaIsShy);
    if (!g.ThycaIsShy) document.body?.classList?.remove?.('is-reveal');
  }
  applyShyStateToAll(g.ThycaIsShy, false);
}

function setAvatarReveal(flag) {
  const g = typeof globalThis !== 'undefined' ? globalThis : window;
  const show = Boolean(flag) && Boolean(g.ThycaIsShy);
  if (typeof document !== 'undefined') {
    document.body?.classList?.toggle?.('is-reveal', show);
  }
  if (g.ThycaIsShy) applyShyStateToAll(true, show);
}

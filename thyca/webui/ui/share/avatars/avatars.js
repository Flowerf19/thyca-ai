'use strict';
const states = {
  idle: ['Nghỉ', 'Sẵn sàng', 'Thở nhẹ · chớp mắt'],
  waiting: ['Đang chờ', 'Chờ bạn', 'Nhìn quanh chờ tín hiệu'],
  thinking: ['Đang nghĩ', 'Đang suy nghĩ', 'Công thức bay quanh đầu'],
  writing: ['Đang viết', 'Đang viết', 'Lè lưỡi tập trung'],
  working: ['Chạy việc', 'Đang làm việc', 'Cười tự tin'],
  done: ['Xong', 'Đã hoàn tất', 'Reo lên và nhảy'],
  error: ['Lỗi', 'Có lỗi xảy ra', 'Mắt X · xỉu ngang'],
  offline: ['Offline', 'Mất kết nối', 'Ngủ say zZz'],
  mention: ['Được gọi @', 'Bạn gọi mình?', 'Giật mình bật chấm than'],
  confused: ['Bối rối', 'Cần làm rõ', 'Dấu hỏi · đổ mồ hôi'],
  group: ['Phối hợp', 'Đang phối hợp', 'Hăng say cùng đội'],
};
const primaryStates = ['idle', 'waiting', 'thinking', 'writing', 'working', 'done', 'error', 'offline'];
const extraStates = ['mention', 'confused', 'group'];
const BUSY_STATES = ['thinking', 'writing', 'working', 'group'];
const internalStateAliases = {
  listening: 'waiting',
  resting: 'idle',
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
  idle: 'Thở nhẹ, chớp mắt và nhìn theo người đang được chọn. Rảnh lâu thì diễn một cảnh nhỏ.',
  thinking: 'Mắt ngước lên, công thức vật lý bay quanh đầu.',
  working: 'Cười tự tin, lắc lư theo nhịp chạy công cụ.',
  writing: 'Lè lưỡi tập trung, mắt chạy theo dòng chữ đang gửi ra.',
  waiting: 'Bình thản nhìn quanh, chờ tín hiệu kế tiếp.',
  done: 'Reo lên rồi nhảy một cái.',
  error: 'Mắt X, xỉu ngang, báo sự cố cần kiểm tra.',
  confused: 'Dấu hỏi trên đầu và giọt mồ hôi, chờ bạn làm rõ hướng đi.',
  mention: 'Giật mình, bật chấm than khi được nhắc @tên.',
  offline: 'Ngủ say cùng zZz khi tạm nghỉ hoặc mất kết nối.',
  group: 'Hăng say trao đổi cùng đồng đội.',
};

const SOLAR_PLANETS = [
  { id: 'sun', name: 'Sun', labelVi: 'Mặt Trời', desc: 'Ngôi sao trung tâm điều phối', color: '#cb8900', hasDefaultRing: false, ringCapable: false, hasMoons: false },
  { id: 'mercury', name: 'Mercury', labelVi: 'Sao Thủy', desc: 'Nhanh nhẹn nhất hệ', color: '#7a7693', hasDefaultRing: false, ringCapable: false, hasMoons: false },
  { id: 'venus', name: 'Venus', labelVi: 'Sao Kim', desc: 'Mây trắng ngọc trai & hơi nóng', color: '#c8818e', hasDefaultRing: false, ringCapable: false, hasMoons: false },
  { id: 'earth', name: 'Earth', labelVi: 'Trái Đất', desc: 'Cùng Mặt Trăng đồng hành', color: '#4a9874', hasDefaultRing: false, ringCapable: false, hasMoons: true },
  { id: 'mars', name: 'Mars', labelVi: 'Sao Hỏa', desc: 'Phobos & Deimos quay quanh', color: '#c25335', hasDefaultRing: false, ringCapable: true, hasMoons: true },
  { id: 'jupiter', name: 'Jupiter', labelVi: 'Sao Mộc', desc: 'Vệ tinh Galilean hùng hậu', color: '#c17841', hasDefaultRing: false, ringCapable: true, hasMoons: true },
  { id: 'saturn', name: 'Saturn', labelVi: 'Sao Thổ', desc: 'Vành đai Cassini & Titan', color: '#9e9454', hasDefaultRing: true, ringCapable: true, hasMoons: true },
  { id: 'uranus', name: 'Uranus', labelVi: 'Sao Thiên Vương', desc: 'Vành băng nghiêng 98°', color: '#429ba5', hasDefaultRing: true, ringCapable: true, hasMoons: true },
  { id: 'neptune', name: 'Neptune', labelVi: 'Sao Hải Vương', desc: 'Gió siêu thanh & Triton', color: '#3a6cce', hasDefaultRing: false, ringCapable: true, hasMoons: true },
  { id: 'pluto', name: 'Pluto', labelVi: 'Sao Diêm Vương', desc: 'Trái tim băng & Charon', color: '#8d6684', hasDefaultRing: false, ringCapable: false, hasMoons: true },
];
const SOLAR_PLANET_IDS = SOLAR_PLANETS.map(p => p.id);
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
const CAT_VARIANTS = { 'size-xs': 'mini', 'size-sm': 'mini', 'size-pick': 'mini', 'size-md': 'compact', 'size-xl': 'hero' };

const stateTimers = new Map();
const mentionTimers = new Map();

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
  try { return localStorage.getItem(key); }
  catch { return null; }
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

const planetColor = planet => SOLAR_PLANET_BY_ID[planet].color;

function ringEnabledFor(b, planetId = planetFor(b)) {
  const meta = SOLAR_PLANET_BY_ID[planetId];
  if (!meta?.ringCapable) return false;
  if (typeof b?.ringEnabled === 'boolean') return b.ringEnabled;
  const saved = b ? safeStorageGet('thyca.ring.' + b.id) : null;
  if (saved === 'on') return true;
  if (saved === 'off') return false;
  return meta.hasDefaultRing;
}

function moonsEnabledFor(b, planetId = planetFor(b)) {
  if (!SOLAR_PLANET_BY_ID[planetId]?.hasMoons) return false;
  if (typeof b?.moonsEnabled === 'boolean') return b.moonsEnabled;
  return !b || safeStorageGet('thyca.moons.' + b.id) !== 'off';
}

function catData(b, { state = b.state, expression, away = false } = {}) {
  const planet = planetFor(b), st = normalizeState(state);
  return {
    botAvatar: b.id,
    planet,
    ringPref: ringEnabledFor(b, planet) ? 'on' : 'off',
    moonsPref: moonsEnabledFor(b, planet) ? 'on' : 'off',
    state: st,
    expression: expression || (b.mentioned ? expressionFor(b) : st),
    away: String(Boolean(away)),
  };
}
const attributeOf = key => 'data-' + key.replace(/[A-Z]/g, letter => '-' + letter.toLowerCase());

/** Markup of one bot's cat. The size class picks how detailed it is drawn; `live` lets it move, otherwise it holds a pose. */
function avatar(b, state = b.state, size = 'size-md', { live = false, face, ...opts } = {}) {
  const variant = CAT_VARIANTS[size.split(' ').find(name => CAT_VARIANTS[name])];
  const data = { ...catData(b, { ...opts, state }), variant, still: String(!live), ...(face ? { peerFace: face } : {}) };
  return `<planet-cat class="${size}" ${Object.entries(data).map(([key, value]) => `${attributeOf(key)}="${escapeHTML(value)}"`).join(' ')} aria-hidden="true"></planet-cat>`;
}

function syncAvatar(el, b, opts = {}) {
  Object.entries(catData(b, opts)).forEach(([key, value]) => { if (el.dataset[key] !== value) el.dataset[key] = value; });
}

const byPlanetOrder = (a, b) => SOLAR_PLANET_IDS.indexOf(planetFor(a)) - SOLAR_PLANET_IDS.indexOf(planetFor(b));
function selectGroupDisplayMembers(members, { speakerId = null, maxVisible = 5 } = {}) {
  const score = m => {
    if (m.id === speakerId) return 4;
    if (BUSY_STATES.includes(m.state)) return 3;
    return planetFor(m) === 'sun' ? 2 : 1;
  };
  const chosen = members.length <= maxVisible ? [...members]
    : [...members].sort((a, b) => score(b) - score(a) || byPlanetOrder(a, b)).slice(0, maxVisible);
  return { shown: chosen.sort(byPlanetOrder), extra: members.length - chosen.length };
}

function renderGroupLineup(members, { groupId, speakerId = null, coordinating = false, presentIds, maxVisible } = {}) {
  const { shown, extra } = selectGroupDisplayMembers(members, { speakerId, maxVisible });
  const present = m => !presentIds || presentIds.includes(m.id);
  const talking = coordinating && shown.some(m => m.id === speakerId && present(m));
  const slots = shown.map(m => {
    const here = present(m), speaker = talking && m.id === speakerId;
    const role = talking && here ? (speaker ? ' is-speaker' : ' is-listener') : '';
    const mood = speaker ? 'group' : coordinating ? 'idle' : m.state;
    return `<span class="group-slot${role}" data-member-id="${escapeHTML(m.id)}" data-planet="${escapeHTML(planetFor(m))}"${here ? '' : ' data-seat-empty="true"'}>${here ? avatar(m, mood, 'size-sm') : `<svg class="empty-seat" viewBox="0 0 64 64" style="${paletteStyle(m)}"><use href="#i-seat"/></svg>`}</span>`;
  }).join('');
  const more = extra ? `<span class="group-slot-more" aria-label="+${extra} bot">+${extra}</span>` : '';
  return `<span class="group-lineup" data-group-stage="${escapeHTML(groupId)}" data-coordinating="${coordinating}" data-count="${shown.length + (extra ? 1 : 0)}" aria-hidden="true">${slots}${more}</span>`;
}


function setState(id, st, summary, elapsed) {
  const b = getBot(id);
  const mapped = internalStateAliases[st] || st;
  if (!b || !states[mapped]) return false;
  if (mapped === 'mention') return mentionBot(id);
  const failed = ['error', 'offline'].includes(mapped);
  if (failed && lab.botId === id && lab.mode) stopLab(false);
  if (failed) {
    const turn = [...runs.values()].find(x => x.botId === id);
    if (turn) {
      cancelTurn(
        turn,
        mapped === 'offline' ? 'Kết nối đã ngắt. Phần đã viết được giữ lại.' : 'Lượt trả lời gặp lỗi. Bạn có thể thử lại.',
        mapped === 'offline' ? 'mất kết nối' : 'gặp lỗi',
      );
    }
    if (activeGroup?.speaker === id) activeGroup.speaker = null;
  }
  clearTimeout(stateTimers.get(id));
  clearTimeout(mentionTimers.get(id));
  b.mentioned = false;
  b.revision += 1;
  b.state = mapped;
  b.summary = summary !== undefined ? String(summary) : '';
  if (elapsed !== undefined) b.elapsed = elapsed;
  updateCard(b);
  if (failed) announce(b.name + ': ' + states[mapped][1]);
  if (mapped === 'done') {
    const { revision } = b;
    stateTimers.set(id, setTimeout(() => {
      if (b.state === 'done' && b.revision === revision) setState(id, 'idle', 'Xong rồi. Mình vẫn ở đây khi bạn cần thêm.', 0);
    }, 1600));
  }
  return true;
}

function mentionBot(id) {
  const b = getBot(id);
  if (!b || ['offline', 'error'].includes(b.state)) return false;
  clearTimeout(mentionTimers.get(id));
  b.mentioned = true;
  updateCard(b);
  mentionTimers.set(id, setTimeout(() => {
    b.mentioned = false;
    updateCard(b);
  }, 500));
  announce(b.name + ': Bạn gọi mình?');
  return true;
}

(function (root) {
  'use strict';

  const THYCA_STATES = [
    'idle',
    'waiting',
    'thinking',
    'working',
    'writing',
    'done',
    'confused',
    'error',
    'mention',
    'offline',
    'group',
  ];

  const IDLE_MODES = [
    'look',
    'peek',
    'hum',
    'dream',
    'stretch',
    'sleepy',
    'wink',
    'spark',
    'shy',
  ];

  const IDLE_CATALOG = {
    look: {
      id: 'look',
      labelVi: 'Ngó quanh',
      hintVi: 'Đảo mắt quan sát xung quanh',
      durationMs: 3600,
      weight: 18,
    },
    peek: {
      id: 'peek',
      labelVi: 'Ngó nghiêng',
      hintVi: 'Nghiêng đầu liếc sang phải',
      durationMs: 2800,
      weight: 12,
    },
    hum: {
      id: 'hum',
      labelVi: 'Ngân nga',
      hintVi: 'Đung đưa vui vẻ, mắt híp nhẹ',
      durationMs: 3200,
      weight: 14,
    },
    dream: {
      id: 'dream',
      labelVi: 'Mơ màng',
      hintVi: 'Ngước nhìn mơ mộng lên cao',
      durationMs: 3800,
      weight: 12,
    },
    stretch: {
      id: 'stretch',
      labelVi: 'Vươn vai',
      hintVi: 'Giãn mình thư giãn, nheo mắt',
      durationMs: 2200,
      weight: 8,
    },
    sleepy: {
      id: 'sleepy',
      labelVi: 'Buồn ngủ',
      hintVi: 'Mắt lim dim gật gù nhẹ',
      durationMs: 3400,
      weight: 10,
    },
    wink: {
      id: 'wink',
      labelVi: 'Nháy mắt',
      hintVi: 'Nháy mắt trái tinh nghịch',
      durationMs: 1400,
      weight: 10,
    },
    spark: {
      id: 'spark',
      labelVi: 'Nảy ý tưởng',
      hintVi: 'Mắt sáng bừng chợt nảy ý hay',
      durationMs: 1600,
      weight: 8,
    },
    shy: {
      id: 'shy',
      labelVi: 'Ngại ngùng',
      hintVi: 'E thẹn né nhẹ, má ửng hồng',
      durationMs: 2600,
      weight: 8,
    },
  };

  const STATE_MOTION_CONFIG = {
    idle: {
      labelVi: 'Rảnh rỗi · Thở nhẹ & ngó quanh',
      trackWeight: 1.0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'wander',
    },
    waiting: {
      labelVi: 'Đang chờ · Nhịp thở chậm',
      trackWeight: 0.75,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    thinking: {
      labelVi: 'Suy nghĩ · Liếc góc trên phải',
      trackWeight: 0.35,
      restGazeX: 1.6,
      restGazeY: -1.4,
      scanMode: 'think',
    },
    working: {
      labelVi: 'Đang làm việc · Quét ngang tập trung',
      trackWeight: 0.25,
      restGazeX: 0,
      restGazeY: 0.1,
      scanMode: 'work',
    },
    writing: {
      labelVi: 'Đang viết · Lướt mắt trái sang phải',
      trackWeight: 0.2,
      restGazeX: 0,
      restGazeY: 0.25,
      scanMode: 'write',
    },
    done: {
      labelVi: 'Hoàn thành · Nhảy vui & lấp lánh',
      trackWeight: 0.85,
      restGazeX: 0,
      restGazeY: -0.35,
      scanMode: 'none',
    },
    confused: {
      labelVi: 'Bối rối · Nghiêng đầu & đổ mồ hôi',
      trackWeight: 0.45,
      restGazeX: -0.5,
      restGazeY: -0.4,
      scanMode: 'wander',
    },
    error: {
      labelVi: 'Báo lỗi · Lắc đầu X_X',
      trackWeight: 0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    mention: {
      labelVi: 'Được gọi tên · Giật mình !',
      trackWeight: 1.0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    offline: {
      labelVi: 'Ngoại tuyến · Ngủ say zZz',
      trackWeight: 0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    group: {
      labelVi: 'Họp nhóm · Liếc nhìn đồng đội',
      trackWeight: 0.45,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'group',
    },
  };

  function finiteOr(v, fallback) {
    return typeof v === 'number' && Number.isFinite(v) ? v : fallback;
  }

  function clamp(v, min, max) {
    const n = finiteOr(v, min);
    if (n < min) return min;
    if (n > max) return max;
    return n;
  }

  function lerp(a, b, t) {
    return a + (b - a) * clamp(t, 0, 1);
  }

  function fmt(n) {
    const clean = Math.round(finiteOr(n, 0) * 1000) / 1000;
    return Object.is(clean, -0) ? '0' : String(clean);
  }

  function randRange(min, max) {
    return min + Math.random() * (max - min);
  }

  function nowFallback() {
    if (typeof performance !== 'undefined' && typeof performance.now === 'function') {
      return performance.now();
    }
    return Date.now();
  }

  function isReducedMotion() {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return false;
    }
    try {
      return Boolean(window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    } catch (e) {
      return false;
    }
  }

  function hasAttr(el, name) {
    return Boolean(el && typeof el.getAttribute === 'function' && el.getAttribute(name) !== null);
  }

  function getAttr(el, name) {
    if (!el || typeof el.getAttribute !== 'function') return null;
    return el.getAttribute(name);
  }

  function setAttr(el, name, val) {
    if (el && typeof el.setAttribute === 'function') {
      el.setAttribute(name, String(val));
    }
  }

  function removeAttr(el, name) {
    if (el && typeof el.removeAttribute === 'function') {
      el.removeAttribute(name);
    }
  }

  const PLANET_PERSONALITIES = {
    sun: {
      breathRate: 0.96,
      breathAmp: 1.05,
      blinkScale: 1.05,
      idleWeights: { hum: 20, spark: 16, look: 14, wink: 12, dream: 10, peek: 8, stretch: 8, sleepy: 6, shy: 6 },
    },
    mercury: {
      breathRate: 1.32,
      breathAmp: 1.12,
      blinkScale: 0.78,
      idleWeights: { look: 24, peek: 18, spark: 18, wink: 12, hum: 10, stretch: 8, shy: 4, dream: 4, sleepy: 2 },
    },
    venus: {
      breathRate: 0.9,
      breathAmp: 0.96,
      blinkScale: 1.08,
      idleWeights: { wink: 22, hum: 18, dream: 14, shy: 12, look: 12, peek: 8, stretch: 8, spark: 4, sleepy: 2 },
    },
    earth: {
      breathRate: 1.0,
      breathAmp: 1.0,
      blinkScale: 1.0,
      idleWeights: { look: 18, hum: 16, wink: 14, peek: 12, spark: 12, dream: 10, stretch: 8, shy: 6, sleepy: 4 },
    },
    mars: {
      breathRate: 1.16,
      breathAmp: 1.08,
      blinkScale: 0.88,
      idleWeights: { peek: 20, spark: 18, look: 16, stretch: 14, hum: 10, wink: 8, shy: 6, dream: 4, sleepy: 4 },
    },
    jupiter: {
      breathRate: 0.78,
      breathAmp: 0.88,
      blinkScale: 1.24,
      idleWeights: { hum: 22, stretch: 16, sleepy: 16, look: 14, dream: 12, wink: 8, peek: 6, spark: 4, shy: 2 },
    },
    saturn: {
      breathRate: 0.84,
      breathAmp: 0.92,
      blinkScale: 1.18,
      idleWeights: { hum: 20, dream: 18, wink: 14, look: 12, stretch: 10, sleepy: 10, shy: 8, peek: 4, spark: 4 },
    },
    uranus: {
      breathRate: 0.8,
      breathAmp: 0.9,
      blinkScale: 1.22,
      idleWeights: { sleepy: 24, dream: 20, shy: 16, stretch: 12, hum: 10, look: 8, peek: 4, wink: 4, spark: 2 },
    },
    neptune: {
      breathRate: 1.04,
      breathAmp: 1.02,
      blinkScale: 1.04,
      idleWeights: { dream: 22, look: 16, hum: 14, wink: 12, peek: 10, spark: 10, stretch: 8, shy: 4, sleepy: 4 },
    },
    pluto: {
      breathRate: 1.12,
      breathAmp: 1.06,
      blinkScale: 0.92,
      idleWeights: { shy: 24, peek: 18, spark: 16, dream: 14, look: 10, sleepy: 8, hum: 6, wink: 2, stretch: 2 },
    },
  };

  const DEFAULT_PERSONALITY = PLANET_PERSONALITIES.earth;

  function detectPlanetId(svgEl, explicitPlanetId) {
    if (explicitPlanetId && Object.prototype.hasOwnProperty.call(PLANET_PERSONALITIES, explicitPlanetId)) {
      return explicitPlanetId;
    }
    const attrPlanet = getAttr(svgEl, 'data-planet');
    if (attrPlanet && Object.prototype.hasOwnProperty.call(PLANET_PERSONALITIES, attrPlanet)) {
      return attrPlanet;
    }
    const cls = String(getAttr(svgEl, 'class') || '');
    const m = cls.match(/\bplanet-([a-z]+)\b/);
    if (m && Object.prototype.hasOwnProperty.call(PLANET_PERSONALITIES, m[1])) {
      return m[1];
    }
    return null;
  }

  function getPersonality(planetId) {
    return (planetId && PLANET_PERSONALITIES[planetId]) || DEFAULT_PERSONALITY;
  }

  function pickWeightedIdle(excludeMode, planetId) {
    const weights = getPersonality(planetId).idleWeights;
    let total = 0;
    const pool = [];
    for (let i = 0; i < IDLE_MODES.length; i += 1) {
      const id = IDLE_MODES[i];
      if (id === excludeMode) continue;
      const item = IDLE_CATALOG[id];
      const w = (weights && weights[id]) || (item ? item.weight : 1);
      total += w;
      pool.push({ id: id, w: w });
    }
    if (!pool.length) return IDLE_MODES[0];
    let r = Math.random() * total;
    for (let i = 0; i < pool.length; i += 1) {
      r -= pool[i].w;
      if (r <= 0) return pool[i].id;
    }
    return pool[pool.length - 1].id;
  }

  function buildEyeTransform(cx, cy, gx, gy, sx, sy) {
    return (
      'translate(' +
      fmt(cx + gx) +
      ', ' +
      fmt(cy + gy) +
      ') scale(' +
      fmt(sx) +
      ', ' +
      fmt(sy) +
      ') translate(' +
      fmt(-cx) +
      ', ' +
      fmt(-cy) +
      ')'
    );
  }

  function buildMouthTransform(cy, scale) {
    return (
      'translate(0, ' +
      fmt(cy) +
      ') scale(' +
      fmt(scale) +
      ') translate(0, ' +
      fmt(-cy) +
      ')'
    );
  }

  function cloneOrbitSpec(spec) {
    return {
      id: spec.id,
      cx: spec.cx,
      cy: spec.cy,
      radius: spec.radius,
      rx: spec.rx,
      ry: spec.ry,
      inclinationDeg: spec.inclinationDeg,
      tiltDeg: spec.tiltDeg,
      eccentricity: spec.eccentricity,
      direction: spec.direction,
      speed: spec.speed,
      phase: spec.phase,
      phaseDeg: spec.phaseDeg,
      depthScale: spec.depthScale,
      baseX: spec.baseX,
      baseY: spec.baseY,
      alignTangent: spec.alignTangent,
      selfSpinDeg: spec.selfSpinDeg,
      trackEye: spec.trackEye,
    };
  }

  function applyOrbitSpecToRecord(o, spec) {
    o.id = spec.id;
    o.cx = spec.cx;
    o.cy = spec.cy;
    o.radius = spec.radius;
    o.rx = spec.rx;
    o.ry = spec.ry;
    o.inclinationDeg = spec.inclinationDeg;
    o.tiltDeg = spec.tiltDeg;
    o.eccentricity = spec.eccentricity;
    o.direction = spec.direction;
    o.speed = spec.speed;
    o.phase = spec.phase;
    o.phaseDeg = spec.phaseDeg;
    o.depthScale = spec.depthScale;
    o.baseX = spec.baseX;
    o.baseY = spec.baseY;
    o.alignTangent = spec.alignTangent;
    o.selfSpinDeg = spec.selfSpinDeg;
    o.trackEye = spec.trackEye;
  }

  function describeParent(el) {
    if (!el) return '';
    return String(getAttr(el, 'id') || getAttr(el, 'class') || '');
  }

  function reparentNode(el, targetParent, currentParent) {
    if (!el || !targetParent || typeof targetParent.appendChild !== 'function') {
      return currentParent || null;
    }
    const liveParent = el.parentNode || el.parentElement || currentParent || null;
    if (liveParent !== targetParent) {
      targetParent.appendChild(el);
    }
    return targetParent;
  }
  root.SolarMotionPresets = {
    THYCA_STATES: THYCA_STATES,
    IDLE_MODES: IDLE_MODES,
    IDLE_CATALOG: IDLE_CATALOG,
    STATE_MOTION_CONFIG: STATE_MOTION_CONFIG,
    PLANET_PERSONALITIES: PLANET_PERSONALITIES,
    DEFAULT_PERSONALITY: DEFAULT_PERSONALITY,
    finiteOr: finiteOr,
    clamp: clamp,
    lerp: lerp,
    fmt: fmt,
    randRange: randRange,
    nowFallback: nowFallback,
    isReducedMotion: isReducedMotion,
    hasAttr: hasAttr,
    getAttr: getAttr,
    setAttr: setAttr,
    removeAttr: removeAttr,
    detectPlanetId: detectPlanetId,
    getPersonality: getPersonality,
    pickWeightedIdle: pickWeightedIdle,
    buildEyeTransform: buildEyeTransform,
    buildMouthTransform: buildMouthTransform,
    cloneOrbitSpec: cloneOrbitSpec,
    applyOrbitSpecToRecord: applyOrbitSpecToRecord,
    describeParent: describeParent,
    reparentNode: reparentNode,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

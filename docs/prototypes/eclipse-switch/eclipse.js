(function (root) {
  'use strict';

  const TOTAL_MS = 1200;
  const SLIDE_MS = 520;
  const MOON_R = 11.4;
  const SUN_R = 10.3;
  const SUN_CX = 48;
  const MOON_HOME_X = 16;
  const TRAVEL = SUN_CX - MOON_HOME_X;
  const HANDOFF_MS = 240;
  const TAIL_MS = 34;
  const STAR_AREA = 1440 * 900 / 170;
  const SPARKLES = 7;
  const ROLES = ['sky', 'sheet', 'raised', 'bubble', 'chip', 'line', 'ink', 'muted', 'name', 'edge', 'fill', 'press', 'label'];
  const CRATERS = [
    [-4.2, -3.1, 2.5], [3.1, -4.8, 1.8], [4.6, 3.2, 2.7],
    [-2.8, 4.9, 2.1], [-6.1, 1.6, 1.4], [0.6, -0.2, 1.3], [2.4, 7.2, 1.2],
  ];

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smoothstep = (a, b, x) => {
    const t = clamp((x - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  };
  const easeInOutSine = (x) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(x, 0, 1));
  const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const rgbCss = (rgb) => `rgb(${Math.round(rgb[0])},${Math.round(rgb[1])},${Math.round(rgb[2])})`;
  const mixHex = (a, b, t) => {
    const ca = hexRgb(a), cb = hexRgb(b);
    return rgbCss(ca.map((v, i) => lerp(v, cb[i], t)));
  };
  const lerpRgb = (a, b, t) => a.map((v, i) => lerp(v, b[i], t));
  const trackSkin = (color) => ['light', 'dark'].map((mode) => {
    const theme = root.AgentTheme.themeOf(color, mode);
    const blend = (one, two, t) => lerpRgb(hexRgb(theme[one]), hexRgb(theme[two]), t);
    return { rim: blend('line', 'muted', 0.25), top: blend('line', 'muted', 0.32), bottom: blend('chip', 'raised', 0.15) };
  });
  const ignoreAbort = (err) => {
    if (!err || err.name !== 'AbortError') setTimeout(() => { throw err; }, 0);
  };

  function svgMarkup(id) {
    const craters = CRATERS.map(([x, y, r]) =>
      `<circle cx="${x}" cy="${y}" r="${r}" fill="#7b7f8c" /><circle cx="${x + 0.45}" cy="${y - 0.45}" r="${r * 0.78}" fill="#dfe0e5" opacity="0.5" />`
    ).join('');
    return `<svg class="eclipse-art" viewBox="0 0 64 32" aria-hidden="true" focusable="false">
  <defs>
    <linearGradient id="${id}-track" x1="0" y1="0" x2="0" y2="1">
      <stop class="eclipse-track-top" offset="0" />
      <stop class="eclipse-track-bottom" offset="1" />
    </linearGradient>
    <radialGradient id="${id}-halo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#fff0b8" stop-opacity="0.9" />
      <stop offset="0.5" stop-color="#ffe17d" stop-opacity="0.38" />
      <stop offset="1" stop-color="#ffd469" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="${id}-coronahalo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#fff8e4" stop-opacity="0.62" />
      <stop offset="0.48" stop-color="#f4ecd8" stop-opacity="0.22" />
      <stop offset="1" stop-color="#f4ecd8" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="${id}-sun" cx="50%" cy="44%" r="58%">
      <stop class="e-sun-0" offset="0" />
      <stop class="e-sun-1" offset="0.66" />
      <stop class="e-sun-2" offset="1" />
    </radialGradient>
    <linearGradient id="${id}-moon" x1="1" y1="0.34" x2="0" y2="0.66">
      <stop class="e-moon-lit" offset="0" />
      <stop class="e-moon-shade" offset="1" />
    </linearGradient>
    <radialGradient id="${id}-flash" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.98" />
      <stop offset="0.35" stop-color="#fff2bd" stop-opacity="0.6" />
      <stop offset="1" stop-color="#ffe08a" stop-opacity="0" />
    </radialGradient>
    <clipPath id="${id}-clip"><rect x="1.8" y="1.8" width="60.4" height="28.4" rx="14.2" /></clipPath>
  </defs>
  <rect class="eclipse-track-rim" x="0.4" y="0.4" width="63.2" height="31.2" rx="15.6" />
  <rect x="1.3" y="1.3" width="61.4" height="29.4" rx="14.7" fill="url(#${id}-track)" />
  <g clip-path="url(#${id}-clip)">
    <circle class="e-halo" cx="${SUN_CX}" cy="16" r="19" fill="url(#${id}-halo)" />
    <circle class="e-corona-halo" cx="${SUN_CX}" cy="16" r="26" fill="url(#${id}-coronahalo)" opacity="0" />
    <circle class="e-sun" cx="${SUN_CX}" cy="16" r="${SUN_R}" fill="url(#${id}-sun)" />
    <circle class="e-moon" cx="${MOON_HOME_X}" cy="16" r="${MOON_R}" fill="url(#${id}-moon)" />
    <g class="e-craters" transform="translate(${MOON_HOME_X} 16)">${craters}</g>
    <circle class="e-corona" cx="${MOON_HOME_X}" cy="16" r="${MOON_R + 0.25}" fill="none" stroke="#fff8e6" stroke-width="0.95" opacity="0" />
    <circle class="e-corona-soft" cx="${MOON_HOME_X}" cy="16" r="${MOON_R + 0.4}" fill="none" stroke="#fff4d4" stroke-width="2.4" opacity="0" />
    <g class="e-diamond" opacity="0" transform="translate(58 14)">
      <circle r="7.5" fill="url(#${id}-flash)" />
      <path d="M -5.4 0 L -0.85 -0.85 L 0 -5.4 L 0.85 -0.85 L 5.4 0 L 0.85 0.85 L 0 5.4 L -0.85 0.85 Z" fill="#fffdf2" />
      <circle r="1.75" fill="#ffffff" />
    </g>
  </g>
</svg>`;
  }

  function buildRefs(button) {
    const q = (sel) => button.querySelector(sel);
    return {
      rim: q('.eclipse-track-rim'),
      trackTop: q('.eclipse-track-top'),
      trackBottom: q('.eclipse-track-bottom'),
      moon: q('.e-moon'),
      craters: q('.e-craters'),
      moonLit: q('.e-moon-lit'),
      moonShade: q('.e-moon-shade'),
      sun0: q('.e-sun-0'),
      sun1: q('.e-sun-1'),
      sun2: q('.e-sun-2'),
      halo: q('.e-halo'),
      coronaHalo: q('.e-corona-halo'),
      corona: q('.e-corona'),
      coronaSoft: q('.e-corona-soft'),
      diamond: q('.e-diamond'),
    };
  }

  function renderProgress(refs, p, [light, dusk]) {
    const track = (part) => rgbCss(lerpRgb(light[part], dusk[part], p));
    refs.rim.setAttribute('fill', track('rim'));
    refs.trackTop.setAttribute('stop-color', track('top'));
    refs.trackBottom.setAttribute('stop-color', track('bottom'));
    const mx = MOON_HOME_X + TRAVEL * p;
    const overlap = clamp((MOON_R + SUN_R - (SUN_CX - (MOON_HOME_X + TRAVEL * p))) / (SUN_R * 1.6), 0, 1);
    const dark = smoothstep(0.05, 0.92, overlap);
    refs.moon.setAttribute('cx', mx.toFixed(3));
    refs.craters.setAttribute('transform', `translate(${mx.toFixed(3)} 16)`);
    refs.craters.setAttribute('opacity', (0.62 * (1 - dark)).toFixed(3));
    refs.moonLit.setAttribute('stop-color', mixHex('#dedfe4', '#191c27', dark));
    refs.moonShade.setAttribute('stop-color', mixHex('#8d919e', '#0b0d14', dark));
    const heat = smoothstep(0.1, 0.88, p);
    refs.sun0.setAttribute('stop-color', mixHex('#fff8d6', '#ffc069', heat));
    refs.sun1.setAttribute('stop-color', mixHex('#ffe066', '#f57a1f', heat));
    refs.sun2.setAttribute('stop-color', mixHex('#f8c23a', '#d94e0f', heat));
    refs.halo.setAttribute('opacity', (0.85 * (1 - smoothstep(0.55, 0.92, p))).toFixed(3));
    const corona = smoothstep(0.87, 0.975, p);
    refs.coronaHalo.setAttribute('opacity', (corona * 0.95).toFixed(3));
    refs.corona.setAttribute('cx', mx.toFixed(3));
    refs.corona.setAttribute('opacity', corona.toFixed(3));
    refs.coronaSoft.setAttribute('cx', mx.toFixed(3));
    refs.coronaSoft.setAttribute('opacity', (corona * 0.32).toFixed(3));
    const flash = Math.exp(-Math.pow((p - 0.942) / 0.03, 2));
    const fx = mx + MOON_R * Math.cos(-0.17);
    const fy = 16 + MOON_R * Math.sin(-0.17);
    const scale = 0.65 + 0.45 * flash;
    refs.diamond.setAttribute('transform', `translate(${fx.toFixed(2)} ${fy.toFixed(2)}) scale(${scale.toFixed(3)})`);
    refs.diamond.setAttribute('opacity', flash.toFixed(3));
  }

  function originOf(button) {
    const rect = button.getBoundingClientRect();
    const unit = rect.height / 32;
    const cx = rect.left + 48 * unit;
    const cy = rect.top + 16 * unit;
    const rim = MOON_R * unit;
    const maxRadius = Math.max(
      Math.hypot(cx, cy), Math.hypot(window.innerWidth - cx, cy),
      Math.hypot(cx, window.innerHeight - cy), Math.hypot(window.innerWidth - cx, window.innerHeight - cy),
    ) + 4;
    return { cx, cy, rim, unit, maxRadius };
  }

  function spiralPoint(p, u) {
    const r = p.r0 + (p.r1 - p.r0) * Math.pow(u, 0.84);
    const a = p.a0 + p.spin * Math.pow(u, 0.72);
    return [p.cx + r * Math.cos(a), p.cy + r * Math.sin(a)];
  }

  function makeParticles(origin, toDark) {
    const list = [];
    const count = 1100;
    const spinDir = toDark ? -1 : 1;
    const reach = Math.min(820, Math.max(540, origin.rim * 9));
    for (let i = 0; i < count; i++) {
      const birth = toDark ? 415 + Math.random() * 245 : 20 + Math.random() * 460;
      const life = toDark ? 360 + Math.random() * 160 : 360 + Math.random() * 220;
      list.push({
        birth,
        life,
        a0: Math.random() * Math.PI * 2,
        spin: spinDir * (1.5 + Math.random() * 1.1),
        r0: origin.rim + 6 * origin.unit,
        r1: origin.rim + 40 + Math.pow(Math.random(), 1.35) * (reach - 40) + 24,
        w: 1.5 + Math.random() * 1.3,
        alpha: 0.72 + Math.random() * 0.28,
        cx: origin.cx,
        cy: origin.cy,
        len: 24 + Math.random() * 24,
      });
    }
    return list;
  }

  function makeStars(width, height) {
    const count = clamp(Math.round(width * height / STAR_AREA), 60, 420);
    const cols = Math.max(1, Math.round(Math.sqrt(count * width / height)));
    const rows = Math.ceil(count / cols);
    const list = Array.from({ length: cols * rows }, (_, i) => {
      const bright = Math.random() < 1 / 6;
      return {
        fx: (i % cols + 0.08 + Math.random() * 0.84) / cols,
        fy: (Math.floor(i / cols) + 0.08 + Math.random() * 0.84) / rows,
        size: bright ? 1.1 + Math.random() * 0.4 : 0.5 + Math.random() * 0.4,
        alpha: bright ? 0.85 + Math.random() * 0.15 : 0.35 + Math.random() * 0.35,
        width: 1.5 + Math.random() * 1.1,
        bright,
        sparkle: false,
        leg: null,
      };
    });
    const slice = list.length / SPARKLES;
    for (let i = 0; i < SPARKLES; i++) {
      Object.assign(list[Math.floor((i + Math.random()) * slice)], { size: 1.5, alpha: 1, bright: true, sparkle: true });
    }
    return list;
  }

  function legPoint(leg, t) {
    const h = leg.toDark ? 1 - Math.pow(1 - t, 2.4) : Math.pow(t, 2.2);
    const swirl = leg.toDark ? Math.pow(h, 0.72) : 1 - Math.pow(1 - h, 0.72);
    const r = lerp(leg.r0, leg.r1, h), a = leg.a0 + leg.turn * swirl;
    return [leg.cx + r * Math.cos(a), leg.cy + r * Math.sin(a)];
  }

  function starPoint(star, clock) {
    const { leg } = star;
    if (!leg) return null;
    const t = (clock - leg.birth) / leg.life;
    if (t < 0 && leg.fresh) return null;
    if (t >= 1) return leg.toDark ? [star.fx * root.innerWidth, star.fy * root.innerHeight] : null;
    return legPoint(leg, Math.max(0, t));
  }

  function sendStar(star, origin, toDark, clock, delay, width, height) {
    const from = starPoint(star, clock);
    if (!from && !toDark) {
      star.leg = null;
      return;
    }
    const polar = ([x, y]) => [Math.hypot(x - origin.cx, y - origin.cy), Math.atan2(y - origin.cy, x - origin.cx)];
    const spin = -(1.5 + Math.random() * 1.1), rim = origin.rim + 3 * origin.unit;
    const leg = { toDark, fresh: !from, cx: origin.cx, cy: origin.cy };
    if (toDark) {
      const [r1, a1] = polar([star.fx * width, star.fy * height]);
      if (from) {
        const [r0, a0] = polar(from), gap = a1 - a0;
        Object.assign(leg, { r0, r1, a0, turn: Math.atan2(Math.sin(gap), Math.cos(gap)), birth: clock, life: 600 + Math.random() * 500 });
      } else {
        Object.assign(leg, { r0: rim, r1, a0: a1 - spin, turn: spin, birth: clock + delay + Math.random() * 245, life: 600 + Math.random() * 600 });
      }
    } else {
      const [r0, a0] = polar(from);
      Object.assign(leg, { r0, r1: rim, a0, turn: spin, birth: clock + Math.random() * 260, life: 500 + Math.random() * 260 });
    }
    star.leg = leg;
  }

  const landing = (star, clock) => (star.leg && star.leg.toDark ? clamp((clock - star.leg.birth - star.leg.life) / HANDOFF_MS, 0, 1) : 0);
  const isFlying = (star, clock) => Boolean(star.leg) && (star.leg.toDark ? landing(star, clock) < 1 : clock < star.leg.birth + star.leg.life);

  function drawStar(ctx, x, y, star, rgb, alpha) {
    if (alpha < 0.01) return;
    const paint = (a) => `rgba(${rgb.join(',')},${a.toFixed(3)})`;
    if (star.bright) {
      const reach = star.size * (star.sparkle ? 6 : 4.5);
      const glow = ctx.createRadialGradient(x, y, 0, x, y, reach);
      glow.addColorStop(0, paint(alpha * 0.4));
      glow.addColorStop(1, paint(0));
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(x, y, reach, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = paint(alpha);
    ctx.beginPath();
    ctx.arc(x, y, star.size, 0, Math.PI * 2);
    ctx.fill();
    if (star.sparkle) {
      const arm = star.size * 4, waist = star.size * 0.4;
      ctx.beginPath();
      for (let i = 0; i < 8; i++) {
        const r = i % 2 ? waist : arm, a = i * Math.PI / 4;
        ctx.lineTo(x + r * Math.cos(a), y + r * Math.sin(a));
      }
      ctx.fill();
    }
  }

  function drawFlyingStar(ctx, star, clock, cols, night) {
    const { leg } = star;
    if (!isFlying(star, clock) || (leg.fresh && clock < leg.birth)) return;
    const t = clamp((clock - leg.birth) / leg.life, 0, 1);
    const head = legPoint(leg, t);
    const rest = leg.toDark ? smoothstep(0.7, 1, t) : 1 - smoothstep(0, 0.3, t);
    const swallowed = leg.toDark ? 0 : smoothstep(0.92, 1, t);
    const alpha = lerp(leg.toDark ? 0.95 : 0.55, star.alpha, rest) * (1 - swallowed) * (1 - landing(star, clock));
    drawStar(ctx, head[0], head[1], star, night, alpha * rest);
    if (rest >= 1) return;
    const shades = leg.toDark ? [...cols, night] : [night, ...[...cols].reverse()];
    const shade = clamp(leg.toDark ? t * 1.25 : t * 2.2, 0, 1) * 3, step = Math.min(2, Math.floor(shade));
    const rgb = lerpRgb(shades[step], shades[step + 1], shade - step).map(Math.round);
    ctx.strokeStyle = `rgba(${rgb.join(',')},${(alpha * (1 - rest)).toFixed(3)})`;
    ctx.lineWidth = lerp(star.width, star.size * 2, rest);
    ctx.beginPath();
    for (let s = 4; s >= 0; s--) {
      const [x, y] = legPoint(leg, Math.max(0, t - TAIL_MS * s / 4 / leg.life));
      if (s === 4) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }

  function drawBurst(ctx, burst, elapsed, width, height, drawStars) {
    ctx.setTransform(burst.dpr, 0, 0, burst.dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    const holeR = (MOON_R + 4.5) * burst.origin.unit;
    const holeX = burst.origin.cx;
    const holeY = burst.origin.cy;
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, width, height);
    ctx.moveTo(holeX + holeR, holeY);
    ctx.arc(holeX, holeY, holeR, 0, Math.PI * 2, true);
    ctx.clip();

    for (const p of burst.particles) {
      const age = elapsed - p.birth;
      if (age < 0 || age >= p.life) continue;
      const a = age / p.life;
      let uHead;
      if (burst.toDark) uHead = 1 - Math.pow(1 - a, 1.45);
      else uHead = 1 - Math.pow(a, 1.15);
      const ug = Math.max(0.03, uHead);
      const drdu = (p.r1 - p.r0) * 0.84 * Math.pow(ug, -0.16);
      const rNow = p.r0 + (p.r1 - p.r0) * Math.pow(ug, 0.84);
      const dthetadu = Math.abs(p.spin) * 0.72 * Math.pow(ug, -0.28);
      const speedU = Math.hypot(drdu, rNow * dthetadu);
      const uSpan = Math.min(0.25, p.len / Math.max(1, speedU));
      const uTail = burst.toDark ? Math.max(0, uHead - uSpan) : Math.min(1, uHead + uSpan);
      if (Math.abs(uHead - uTail) < 0.002) continue;
      const uMid = (uHead + uTail) * 0.5;
      const cool = clamp(0.58 * uMid + 0.42 * a, 0, 1);
      const col = cool < 0.5
        ? lerpRgb(burst.cols[0], burst.cols[1], cool * 2)
        : lerpRgb(burst.cols[1], burst.cols[2], (cool - 0.5) * 2);
      const alpha = p.alpha * Math.min(1, a * 7) * Math.pow(1 - a, 0.8) * (1 - 0.45 * uMid);
      if (alpha < 0.015) continue;
      ctx.strokeStyle = `rgba(${Math.round(col[0])},${Math.round(col[1])},${Math.round(col[2])},${alpha.toFixed(3)})`;
      ctx.lineWidth = Math.max(0.55, p.w * (1 - 0.58 * uMid));
      ctx.beginPath();
      const steps = 6;
      for (let s = 0; s <= steps; s++) {
        const pt = spiralPoint(p, uTail + (uHead - uTail) * (s / steps));
        if (s === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]);
      }
      ctx.stroke();
    }
    drawStars(ctx, burst.cols);
    ctx.restore();
  }

  function mount(targets, options = {}) {
    const buttons = (Array.isArray(targets) ? targets : [targets]).filter(Boolean);
    if (!buttons.length) throw new Error('EclipseSwitch.mount requires a button');
    const media = root.matchMedia('(prefers-reduced-motion: reduce)');
    let progress = 0;
    let checked = false;
    let targetP = 0;
    let startP = 0;
    let slideElapsed = 0;
    let slideDur = SLIDE_MS;
    let rafId = null;
    let lastNow = 0;
    let burst = null;
    let activeVt = null;
    let stars = [];
    let starClock = 0;
    let sky = null;
    const night = hexRgb(root.getComputedStyle(root.document.documentElement).getPropertyValue('--night-star').trim());
    let currentColor = typeof options.color === 'string' ? options.color : (options.color ? options.color() : '#cb8900');

    const instances = buttons.map((button, i) => {
      button.innerHTML = svgMarkup(`eclipse-svg-${i}-${Math.random().toString(36).slice(2, 7)}`);
      if (!button.hasAttribute('aria-checked')) button.setAttribute('aria-checked', 'false');
      if (i === 0) button.classList.add('eclipse-vt-a');
      if (i === 1) button.classList.add('eclipse-vt-b');
      return { button, refs: buildRefs(button) };
    });
    const readColor = () => (typeof options.color === 'function' ? options.color() : (options.color || currentColor));
    const renderAll = () => {
      const skin = trackSkin(readColor());
      instances.forEach(({ refs }) => renderProgress(refs, progress, skin));
    };
    renderAll();
    const readSpeed = () => {
      const s = typeof options.speed === 'function' ? options.speed() : (options.speed || 1);
      return Number.isFinite(s) && s > 0 ? s : 1;
    };
    const isReduced = () => media.matches || Boolean(options.reducedMotion && options.reducedMotion());

    function applyTheme(mode) {
      const theme = root.AgentTheme.themeOf(readColor(), mode);
      root.document.documentElement.dataset.theme = mode;
      for (const role of ROLES) root.document.documentElement.style.setProperty(`--${role}`, theme[role]);
    }

    function sizeCanvas(canvas) {
      const dpr = Math.min(2, root.devicePixelRatio || 1);
      canvas.width = Math.round(root.innerWidth * dpr);
      canvas.height = Math.round(root.innerHeight * dpr);
      return dpr;
    }

    function removeSky() {
      if (sky) sky.layer.remove();
      sky = null;
    }

    function openSky() {
      removeSky();
      const layer = root.document.createElement('div'), canvas = root.document.createElement('canvas');
      layer.className = 'eclipse-sky';
      layer.setAttribute('aria-hidden', 'true');
      layer.appendChild(canvas);
      root.document.body.appendChild(layer);
      sky = { layer, ctx: canvas.getContext('2d'), dpr: sizeCanvas(canvas) };
    }

    function drawSky() {
      const { ctx, dpr } = sky, width = root.innerWidth, height = root.innerHeight;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, width, height);
      for (const star of stars) drawStar(ctx, star.fx * width, star.fy * height, star, night, star.alpha * landing(star, starClock));
    }

    function restSky() {
      if (!checked) {
        stars = [];
        removeSky();
        return;
      }
      if (!stars.length) stars = makeStars(root.innerWidth, root.innerHeight);
      for (const star of stars) star.leg = { toDark: true, birth: -Infinity, life: 0 };
      openSky();
      drawSky();
      if (isReduced()) return;
      for (const star of stars.filter((one) => one.sparkle)) {
        const glint = root.document.createElement('i');
        glint.className = 'eclipse-glint';
        glint.style.cssText = `left:${(star.fx * 100).toFixed(3)}%;top:${(star.fy * 100).toFixed(3)}%;animation-duration:${(3.2 + Math.random() * 3.6).toFixed(2)}s;animation-delay:${(Math.random() * 3).toFixed(2)}s`;
        sky.layer.appendChild(glint);
      }
    }

    function settle() {
      removeCanvas();
      restSky();
    }

    function sendStars(origin, toDark) {
      const width = root.innerWidth, height = root.innerHeight;
      if (toDark && !stars.some((star) => starPoint(star, starClock))) stars = makeStars(width, height);
      const delay = 415 * (1 - progress);
      for (const star of stars) sendStar(star, origin, toDark, starClock, delay, width, height);
      if (toDark) openSky(); else removeSky();
    }

    function removeCanvas() {
      if (burst && burst.canvas) {
        const c = burst.canvas;
        const ctx = c.getContext('2d');
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.clearRect(0, 0, c.width, c.height);
        c.remove();
      }
      burst = null;
    }

    function stopLoop() {
      if (rafId !== null) {
        root.cancelAnimationFrame(rafId);
        rafId = null;
      }
    }

    function skipActiveVt() {
      if (activeVt) {
        const old = activeVt;
        activeVt = null;
        old.skipTransition();
      }
    }

    function snapReduced() {
      skipActiveVt();
      stopLoop();
      progress = targetP;
      checked = targetP === 1;
      settle();
      instances.forEach(({ button }) => button.setAttribute('aria-checked', String(checked)));
      renderAll();
      applyTheme(checked ? 'dark' : 'light');
    }

    function tick(now) {
      rafId = null;
      const dtWall = Math.min(80, Math.max(0, now - lastNow));
      lastNow = now;
      const speed = readSpeed();
      const dt = dtWall * speed;
      if (isReduced()) {
        snapReduced();
        return;
      }
      slideElapsed += dt;
      const rawT = slideDur > 0 ? clamp(slideElapsed / slideDur, 0, 1) : 1;
      const eased = targetP === 0 ? Math.pow(rawT, 1.75) : easeInOutSine(rawT);
      progress = lerp(startP, targetP, eased);
      if (rawT >= 1) progress = targetP;
      renderAll();

      if (burst) {
        burst.elapsed += dt;
        starClock += dt;
        drawBurst(burst.ctx, burst, burst.elapsed, burst.cssW, burst.cssH, drawStars);
        if (sky) drawSky();
        if (burst.elapsed >= TOTAL_MS && !stars.some((star) => isFlying(star, starClock))) settle();
      }
      if (progress !== targetP || burst) {
        rafId = root.requestAnimationFrame(tick);
      }
    }

    function ensureLoop() {
      if (rafId === null) {
        lastNow = performance.now();
        rafId = root.requestAnimationFrame(tick);
      }
    }

    function drawStars(ctx, cols) {
      for (const star of stars) drawFlyingStar(ctx, star, starClock, cols, night);
    }

    function startBurst(origin, toDark) {
      removeCanvas();
      const theme = root.AgentTheme.themeOf(readColor(), toDark ? 'dark' : 'light');
      const keys = toDark ? ['press', 'name', 'edge'] : ['press', 'fill', 'edge'];
      const canvas = root.document.createElement('canvas');
      canvas.className = 'eclipse-streaks';
      canvas.setAttribute('aria-hidden', 'true');
      canvas.style.viewTransitionName = 'eclipse-streaks';
      const dpr = sizeCanvas(canvas);
      const cssW = root.innerWidth;
      const cssH = root.innerHeight;
      root.document.body.appendChild(canvas);
      const ctx = canvas.getContext('2d');
      burst = {
        canvas, ctx, dpr, cssW, cssH, origin, toDark, elapsed: 0,
        cols: keys.map((k) => hexRgb(theme[k])),
        particles: makeParticles(origin, toDark),
      };
      drawBurst(ctx, burst, 0, cssW, cssH, drawStars);
    }

    function onToggle(event) {
      const clickedButton = event.currentTarget;
      const origin = originOf(clickedButton);
      checked = !checked;
      targetP = checked ? 1 : 0;
      const nextChecked = checked;
      instances.forEach(({ button }) => button.setAttribute('aria-checked', String(nextChecked)));

      if (isReduced()) {
        snapReduced();
        return;
      }

      const speed = readSpeed();
      startP = progress;
      slideDur = Math.max(1, Math.abs(targetP - progress) * SLIDE_MS);
      slideElapsed = 0;
      skipActiveVt();
      sendStars(origin, nextChecked);

      const doc = root.document;
      const rootEl = doc.documentElement;
      if (typeof doc.startViewTransition === 'function') {
        const delayMs = nextChecked ? Math.max(0, (420 * (1 - progress)) / speed) : 0;
        const durationMs = nextChecked
          ? Math.max(60, 1100 / speed - delayMs)
          : 1060 / speed;
        rootEl.style.setProperty('--eclipse-vt-x', `${origin.cx.toFixed(1)}px`);
        rootEl.style.setProperty('--eclipse-vt-y', `${origin.cy.toFixed(1)}px`);
        rootEl.style.setProperty('--eclipse-vt-r', `${origin.maxRadius.toFixed(1)}px`);
        rootEl.style.setProperty('--eclipse-vt-delay', `${delayMs.toFixed(1)}ms`);
        rootEl.style.setProperty('--eclipse-vt-duration', `${durationMs.toFixed(1)}ms`);
        const vt = doc.startViewTransition(() => {
          applyTheme(nextChecked ? 'dark' : 'light');
        });
        activeVt = vt;
        vt.ready.catch(ignoreAbort);
        vt.updateCallbackDone.catch(ignoreAbort);
        vt.finished.then(() => { if (activeVt === vt) activeVt = null; }, ignoreAbort);
      } else {
        applyTheme(nextChecked ? 'dark' : 'light');
      }

      startBurst(origin, nextChecked);
      ensureLoop();
    }

    function refreshMotion() {
      if (burst) return;
      restSky();
    }

    instances.forEach(({ button }) => button.addEventListener('click', onToggle));
    media.addEventListener('change', refreshMotion);
    root.addEventListener('resize', () => {
      if (burst || checked) settle();
    });

    return {
      refreshMotion,
      refreshTheme() {
        applyTheme(targetP === 1 ? 'dark' : 'light');
        renderAll();
      },
    };
  }

  root.EclipseSwitch = { mount };
})(window);

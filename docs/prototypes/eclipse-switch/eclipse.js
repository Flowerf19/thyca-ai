(function (root) {
  'use strict';

  const TOTAL_MS = 1200;
  const SLIDE_MS = 520;
  const MOON_R = 11.4;
  const SUN_R = 10.3;
  const SUN_CX = 48;
  const MOON_HOME_X = 16;
  const TRAVEL = SUN_CX - MOON_HOME_X;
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

  function drawBurst(ctx, burst, elapsed, width, height) {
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
      removeCanvas();
      progress = targetP;
      checked = targetP === 1;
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
        drawBurst(burst.ctx, burst, burst.elapsed, burst.cssW, burst.cssH);
        if (burst.elapsed >= TOTAL_MS) removeCanvas();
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

    function startBurst(origin, toDark) {
      removeCanvas();
      const theme = root.AgentTheme.themeOf(readColor(), toDark ? 'dark' : 'light');
      const keys = toDark ? ['press', 'name', 'edge'] : ['press', 'fill', 'edge'];
      const canvas = root.document.createElement('canvas');
      canvas.className = 'eclipse-streaks';
      canvas.setAttribute('aria-hidden', 'true');
      canvas.style.viewTransitionName = 'eclipse-streaks';
      const dpr = Math.min(2, root.devicePixelRatio || 1);
      const cssW = root.window.innerWidth;
      const cssH = root.window.innerHeight;
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      root.document.body.appendChild(canvas);
      const ctx = canvas.getContext('2d');
      burst = {
        canvas, ctx, dpr, cssW, cssH, origin, toDark, elapsed: 0,
        cols: keys.map((k) => hexRgb(theme[k])),
        particles: makeParticles(origin, toDark),
      };
      drawBurst(ctx, burst, 0, cssW, cssH);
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

    instances.forEach(({ button }) => button.addEventListener('click', onToggle));

    return {
      refreshTheme() {
        applyTheme(targetP === 1 ? 'dark' : 'light');
        renderAll();
      },
    };
  }

  root.EclipseSwitch = { mount };
})(window);

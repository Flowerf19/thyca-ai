(function (root) {
  'use strict';

  const { CatBody, CRITTERS, PLANETS, EXPRESSIONS } = root;

  const SLIDE_MS = 520;
  const MOON_R = 11.4;
  const SUN_R = 10.3;
  const SUN_CX = 48;
  const MOON_HOME_X = 16;
  const TRAVEL = SUN_CX - MOON_HOME_X;
  const HANDOFF_MS = 240;
  const TAIL_MS = 40;
  const TAIL_PX = 46;
  const TURN = -2.3;
  const STREAKS = 650;
  const SHADES = 12, FADES = 4;
  const HEAT = ['#FFE98F', '#FFC24A', '#FF8A1C', '#FF4F78', '#A98BEA'];
  const DAWN = ['#F58B28', '#E9651F', '#EE2D16', '#FF4F78', '#A98BEA'];
  const STAR_AREA = 1440 * 900 / 170;
  const SPARKLES = 7;
  const LOOKS = [0.5, 0.7, 0.9, 1.1, 1.3, 1.5].map((size) => ({ size, bright: size > 1, sparkle: false })).concat({ size: 1.5, bright: true, sparkle: true });
  const ROLES = ['sky', 'sheet', 'raised', 'bubble', 'chip', 'line', 'ink', 'muted', 'name', 'edge', 'fill', 'press', 'label'];
  const BODY_R = 56;
  const FIT = { small: { bold: 1.7, spread: 1.35, drop: 5, plain: true }, large: { bold: 1.25, spread: 1.1, drop: 1 } };

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smoothstep = (a, b, x) => {
    const t = clamp((x - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  };
  const easeInOutSine = (x) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(x, 0, 1));
  const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const rgbCss = (rgb) => `rgb(${Math.round(rgb[0])},${Math.round(rgb[1])},${Math.round(rgb[2])})`;
  const lerpRgb = (a, b, t) => a.map((v, i) => lerp(v, b[i], t));
  const ramp = (hexes) => {
    const stops = hexes.map(hexRgb);
    return (t) => {
      const at = clamp(t, 0, 1) * (stops.length - 1), i = Math.min(stops.length - 2, Math.floor(at));
      return lerpRgb(stops[i], stops[i + 1], at - i).map(Math.round);
    };
  };
  const heatAt = ramp(HEAT), dawnAt = ramp(DAWN);
  const trackSkin = (color) => ['light', 'dark'].map((mode) => {
    const theme = root.AgentTheme.themeOf(color, mode);
    const blend = (one, two, t) => lerpRgb(hexRgb(theme[one]), hexRgb(theme[two]), t);
    return { rim: blend('line', 'muted', 0.25), top: blend('line', 'muted', 0.32), bottom: blend('chip', 'raised', 0.15) };
  });
  const ignoreAbort = (err) => {
    if (!err || err.name !== 'AbortError') setTimeout(() => { throw err; }, 0);
  };

  function svgMarkup(id, large) {
    const fit = large ? FIT.large : FIT.small, line = large ? 1 : 2.6, outline = CatBody.bodyPath(0, 0);
    const cat = (name, look, mood) => CatBody.still(look, mood, { id: `${id}-${name}`, line, fit });
    const moonlit = { ...CRITTERS.moon, lean: -90 };
    return `<svg class="eclipse-art" viewBox="0 0 64 32" aria-hidden="true" focusable="false">
  <defs>
    <linearGradient id="${id}-track" x1="0" y1="0" x2="0" y2="1">
      <stop class="eclipse-track-top" offset="0" />
      <stop class="eclipse-track-bottom" offset="1" />
    </linearGradient>
    <radialGradient id="${id}-halo">
      <stop offset="0.4" stop-color="#FFC13D" stop-opacity="0.75" />
      <stop offset="0.66" stop-color="#FF8A1C" stop-opacity="0.26" />
      <stop offset="1" stop-color="#FF8A1C" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="${id}-coronahalo">
      <stop offset="0.36" stop-color="#FFF3C4" stop-opacity="0.6" />
      <stop offset="0.6" stop-color="#FFF3C4" stop-opacity="0.18" />
      <stop offset="1" stop-color="#FFF3C4" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="${id}-flash">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.98" />
      <stop offset="0.35" stop-color="#FFF3C4" stop-opacity="0.6" />
      <stop offset="1" stop-color="#FFC24A" stop-opacity="0" />
    </radialGradient>
    <clipPath id="${id}-clip"><rect x="1.3" y="1.3" width="61.4" height="29.4" rx="14.7" /></clipPath>
  </defs>
  <rect class="eclipse-track-rim" x="0.4" y="0.4" width="63.2" height="31.2" rx="15.6" />
  <rect x="1.3" y="1.3" width="61.4" height="29.4" rx="14.7" fill="url(#${id}-track)" />
  <g clip-path="url(#${id}-clip)">
    <circle class="e-halo" cx="${SUN_CX}" cy="16" r="21" fill="url(#${id}-halo)" />
    <circle class="e-corona-halo" cx="${SUN_CX}" cy="16" r="27" fill="url(#${id}-coronahalo)" opacity="0" />
    <g transform="translate(${SUN_CX} 16.5) scale(${SUN_R / BODY_R})">
      <g class="e-sun-calm">${cat('sun', PLANETS.sun, EXPRESSIONS.LIST.happy)}</g>
      <g class="e-sun-alert" display="none">${cat('sun-alert', PLANETS.sun, EXPRESSIONS.LIST.alert)}</g>
      <path class="e-ember" d="${outline}" fill="#E9651F" opacity="0" />
    </g>
    <g class="e-moon">
      <g transform="scale(${MOON_R / BODY_R})">
        <path class="e-corona-soft" d="${outline}" fill="none" stroke="#FFF3C4" stroke-width="14" stroke-linejoin="round" opacity="0" />
        <path class="e-corona" d="${outline}" fill="none" stroke="#FFFBE0" stroke-width="6" stroke-linejoin="round" opacity="0" />
        ${cat('moon', moonlit, EXPRESSIONS.MOON.doze)}
        <g class="e-shadow" opacity="0" style="--planet-ink:#A79CCB">${cat('shadow', CRITTERS.shadow, EXPRESSIONS.MOON.doze)}</g>
      </g>
    </g>
    <g class="e-diamond" opacity="0">
      <circle r="7.5" fill="url(#${id}-flash)" />
      <path d="M -5.4 0 L -0.85 -0.85 L 0 -5.4 L 0.85 -0.85 L 5.4 0 L 0.85 0.85 L 0 5.4 L -0.85 0.85 Z" fill="#FFFBE0" />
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
      halo: q('.e-halo'),
      sunCalm: q('.e-sun-calm'),
      sunAlert: q('.e-sun-alert'),
      ember: q('.e-ember'),
      moon: q('.e-moon'),
      shadow: q('.e-shadow'),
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
    refs.moon.setAttribute('transform', `translate(${mx.toFixed(3)} 16.5)`);
    refs.shadow.setAttribute('opacity', smoothstep(0.38, 0.86, p).toFixed(3));
    const alarmed = p > 0.12;
    refs.sunCalm.setAttribute('display', alarmed ? 'none' : 'inline');
    refs.sunAlert.setAttribute('display', alarmed ? 'inline' : 'none');
    refs.ember.setAttribute('opacity', (0.6 * smoothstep(0.35, 0.9, p)).toFixed(3));
    refs.halo.setAttribute('opacity', (1 - smoothstep(0.55, 0.92, p)).toFixed(3));
    const corona = smoothstep(0.87, 0.975, p);
    refs.coronaHalo.setAttribute('opacity', corona.toFixed(3));
    refs.corona.setAttribute('opacity', corona.toFixed(3));
    refs.coronaSoft.setAttribute('opacity', (corona * 0.4).toFixed(3));
    const flash = Math.exp(-Math.pow((p - 0.942) / 0.03, 2));
    refs.diamond.setAttribute('transform', `translate(${(mx + MOON_R * 0.985).toFixed(2)} ${(16.5 - MOON_R * 0.17).toFixed(2)}) scale(${(0.65 + 0.45 * flash).toFixed(3)})`);
    refs.diamond.setAttribute('opacity', flash.toFixed(3));
  }

  function originOf(button) {
    const rect = button.getBoundingClientRect();
    const unit = rect.height / 32;
    const cx = rect.left + 48 * unit;
    const cy = rect.top + 16.5 * unit;
    const rim = MOON_R * unit;
    const maxRadius = Math.max(
      Math.hypot(cx, cy), Math.hypot(window.innerWidth - cx, cy),
      Math.hypot(cx, window.innerHeight - cy), Math.hypot(window.innerWidth - cx, window.innerHeight - cy),
    ) + 4;
    return { cx, cy, rim, unit, maxRadius };
  }

  function flowPoint(leg, t) {
    const s = leg.toDark ? t : 1 - t;
    const r = leg.r0 + (leg.r1 - leg.r0) * (1 - Math.pow(1 - s, 3.4)), a = leg.a0 + leg.turn * (1 - 0.55 * Math.pow(1 - s, 9) - 0.45 * Math.pow(1 - s, 2));
    return [leg.cx + r * Math.cos(a), leg.cy + r * Math.sin(a)];
  }

  const outburst = (angle) => 300 + 75 * (1 - Math.cos(angle)) + Math.random() * 150;

  function makeStreaks(origin, toDark, lead) {
    const phase = Math.random() * Math.PI * 2, reach = Math.min(origin.maxRadius, 1050);
    const lobe = (a) => 0.76 + 0.13 * Math.sin(a * 3 + phase) + 0.08 * Math.sin(a * 5 - phase * 2) + 0.03 * Math.sin(a * 11);
    return Array.from({ length: STREAKS }, () => {
      const a0 = Math.random() * Math.PI * 2, r0 = origin.rim;
      return {
        toDark, cx: origin.cx, cy: origin.cy, a0, r0,
        r1: r0 + (reach * lobe(a0) - r0) * Math.pow(Math.random(), 0.62),
        turn: TURN * (0.97 + Math.random() * 0.06),
        birth: toDark ? outburst(a0) * lead : Math.random() * 280,
        life: toDark ? 1380 + Math.random() * 180 : 720 + Math.random() * 200,
        gone: 0.42 + Math.random() * 0.5,
        width: 1 + Math.random() * 1.1,
        alpha: 0.65 + Math.random() * 0.35,
        shade: (Math.random() - 0.5) * 0.16,
      };
    });
  }

  function makeBrush(ctx, inkAt) {
    const paths = new Map();
    return {
      add(leg, t, heat, alpha, width) {
        const fade = Math.ceil(clamp(alpha, 0, 1) * FADES - 0.25);
        if (fade < 1) return;
        const [x, y] = flowPoint(leg, t), [tx, ty] = flowPoint(leg, Math.max(0, t - TAIL_MS / leg.life));
        const length = Math.hypot(x - tx, y - ty), cut = length > TAIL_PX ? TAIL_PX / length : 1;
        const bold = width > 1.5 ? 1 : 0, key = (Math.round(clamp(heat, 0, 1) * SHADES) * (FADES + 1) + fade) * 2 + bold;
        if (!paths.has(key)) paths.set(key, []);
        paths.get(key).push(x, y, x + (tx - x) * cut, y + (ty - y) * cut);
      },
      paint() {
        for (const [key, points] of paths) {
          const mixed = key >> 1;
          ctx.strokeStyle = `rgba(${inkAt(Math.floor(mixed / (FADES + 1)) / SHADES).join(',')},${mixed % (FADES + 1) / FADES})`;
          ctx.lineWidth = key % 2 ? 2 : 1.3;
          ctx.beginPath();
          for (let i = 0; i < points.length; i += 4) {
            ctx.moveTo(points[i], points[i + 1]);
            ctx.lineTo(points[i + 2], points[i + 3]);
          }
          ctx.stroke();
        }
      },
    };
  }

  function makeStars(width, height, looks) {
    const count = clamp(Math.round(width * height / STAR_AREA), 60, 420);
    const cols = Math.max(1, Math.round(Math.sqrt(count * width / height)));
    const rows = Math.ceil(count / cols);
    const list = Array.from({ length: cols * rows }, (_, i) => {
      const bright = Math.random() < 1 / 6;
      return {
        fx: (i % cols + 0.08 + Math.random() * 0.84) / cols,
        fy: (Math.floor(i / cols) + 0.08 + Math.random() * 0.84) / rows,
        look: looks[Math.floor(Math.random() * 3) + (bright ? 3 : 0)],
        alpha: bright ? 0.85 + Math.random() * 0.15 : 0.35 + Math.random() * 0.35,
        width: 1.5 + Math.random() * 1.1,
        leg: null,
      };
    });
    const slice = list.length / SPARKLES;
    for (let i = 0; i < SPARKLES; i++) {
      Object.assign(list[Math.floor((i + Math.random()) * slice)], { look: looks[6], alpha: 1 });
    }
    return list;
  }

  function starPoint(star, clock) {
    const { leg } = star;
    if (!leg) return null;
    const t = (clock - leg.birth) / leg.life;
    if (t < 0 && leg.fresh) return null;
    if (t >= 1) return leg.toDark ? [star.fx * root.innerWidth, star.fy * root.innerHeight] : null;
    return flowPoint(leg, Math.max(0, t));
  }

  function sendStar(star, origin, toDark, clock, lead, width, height) {
    const from = starPoint(star, clock);
    if (!from && !toDark) {
      star.leg = null;
      return;
    }
    const polar = ([x, y]) => [Math.hypot(x - origin.cx, y - origin.cy), Math.atan2(y - origin.cy, x - origin.cx)];
    const [r1, a1] = polar(toDark ? [star.fx * width, star.fy * height] : from);
    const leg = { toDark, fresh: !from, cx: origin.cx, cy: origin.cy, r0: origin.rim, r1, a0: a1 - TURN, turn: TURN };
    if (!toDark) Object.assign(leg, { birth: clock + Math.random() * 260, life: 700 + Math.random() * 200 });
    else if (from) {
      const [r0, a0] = polar(from), gap = a1 - a0;
      Object.assign(leg, { r0, a0, turn: Math.atan2(Math.sin(gap), Math.cos(gap)), birth: clock, life: 700 + Math.random() * 500 });
    } else Object.assign(leg, { birth: clock + outburst(leg.a0) * lead, life: 1250 + Math.random() * 320 });
    star.leg = leg;
  }

  const landing = (star, clock) => (star.leg && star.leg.toDark ? clamp((clock - star.leg.birth - star.leg.life) / HANDOFF_MS, 0, 1) : 0);
  const isFlying = (star, clock) => Boolean(star.leg) && (star.leg.toDark ? landing(star, clock) < 1 : clock < star.leg.birth + star.leg.life);

  function paintStar(ctx, x, y, star, rgb) {
    const paint = (a) => `rgba(${rgb.join(',')},${a})`;
    if (star.bright) {
      const reach = star.size * (star.sparkle ? 6 : 4.5);
      const glow = ctx.createRadialGradient(x, y, 0, x, y, reach);
      glow.addColorStop(0, paint(0.4));
      glow.addColorStop(1, paint(0));
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(x, y, reach, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = paint(1);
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

  function starLook(star, rgb) {
    const half = Math.ceil(star.size * (star.sparkle ? 6 : 4.5)) + 1, canvas = root.document.createElement('canvas');
    canvas.width = canvas.height = half * 4;
    const ctx = canvas.getContext('2d');
    ctx.scale(2, 2);
    paintStar(ctx, half, half, star, rgb);
    return { ...star, canvas, half };
  }

  function drawStar(ctx, x, y, star, alpha) {
    if (alpha < 0.02) return;
    const { canvas, half } = star.look;
    ctx.globalAlpha = alpha;
    ctx.drawImage(canvas, x - half, y - half, half * 2, half * 2);
    ctx.globalAlpha = 1;
  }

  function drawFlyingStar(ctx, brush, star, clock) {
    const { leg } = star;
    if (!isFlying(star, clock) || (leg.fresh && clock < leg.birth)) return;
    const t = clamp((clock - leg.birth) / leg.life, 0, 1), [x, y] = flowPoint(leg, t);
    const rest = leg.toDark ? smoothstep(0.62, 0.95, t) : 1 - smoothstep(0, 0.35, t);
    const swallowed = leg.toDark ? 0 : smoothstep(0.93, 1, t);
    const alpha = lerp(0.95, star.alpha, rest) * (1 - swallowed) * (1 - landing(star, clock));
    drawStar(ctx, x, y, star, alpha * rest);
    brush.add(leg, t, leg.toDark ? t * 1.6 : 1.1 - t, alpha * (1 - rest), star.width);
  }

  function drawBurst(burst, elapsed, drawStars) {
    const { ctx, origin, toDark, streaks } = burst;
    ctx.clearRect(0, 0, burst.cssW, burst.cssH);
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, burst.cssW, burst.cssH);
    ctx.arc(origin.cx, origin.cy, (MOON_R + 1.6) * origin.unit, 0, Math.PI * 2, true);
    ctx.clip('evenodd');
    const brush = makeBrush(ctx, toDark ? heatAt : dawnAt);
    for (const leg of streaks) {
      const t = (elapsed - leg.birth) / leg.life;
      if (t < 0 || t >= 1) continue;
      const seen = toDark ? 1 - smoothstep(leg.gone * 0.45, leg.gone, t) : smoothstep(0, 0.35, t) * (1 - smoothstep(0.9, 1, t));
      brush.add(leg, t, (toDark ? t * 1.75 : 1.1 - t) + leg.shade, leg.alpha * seen, leg.width);
    }
    drawStars(ctx, brush);
    brush.paint();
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
    const looks = LOOKS.map((look) => starLook(look, night));
    let currentColor = typeof options.color === 'string' ? options.color : (options.color ? options.color() : '#cb8900');

    const instances = buttons.map((button, i) => {
      button.innerHTML = svgMarkup(`eclipse-svg-${i}`, button.clientHeight > 60);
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

    function sizeCanvas(canvas, dpr) {
      canvas.width = Math.round(root.innerWidth * dpr);
      canvas.height = Math.round(root.innerHeight * dpr);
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
      const ctx = canvas.getContext('2d'), dpr = Math.min(2, root.devicePixelRatio || 1);
      sizeCanvas(canvas, dpr);
      ctx.scale(dpr, dpr);
      sky = { layer, ctx, drawn: new Set() };
    }

    function drawSky() {
      const width = root.innerWidth, height = root.innerHeight;
      for (const star of stars) {
        if (sky.drawn.has(star) || starClock < star.leg.birth + star.leg.life) continue;
        sky.drawn.add(star);
        drawStar(sky.ctx, star.fx * width, star.fy * height, star, star.alpha);
      }
    }

    function restSky() {
      if (!checked) {
        stars = [];
        removeSky();
        return;
      }
      if (!stars.length) stars = makeStars(root.innerWidth, root.innerHeight, looks);
      for (const star of stars) star.leg = { toDark: true, birth: -Infinity, life: 0 };
      openSky();
      drawSky();
      if (isReduced()) return;
      for (const star of stars.filter((one) => one.look.sparkle)) {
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
      if (toDark && !stars.some((star) => starPoint(star, starClock))) stars = makeStars(width, height, looks);
      const lead = 1 - progress;
      for (const star of stars) sendStar(star, origin, toDark, starClock, lead, width, height);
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
      if (progress !== targetP) {
        slideElapsed += dt;
        const rawT = slideDur > 0 ? clamp(slideElapsed / slideDur, 0, 1) : 1;
        const eased = targetP === 0 ? Math.pow(rawT, 1.75) : easeInOutSine(rawT);
        progress = lerp(startP, targetP, eased);
        if (rawT >= 1) progress = targetP;
        renderAll();
      }

      if (burst) {
        burst.elapsed += dt;
        starClock += dt;
        drawBurst(burst, burst.elapsed, drawStars);
        if (sky) drawSky();
        if (burst.elapsed >= burst.end && !stars.some((star) => isFlying(star, starClock))) settle();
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

    function drawStars(ctx, brush) {
      for (const star of stars) drawFlyingStar(ctx, brush, star, starClock);
    }

    function startBurst(origin, toDark) {
      removeCanvas();
      const canvas = root.document.createElement('canvas');
      canvas.className = 'eclipse-streaks';
      canvas.setAttribute('aria-hidden', 'true');
      canvas.style.viewTransitionName = 'eclipse-streaks';
      sizeCanvas(canvas, 1);
      const cssW = root.innerWidth;
      const cssH = root.innerHeight;
      root.document.body.appendChild(canvas);
      const ctx = canvas.getContext('2d');
      const streaks = makeStreaks(origin, toDark, 1 - progress);
      const end = Math.max(...streaks.map((leg) => leg.birth + leg.life * (toDark ? leg.gone : 1)));
      burst = { canvas, ctx, cssW, cssH, origin, toDark, streaks, end, elapsed: 0 };
      drawBurst(burst, 0, drawStars);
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
        const delayMs = nextChecked ? Math.max(0, (340 * (1 - progress)) / speed) : 0;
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

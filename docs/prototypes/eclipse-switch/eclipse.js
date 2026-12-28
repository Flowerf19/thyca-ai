(function (root) {
  'use strict';

  const { clamp, lerp, hexRgb, viewSize } = root.EclipseMath;
  const { trackSkin, svgMarkup, buildRefs, renderProgress, originOf } = root.EclipseArt;
  const { LOOKS, makeStreaks, makeStars, starLook, starPoint, sendStar, hasArrived, isFlying, drawStar, drawFlyingStar, drawBurst } = root.EclipseFlow;

  const SLIDE_MS = 520;
  const ROLES = ['sky', 'sheet', 'raised', 'bubble', 'chip', 'line', 'ink', 'muted', 'name', 'edge', 'fill', 'press', 'label'];

  const easeInOutSine = (x) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(x, 0, 1));

  function mount(buttons, { color, speed, reducedMotion }) {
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
    let stars = [];
    let starClock = 0;
    let sky = null;
    const night = hexRgb(root.getComputedStyle(root.document.documentElement).getPropertyValue('--night-star').trim());
    const looks = LOOKS.map((look) => starLook(look, night));

    const instances = buttons.map((button, i) => {
      button.innerHTML = svgMarkup(`eclipse-svg-${i}`, button.clientHeight > 60);
      if (!button.hasAttribute('aria-checked')) button.setAttribute('aria-checked', 'false');
      if (i === 0) button.classList.add('eclipse-vt-a');
      if (i === 1) button.classList.add('eclipse-vt-b');
      return { button, refs: buildRefs(button) };
    });
    const renderAll = () => {
      const skin = trackSkin(color());
      instances.forEach(({ refs }) => renderProgress(refs, progress, skin));
    };
    renderAll();
    const page = root.EclipsePage.makePage(applyTheme);
    const isReduced = () => media.matches || reducedMotion();

    function applyTheme(mode) {
      const theme = root.AgentTheme.themeOf(color(), mode);
      root.document.documentElement.dataset.theme = mode;
      for (const role of ROLES) root.document.documentElement.style.setProperty(`--${role}`, theme[role]);
    }

    function sizeCanvas(canvas, dpr) {
      const [width, height] = viewSize();
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      canvas.getContext('2d').setTransform(dpr, 0, 0, dpr, 0, 0);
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
      sky = { layer, canvas, drawn: new Set() };
      sizeSky();
    }

    function sizeSky() {
      sizeCanvas(sky.canvas, Math.min(2, root.devicePixelRatio || 1));
      sky.drawn.clear();
    }

    function drawSky() {
      const [width, height] = viewSize(), ctx = sky.canvas.getContext('2d');
      for (const star of stars) {
        if (sky.drawn.has(star) || star.leg.landed === undefined) continue;
        sky.drawn.add(star);
        drawStar(ctx, star.fx * width, star.fy * height, star, star.alpha);
      }
    }

    function landStars() {
      for (const star of stars) if (star.leg.landed === undefined && hasArrived(star, starClock)) star.leg.landed = starClock;
      drawSky();
    }

    function restSky() {
      if (!checked) {
        stars = [];
        removeSky();
        return;
      }
      if (!stars.length) stars = makeStars(...viewSize(), looks);
      for (const star of stars) star.leg = { toDark: true, birth: -Infinity, life: 0, landed: -Infinity };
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
      if (toDark && !stars.some((star) => starPoint(star, starClock))) stars = makeStars(...viewSize(), looks);
      const lead = 1 - progress;
      for (const star of stars) sendStar(star, origin, toDark, starClock, lead);
      if (toDark) openSky(); else removeSky();
    }

    function removeCanvas() {
      if (burst) burst.canvas.remove();
      burst = null;
    }

    function stopLoop() {
      if (rafId !== null) {
        root.cancelAnimationFrame(rafId);
        rafId = null;
      }
    }

    function snapReduced() {
      stopLoop();
      progress = targetP;
      checked = targetP === 1;
      settle();
      instances.forEach(({ button }) => button.setAttribute('aria-checked', String(checked)));
      renderAll();
      page.show(checked ? 'dark' : 'light');
    }

    function tick(now) {
      rafId = null;
      const dtWall = Math.min(80, Math.max(0, now - lastNow));
      lastNow = now;
      const dt = dtWall * speed();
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

      page.advance(dt);
      if (burst) {
        burst.elapsed += dt;
        starClock += dt;
        if (sky && !page.isTurning()) landStars();
        drawBurst(burst, burst.elapsed, drawStars);
        if (burst.elapsed >= burst.end && !stars.some((star) => isFlying(star, starClock))) settle();
      }
      if (progress !== targetP || burst || page.isTurning()) {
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

    function openCanvas() {
      const canvas = root.document.createElement('canvas');
      canvas.className = 'eclipse-streaks';
      canvas.setAttribute('aria-hidden', 'true');
      sizeCanvas(canvas, 1);
      root.document.body.appendChild(canvas);
      return canvas;
    }

    function startBurst(origin, toDark) {
      const canvas = burst ? burst.canvas : openCanvas();
      const [cssW, cssH] = viewSize();
      const streaks = makeStreaks(origin, toDark, 1 - progress);
      const end = Math.max(...streaks.map((leg) => leg.birth + leg.life * (toDark ? leg.gone : 1)));
      burst = { canvas, ctx: canvas.getContext('2d'), cssW, cssH, origin, toDark, streaks, end, elapsed: 0 };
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

      startP = progress;
      slideDur = Math.max(1, Math.abs(targetP - progress) * SLIDE_MS);
      slideElapsed = 0;
      sendStars(origin, nextChecked);

      const delay = nextChecked ? 340 * (1 - progress) : 0;
      page.turn(nextChecked ? 'dark' : 'light', origin, delay, nextChecked ? 1100 - delay : 1060);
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
      if (burst) settle();
      else if (sky) {
        sizeSky();
        drawSky();
      }
    });

    return {
      refreshMotion,
      refreshTheme() {
        applyTheme(root.document.documentElement.dataset.theme);
        renderAll();
      },
    };
  }

  root.EclipseSwitch = { mount };
})(window);

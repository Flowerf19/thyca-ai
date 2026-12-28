(function (root) {
  'use strict';

  const { clamp, rgb, Motion } = root.Kit;
  const { lerp, trackSkin, svgMarkup, buildRefs, renderProgress, originOf } = root.EclipseArt;
  const { LOOKS, makeStreaks, makeStars, starLook, starForm, sendStar, hasArrived, isFlying, drawStar, drawFlyingStar, drawBurst, echoesOf } = root.EclipseFlow;

  const SLIDE_MS = 520, SPREAD_MS = { dark: 1100, light: 1060 }, WAIT_MS = 340, LONGEST_STEP = 80;
  const easeInOutSine = (v) => 0.5 - 0.5 * Math.cos(Math.PI * v);

  /** Turns buttons that hold an `.eclipse` into the dark-mode switch and keeps the stars of the dark page. `apply(mode)` dresses the page, `home()` names the element that the star layer stands in front of. */
  function mount(buttons, { apply, home }) {
    const doc = root.document;
    let progress = 0, target = 0, from = 0, slid = 0, slide = SLIDE_MS;
    let frame = null, last = 0, clock = 0, burst = null, origin = null, stars = [], sky = null, looks = null, skin = null;

    const arts = buttons.map((button, i) => {
      const art = button.querySelector('.eclipse');
      art.innerHTML = svgMarkup(`eclipse-${i}`);
      return { button, art, refs: buildRefs(art) };
    });
    const page = root.EclipsePage.create({ apply, switches: buttons, onReopen: raise });
    const modeOf = (value) => (value ? 'dark' : 'light');
    const isStill = () => Motion.still || typeof doc.startViewTransition !== 'function';

    function render() {
      if (!skin) return;
      arts.forEach(({ refs }) => renderProgress(refs, progress, skin));
    }
    function announce() {
      buttons.forEach((button) => button.setAttribute('aria-checked', String(target === 1)));
    }

    function sizeCanvas(canvas, density) {
      canvas.width = Math.round(root.innerWidth * density);
      canvas.height = Math.round(root.innerHeight * density);
      canvas.getContext('2d').setTransform(density, 0, 0, density, 0, 0);
    }
    function sizeSky() {
      sizeCanvas(sky.canvas, Math.min(2, root.devicePixelRatio || 1));
      sky.drawn.clear();
    }
    function removeSky() {
      if (sky) sky.layer.remove();
      sky = null;
    }
    function openSky() {
      removeSky();
      const layer = doc.createElement('div'), canvas = doc.createElement('canvas');
      layer.className = 'eclipse-sky';
      layer.setAttribute('aria-hidden', 'true');
      layer.append(canvas);
      home().before(layer);
      sky = { layer, canvas, drawn: new Set() };
      sizeSky();
    }
    function drawSky() {
      const ctx = sky.canvas.getContext('2d');
      for (const star of stars) {
        if (sky.drawn.has(star) || star.leg.landed === undefined) continue;
        sky.drawn.add(star);
        drawStar(ctx, star.fx * root.innerWidth, star.fy * root.innerHeight, star, star.alpha);
      }
    }
    function landStars() {
      for (const star of stars) if (star.leg.landed === undefined && hasArrived(star, clock)) star.leg.landed = clock;
      drawSky();
    }
    function scatterStars() {
      const night = root.getComputedStyle(doc.documentElement).getPropertyValue('--night-star').trim();
      looks = looks || LOOKS.map((look) => starLook(look, rgb(night)));
      stars = makeStars(root.innerWidth, root.innerHeight, looks);
    }
    function restSky() {
      if (!target) {
        stars = [];
        removeSky();
        return;
      }
      if (!stars.length) scatterStars();
      for (const star of stars) star.leg = { toDark: true, birth: -Infinity, life: 0, landed: -Infinity };
      openSky();
      drawSky();
      if (isStill()) return;
      for (const star of stars.filter((one) => one.look.sparkle)) {
        const glint = doc.createElement('i');
        glint.className = 'eclipse-glint';
        glint.style.cssText = `left:${(star.fx * 100).toFixed(3)}%;top:${(star.fy * 100).toFixed(3)}%;animation-duration:${(3.2 + Math.random() * 3.6).toFixed(2)}s;animation-delay:${(Math.random() * 3).toFixed(2)}s`;
        sky.layer.append(glint);
      }
    }

    function raise() {
      if (!burst) return;
      burst.canvas.hidePopover();
      burst.canvas.showPopover();
    }
    function openCanvas() {
      const canvas = doc.createElement('canvas');
      canvas.className = 'eclipse-streaks';
      canvas.setAttribute('aria-hidden', 'true');
      canvas.setAttribute('popover', 'manual');
      sizeCanvas(canvas, 1);
      doc.body.append(canvas);
      canvas.showPopover();
      return canvas;
    }
    function settle() {
      if (burst) burst.canvas.remove();
      burst = null;
      restSky();
    }
    function rest() {
      if (frame !== null) root.cancelAnimationFrame(frame);
      frame = null;
      progress = target;
      page.stop();
      settle();
      render();
    }

    const drawStars = (ctx, brush) => stars.forEach((star) => drawFlyingStar(ctx, brush, star, clock));
    function startBurst() {
      const toDark = target === 1, lead = 1 - progress;
      if (toDark && !stars.some((star) => starForm(star, clock))) scatterStars();
      for (const star of stars) sendStar(star, origin, toDark, clock, lead);
      if (toDark) openSky(); else removeSky();
      const canvas = burst ? burst.canvas : openCanvas(), streaks = makeStreaks(origin, toDark, lead);
      burst = {
        canvas, ctx: canvas.getContext('2d'), cssW: root.innerWidth, cssH: root.innerHeight, origin, toDark, streaks, elapsed: 0,
        end: Math.max(...streaks.map((leg) => leg.birth + leg.life * (toDark ? leg.gone : 1))),
        echoes: burst ? echoesOf(burst) : [],
      };
      drawBurst(burst, drawStars);
    }

    function tick(now) {
      frame = null;
      if (isStill()) {
        rest();
        return;
      }
      const dt = clamp(now - last, 0, LONGEST_STEP);
      last = now;
      if (progress !== target) {
        slid += dt;
        const share = clamp(slid / slide, 0, 1);
        progress = share < 1 ? lerp(from, target, target ? easeInOutSine(share) : Math.pow(share, 1.75)) : target;
        render();
      }
      page.advance(dt);
      if (burst) {
        burst.elapsed += dt;
        clock += dt;
        if (sky && !page.isTurning()) landStars();
        drawBurst(burst, drawStars);
        if (burst.elapsed >= burst.end && !stars.some((star) => isFlying(star, clock))) settle();
      }
      if (progress !== target || burst || page.isTurning()) frame = root.requestAnimationFrame(tick);
    }

    function flip(art) {
      if (!page.isTurning()) origin = originOf(art);
      target = target ? 0 : 1;
      announce();
      if (isStill()) {
        page.stop();
        page.swap(modeOf(target));
        rest();
        return;
      }
      from = progress;
      slid = 0;
      slide = Math.max(1, Math.abs(target - progress) * SLIDE_MS);
      const wait = target ? WAIT_MS * (1 - progress) : 0;
      page.turn(modeOf(target), origin, wait, SPREAD_MS[modeOf(target)] - wait);
      startBurst();
      if (frame === null) {
        last = performance.now();
        frame = root.requestAnimationFrame(tick);
      }
    }

    arts.forEach(({ button, art }) => button.addEventListener('click', () => flip(art)));
    Motion.watch(() => {
      if (!burst && !page.isTurning()) restSky();
    });
    root.addEventListener('resize', () => {
      if (burst) settle();
      else if (sky) {
        sizeSky();
        drawSky();
      }
    });

    return {
      isTurning: page.isTurning,
      /** Shows a mode that was set without the switch. */
      follow(mode) {
        const interrupted = page.isTurning();
        if (interrupted && !page.yieldTo(mode)) return;
        const next = mode === 'dark' ? 1 : 0, changed = interrupted || next !== target;
        target = next;
        announce();
        if (changed) rest();
      },
      wear(next) {
        skin = trackSkin(next);
        render();
      },
      /** Moves the resting stars when another screen covers the page. */
      rehome() {
        if (sky) home().before(sky.layer);
      },
    };
  }

  root.EclipseSwitch = { mount };
})(window);

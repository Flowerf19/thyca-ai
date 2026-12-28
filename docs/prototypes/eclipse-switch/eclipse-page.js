(function (root) {
  'use strict';

  const CIRCLE = '::view-transition-new(root)';
  const CONTROLS = 'button, a[href], input, select, textarea, label';
  const TAP = 44;
  const CANCELLED = ['AbortError', 'InvalidStateError'];
  const { clamp } = root.EclipseMath;

  function controlAt(x, y) {
    return [...root.document.querySelectorAll(CONTROLS)].reverse().find((control) => {
      const box = control.getBoundingClientRect();
      const pad = control.classList.contains('eclipse') ? Math.max(0, (TAP - box.height) / 2) : 0;
      return x >= box.left && x <= box.right && y >= box.top - pad && y <= box.bottom + pad;
    });
  }

  function makePage(applyTheme) {
    const doc = root.document, rootEl = doc.documentElement;
    let wave = null;
    let pressed = null;

    function show(mode) {
      const ended = wave;
      wave = null;
      applyTheme(mode);
      if (!ended) return;
      ended.vt.skipTransition();
      if (ended.circle) ended.circle.cancel();
    }

    function turn(mode, origin, delay, duration) {
      if (wave) {
        wave.wanted = mode;
        return;
      }
      if (typeof doc.startViewTransition !== 'function') {
        applyTheme(mode);
        return;
      }
      const mine = { wanted: mode, front: mode, at: 0, delay, span: delay + duration, circle: null };
      wave = mine;
      mine.vt = doc.startViewTransition(() => {
        if (wave === mine) applyTheme(mine.front);
      });
      mine.vt.ready.then(() => {
        if (wave !== mine) return;
        const ring = (radius) => `circle(${radius.toFixed(1)}px at ${origin.cx.toFixed(1)}px ${origin.cy.toFixed(1)}px)`;
        mine.circle = rootEl.animate({ clipPath: [ring(0), ring(origin.maxRadius)] }, { pseudoElement: CIRCLE, delay, duration, easing: 'cubic-bezier(.18, .68, .28, 1)', fill: 'both' });
        mine.circle.pause();
        mine.circle.currentTime = 0;
      }, (err) => {
        if (!CANCELLED.includes(err.name)) throw err;
      });
      mine.vt.finished.then(() => {
        if (wave === mine) show(mine.wanted);
      });
    }

    function advance(dt) {
      if (!wave || !wave.circle) return;
      const onward = wave.wanted === wave.front;
      wave.at = clamp(wave.at + (onward ? dt : -dt), 0, wave.span);
      wave.circle.currentTime = wave.at;
      if (onward ? wave.at >= wave.span : wave.at <= wave.delay) show(wave.wanted);
    }

    doc.addEventListener('pointerdown', (event) => {
      pressed = event.target === rootEl ? controlAt(event.clientX, event.clientY) : event.target.closest(CONTROLS);
    }, true);
    doc.addEventListener('click', (event) => {
      const control = pressed;
      if (event.target !== rootEl || !control || controlAt(event.clientX, event.clientY) !== control) return;
      control.focus({ preventScroll: true, focusVisible: false });
      control.click();
    });

    return { turn, advance, show, isTurning: () => wave !== null };
  }

  root.EclipsePage = { makePage };
})(window);

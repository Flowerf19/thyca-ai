(function (root) {
  'use strict';

  const { clamp } = root.Kit;
  const CIRCLE = '::view-transition-new(root)';
  const CONTROLS = 'button,a[href],input,select,textarea,summary,label';
  const TAP = 44;
  const CANCELLED = ['AbortError', 'InvalidStateError'];

  /** Spreads a new theme over the whole page as a circle that can turn back. The browser sends no pointer event into the page while it spreads, so a press on a switch is passed on, and any other press ends the change first. */
  function create({ apply, switches, onReopen }) {
    const doc = root.document, rootEl = doc.documentElement;
    let wave = null, pressed = null, host = null;

    function finish(mode) {
      const ended = wave;
      if (mode !== ended.shown) apply(mode);
      void rootEl.offsetWidth;
      wave = null;
      rootEl.classList.remove('is-turning');
      ended.vt.skipTransition();
      if (ended.circle) ended.circle.cancel();
    }

    function turn(mode, origin, delay, duration) {
      if (wave) {
        wave.wanted = mode;
        return;
      }
      const mine = { wanted: mode, front: mode, shown: null, at: 0, delay, span: delay + duration, circle: null };
      wave = mine;
      rootEl.classList.add('is-turning');
      mine.vt = doc.startViewTransition(() => {
        if (wave !== mine) return;
        apply(mode);
        mine.shown = mode;
      });
      mine.vt.ready.then(() => {
        if (wave !== mine) return;
        const ring = (radius) => `circle(${radius.toFixed(1)}px at ${origin.cx.toFixed(1)}px ${origin.cy.toFixed(1)}px)`;
        mine.circle = rootEl.animate({ clipPath: [ring(0), ring(origin.maxRadius)] }, { pseudoElement: CIRCLE, delay, duration, easing: 'cubic-bezier(.18,.68,.28,1)', fill: 'both' });
        mine.circle.pause();
        mine.circle.currentTime = 0;
      }, (err) => {
        if (!CANCELLED.includes(err.name)) throw err;
      });
      mine.vt.finished.then(() => {
        if (wave === mine) finish(mine.wanted);
      });
    }

    function advance(dt) {
      if (!wave || !wave.circle) return;
      const onward = wave.wanted === wave.front;
      wave.at = clamp(wave.at + (onward ? dt : -dt), 0, wave.span);
      wave.circle.currentTime = wave.at;
      if (onward ? wave.at >= wave.span : wave.at <= wave.delay) finish(wave.wanted);
    }

    function stop() {
      if (wave) finish(wave.wanted);
    }

    const covers = (button, { clientX, clientY }) => {
      const box = button.getBoundingClientRect(), pad = Math.max(0, (TAP - box.height) / 2);
      return box.width > 0 && clientX >= box.left && clientX <= box.right && clientY >= box.top - pad && clientY <= box.bottom + pad;
    };
    const controlUnder = ({ clientX, clientY }) => doc.elementFromPoint(clientX, clientY)?.closest(CONTROLS) || null;

    doc.addEventListener('pointerdown', (event) => {
      if (event.target !== rootEl) {
        pressed = event.target.closest(CONTROLS);
      } else {
        pressed = switches.find((button) => covers(button, event)) || null;
        if (!pressed) {
          stop();
          pressed = controlUnder(event);
        }
      }
      host = pressed && pressed.closest('[popover]');
    }, true);
    doc.addEventListener('click', (event) => {
      const control = pressed;
      if (event.target !== rootEl || !control) return;
      if (switches.includes(control)) {
        if (host && !host.matches(':popover-open')) {
          host.showPopover();
          onReopen();
        }
        if (!covers(control, event)) return;
      } else {
        stop();
        if (controlUnder(event) !== control) return;
      }
      control.focus({ preventScroll: true, focusVisible: false });
      control.click();
    });
    doc.addEventListener('wheel', (event) => {
      if (event.target === rootEl) stop();
    }, { passive: true });

    return { turn, advance, stop, isTurning: () => wave !== null };
  }

  root.EclipsePage = { create };
})(window);

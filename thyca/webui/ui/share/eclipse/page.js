(function (root) {
  'use strict';

  const { clamp } = root.Kit;
  const CIRCLE = '::view-transition-new(root)';
  const CONTROLS = 'button,a[href],input,select,textarea,summary,label';
  const TAP = 44, LONGEST_MS = 2000;
  const CANCELLED = ['AbortError', 'InvalidStateError'];

  /** Spreads a new theme over the whole page as a circle that can turn back. The browser sends no pointer event into the page while it spreads, so a press on a switch is passed on, and any other press ends the change first. */
  function create({ apply, switches, onReopen }) {
    const doc = root.document, rootEl = doc.documentElement;
    let wave = null, press = {};

    function dress(mode) {
      wave.shown = mode;
      apply(mode);
    }
    function close() {
      wave = null;
      rootEl.classList.remove('is-turning');
    }

    function swap(mode) {
      rootEl.classList.add('is-turning');
      apply(mode);
      void rootEl.offsetWidth;
      rootEl.classList.remove('is-turning');
    }

    function finish(mode) {
      const ended = wave;
      if (mode !== ended.shown) dress(mode);
      void rootEl.offsetWidth;
      close();
      ended.vt.skipTransition();
      if (ended.circle) ended.circle.cancel();
    }

    function turn(mode, origin, delay, duration) {
      if (wave) {
        wave.wanted = mode;
        wave.due = performance.now() + LONGEST_MS;
        return;
      }
      const mine = { wanted: mode, front: mode, shown: mode === 'dark' ? 'light' : 'dark', due: performance.now() + LONGEST_MS, at: 0, delay, span: delay + duration, circle: null };
      wave = mine;
      rootEl.classList.add('is-turning');
      mine.vt = doc.startViewTransition(() => {
        if (wave === mine) dress(mode);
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
      }, () => {
        if (wave === mine) close();
      });
    }

    function advance(dt) {
      if (wave && performance.now() > wave.due) stop();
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

    const opens = (control, popover) => popover.contains(control) || control.popoverTargetElement === popover;
    function reopen({ control, popover }) {
      if (!popover || !control || popover.matches(':popover-open') || !opens(control, popover)) return;
      popover.showPopover();
      onReopen();
    }
    function forward(control, event) {
      if (control.matches(':disabled')) return;
      control.focus({ preventScroll: true, focusVisible: false });
      if (control.matches('select')) {
        control.showPicker();
        return;
      }
      const { detail, clientX, clientY, ctrlKey, metaKey, shiftKey, altKey } = event;
      control.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, composed: true, view: root, detail, clientX, clientY, ctrlKey, metaKey, shiftKey, altKey }));
    }

    doc.addEventListener('pointerdown', (event) => {
      press = {};
      if (event.target !== rootEl) {
        press.control = event.target.closest(CONTROLS);
        return;
      }
      press.popover = doc.querySelector('[popover="auto"]:popover-open,[popover=""]:popover-open');
      press.control = switches.find((button) => covers(button, event));
      if (press.control) return;
      stop();
      press.control = controlUnder(event);
    }, true);
    doc.addEventListener('click', (event) => {
      const { control, popover } = press;
      press = {};
      if (!control) return;
      reopen({ control, popover });
      if (event.target !== rootEl) return;
      const onSwitch = switches.includes(control);
      if (!onSwitch) stop();
      if (onSwitch ? covers(control, event) : controlUnder(event) === control) forward(control, event);
    }, true);
    doc.addEventListener('wheel', (event) => {
      if (event.target === rootEl) stop();
    }, { passive: true });

    return {
      turn, advance, stop, swap,
      isTurning: () => wave !== null,
      /** Ends the change for a mode that was set from outside. Answers false when the page already wears this mode through the change itself. */
      yieldTo(mode) {
        if (mode === wave.shown) return false;
        wave.shown = mode;
        finish(mode);
        return true;
      },
    };
  }

  root.EclipsePage = { create };
})(window);

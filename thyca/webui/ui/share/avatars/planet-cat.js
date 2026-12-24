(function (root) {
  'use strict';

  const { Planet25D } = root;
  const SHAPE = ['data-planet', 'data-variant', 'data-ring-pref', 'data-moons-pref', 'data-away'];
  const SIDES = { left: 1, right: -1 };
  const EMPTY = '<svg class="empty-seat" viewBox="0 0 64 64" aria-hidden="true"><use href="#i-seat"/></svg>';
  const sight = new IntersectionObserver((entries) => entries.forEach(({ target, isIntersecting }) => { if (isIntersecting) target.appear(); }), { rootMargin: '160px' });

  /** One cat planet inside ordinary markup. Its data attributes say who it is and how it feels; it is drawn when it first comes near the screen and stands still while `data-still` is "true". */
  class PlanetCat extends HTMLElement {
    static observedAttributes = [...SHAPE, 'data-expression', 'data-still'];

    #cat = null;
    #shown = false;
    #aim = null;

    connectedCallback() { sight.observe(this); }
    disconnectedCallback() {
      sight.unobserve(this);
      queueMicrotask(() => { if (!this.isConnected) this.#clear(); });
    }
    attributeChangedCallback(name, before, after) {
      if (!this.#shown || before === after) return;
      if (SHAPE.includes(name)) this.#draw();
      else if (name === 'data-expression') this.#cat?.express(after);
      else this.#cat?.hold(after === 'true');
    }
    appear() {
      if (this.#shown) return;
      this.#shown = true;
      this.#draw();
    }
    /** Turns the head toward a point given in units of its own width. */
    attend(x, y) {
      this.#aim = [x, y];
      this.#cat?.attend(x, y);
    }
    #clear() {
      this.#shown = false;
      this.#cat?.destroy();
      this.#cat = null;
      this.replaceChildren();
    }
    #draw() {
      const { planet, variant, ringPref, moonsPref, expression, still, away, peerFace } = this.dataset, aim = this.#aim || (peerFace && [SIDES[peerFace], 0]);
      this.#clear();
      this.#shown = true;
      if (away === 'true') { this.innerHTML = EMPTY; return; }
      this.#cat = Planet25D.mount(this, { planet, variant, expression, ring: ringPref === 'on', moons: moonsPref === 'on' });
      if (aim) this.#cat.attend(...aim);
      if (still === 'true') this.#cat.hold(true);
    }
  }

  customElements.define('planet-cat', PlanetCat);
})(window);

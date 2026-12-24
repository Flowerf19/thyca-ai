(function (root) {
  'use strict';

  const NS = 'http://www.w3.org/2000/svg';
  const TAU = Math.PI * 2, RAD = Math.PI / 180, SHADES = 32;

  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const n = (v) => Math.round(v * 100) / 100;
  const tenth = (v) => Math.round(v * 10) / 10;
  const ease = (v) => { const p = clamp(v, 0, 1); return p * p * (3 - 2 * p); };
  const times = (count, make) => Array.from({ length: count }, (_, i) => make(i));
  const seed = (i, k = 1) => { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); };
  const thump = (phase) => { const p = phase % 1; return Math.exp(-(((p - 0.15) / 0.08) ** 2)) + 0.55 * Math.exp(-(((p - 0.42) / 0.1) ** 2)); };

  function put(el, key, value) {
    const seen = el.written || (el.written = {});
    if (seen[key] === value) return;
    seen[key] = value;
    el.setAttribute(key, value);
  }
  function show(el, alpha) {
    const seen = n(clamp(alpha, 0, 1));
    put(el, 'opacity', seen);
    put(el, 'display', seen ? 'inline' : 'none');
  }
  function node(parent, markup = '') {
    const el = document.createElementNS(NS, 'g');
    el.innerHTML = markup;
    parent.append(el);
    return el;
  }

  const spring = (value, k, c) => ({ value, v: 0, target: value, k, c });
  function step(s, dt) {
    s.v += ((s.target - s.value) * s.k - s.v * s.c) * dt;
    s.value += s.v * dt;
  }

  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const css = (color) => `rgb(${color.map(Math.round).join(' ')})`;
  const mixes = new Map();
  function mix(from, to, share) {
    const shade = Math.round(share * SHADES), key = from + to + shade;
    if (!mixes.has(key)) {
      const a = rgb(from), b = rgb(to);
      mixes.set(key, css(a.map((c, i) => c + (b[i] - c) * shade / SHADES)));
    }
    return mixes.get(key);
  }

  const read = ({ base, moods = {} }, name) => Object.fromEntries(Object.entries({ ...base, ...moods[name] }).map(([key, value]) => [key, typeof value === 'string' ? rgb(value) : value]));
  const toward = (from, to, share) => (Array.isArray(to) ? to.map((v, i) => from[i] + (v - from[i]) * share) : from + (to - from) * share);
  function createLayer(table, rate, clocks = []) {
    const turns = Object.fromEntries(clocks.map((key) => [key, 0]));
    let goal = null, now = null;
    const layer = {
      turns,
      get now() { return now; },
      aim(next) { goal = next; now = now || { ...next }; },
      wear(name) { layer.aim(read(table, name)); },
      rest() { now = { ...goal }; },
      advance(dt) {
        const share = 1 - Math.exp(-dt * rate);
        Object.keys(goal).forEach((key) => { now[key] = toward(now[key], goal[key], share); });
        clocks.forEach((key) => { turns[key] += dt * now[key]; });
      },
    };
    return layer;
  }

  const reduced = root.matchMedia('(prefers-reduced-motion: reduce)'), watchers = new Set();
  let paused = false;
  const notify = () => watchers.forEach((run) => run());
  reduced.addEventListener('change', notify);
  const Motion = {
    get still() { return paused || reduced.matches; },
    pause(value) {
      if (paused === value) return;
      paused = value;
      notify();
    },
    watch(run) {
      watchers.add(run);
      return () => watchers.delete(run);
    },
  };

  root.Kit = { NS, TAU, RAD, clamp, n, tenth, ease, times, seed, thump, put, show, node, spring, step, rgb, css, mix, read, createLayer, Motion };
})(window);

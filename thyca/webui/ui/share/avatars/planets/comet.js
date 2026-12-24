(function (root) {
  'use strict';

  const { EXPRESSIONS, CRITTERS } = root;
  const { clamp, n, times, put, node } = root.Kit;
  const { createCritter } = root.CatBody;
  const HEAD = 21, SAMPLES = 14, STRIDE = 1 / 120, FADE = 0.2;
  const FIT = { bold: 1.35, spread: 1.12, drop: 2 };
  const STREAMS = [[-0.78, 0.56], [-0.42, 0.82], [0, 1], [0.4, 0.88], [0.78, 0.62]];
  const SHEETS = [{ name: 'veil', spread: 1, wide: 0.44, reach: 1, bubble: 1.22 }, { name: 'mist', spread: 0.8, wide: 0.42, reach: 0.86, bubble: 1.08 }, { name: 'core', spread: 0.5, wide: 0.34, reach: 0.68, bubble: 0.9 }];
  const FLECKS = 7;
  let serial = 0;

  function trace(route, age, { since, life, length }) {
    let t = Math.min(age, life), here = route(t), walked;
    const next = route(t + STRIDE), pace = Math.hypot(next[0] - here[0], next[1] - here[1]) || 1, ahead = [(next[0] - here[0]) / pace, (next[1] - here[1]) / pace];
    const start = walked = Math.max(0, age - life) * pace / STRIDE, steps = [[here[0], here[1], here[2], walked]];
    while (walked < length && t > since) {
      t = Math.max(since, t - STRIDE);
      const past = route(t);
      walked += Math.hypot(past[0] - here[0], past[1] - here[1]);
      steps.push([past[0], past[1], past[2], walked]);
      here = past;
    }
    const total = Math.min(length, walked), spots = [];
    for (let i = 0, k = 1; total > start && i <= SAMPLES; i++) {
      const goal = start + (total - start) * i / SAMPLES;
      while (k < steps.length - 1 && steps[k][3] < goal) k++;
      const a = steps[k - 1], b = steps[k], q = clamp((goal - a[3]) / (b[3] - a[3] || 1), 0, 1);
      spots.push({ x: a[0] + (b[0] - a[0]) * q, y: a[1] + (b[1] - a[1]) * q, z: b[2], s: goal / total });
    }
    spots.forEach((spot, i) => {
      const a = spots[Math.max(0, i - 1)], b = spots[Math.min(SAMPLES, i + 1)], size = Math.hypot(a.x - b.x, a.y - b.y);
      [spot.ax, spot.ay] = size ? [(a.x - b.x) / size, (a.y - b.y) / size] : ahead;
    });
    return { spots, ahead, grown: clamp(total / length * 1.8, 0, 1) };
  }

  function smooth(points) {
    const end = points.at(-1), mids = [];
    for (let i = 1; i < points.length - 1; i++) mids.push(`${n((points[i][0] + points[i + 1][0]) / 2)} ${n((points[i][1] + points[i + 1][1]) / 2)}`);
    return `${n(points[0][0])} ${n(points[0][1])} ${mids.length ? `Q ${n(points[1][0])} ${n(points[1][1])} ${mids.join(' T ')} ` : ''}L ${n(end[0])} ${n(end[1])}`;
  }
  function upTo(spots, end) {
    const cut = spots.findIndex((spot) => spot.s > end);
    if (cut < 1) return cut ? spots : [];
    const a = spots[cut - 1], b = spots[cut], k = (end - a.s) / (b.s - a.s), last = {};
    Object.keys(a).forEach((key) => { last[key] = a[key] + (b[key] - a[key]) * k; });
    return [...spots.slice(0, cut), last];
  }
  function ribbon(spots, edge) {
    const runs = [], out = { near: '', far: '' };
    spots.forEach((spot) => {
      const layer = spot.z < 0 ? 'far' : 'near', last = runs.at(-1);
      if (last && last.layer === layer) last.line.push(spot);
      else { if (last) last.line.push(spot); runs.push({ layer, line: [spot] }); }
    });
    runs.filter(({ line }) => line.length > 1).forEach(({ layer, line }) => {
      const rim = (way) => line.map((p) => { const w = edge(p.s, way); return [p.x - p.ay * w, p.y + p.ax * w]; }), left = rim(1), right = rim(-1).reverse();
      out[layer] += `M ${smooth(left)} L ${smooth(right)} Z `;
    });
    return out;
  }

  function sheetPath(spots, { spread, wide, reach }, r, age, grown) {
    const out = { near: '', far: '' }, front = spots.length ? spots[0].s : 0;
    STREAMS.forEach(([side, long], k) => {
      const end = long * reach * (1 + 0.07 * Math.sin(age * 8 + k * 2.3));
      const part = ribbon(upTo(spots, end), (s, way) => {
        const q = Math.min(1, s / end), curl = 0.3 * q * Math.sin(5 * q + k * 1.9 - age * 11), lead = front ? Math.min(1, (s - front) * 4) : 1;
        return r * (side * spread * (1 - q * 0.4) * (0.5 + grown * 0.5) + (curl + way * wide * lead * (1 - q) ** 0.8) * grown);
      });
      out.near += part.near;
      out.far += part.far;
    });
    return out;
  }
  const bubblePath = (x, y, r) => `M ${n(x - r)} ${n(y)} A ${n(r)} ${n(r)} 0 1 1 ${n(x + r)} ${n(y)} A ${n(r)} ${n(r)} 0 1 1 ${n(x - r)} ${n(y)} Z `;

  function create({ back, front, scale, mood, route, since, life }) {
    const id = `comet${++serial}`, fill = (name) => `url(#${id}-${name})`;
    const layers = SHEETS.map(({ name }) => `<path data-tail="${name}" fill="${fill(name)}"/>`).join('');
    const ramp = (name, stops) => `<linearGradient id="${id}-${name}" gradientUnits="userSpaceOnUse">${stops.map(([offset, color, alpha]) => `<stop offset="${offset}" stop-color="${color}" stop-opacity="${alpha}"/>`).join('')}</linearGradient>`;
    const far = node(back, layers), near = node(front, `<defs>${ramp('veil', [[0, '#5AAEF0', 0.6], [0.45, '#7DAEF4', 0.5], [1, '#A7A2F2', 0]])}${ramp('mist', [[0, '#9AD6FB', 0.8], [0.5, '#A9D3FB', 0.6], [1, '#BFC8FB', 0]])}${ramp('core', [[0, '#FFFFFF', 0.95], [0.5, '#EAF8FF', 0.8], [1, '#D8EBFF', 0]])}` +
      `<radialGradient id="${id}-coma"><stop offset=".5" stop-color="#8FD0FA" stop-opacity=".5"/><stop offset="1" stop-color="#8FD0FA" stop-opacity="0"/></radialGradient></defs>${layers}`);
    const coma = node(front, `<circle r="1" fill="${fill('coma')}"/>`), body = node(front, '');
    const flecks = times(FLECKS, () => node(front, '<circle r="4" fill="#BFE6FB"/><circle cx="-.8" cy="-.9" r="2.5" fill="#FFFFFF"/>'));
    const head = createCritter(body, CRITTERS.comet, { id: `${id}-head`, moods: EXPRESSIONS.LIST, mood, line: 2.6, fit: FIT });
    const tails = { near: [...near.querySelectorAll('[data-tail]')], far: [...far.querySelectorAll('[data-tail]')] }, ramps = [...near.querySelectorAll('linearGradient')];
    const place = (el, layer) => { if (el.parentNode !== layer) layer.append(el); };
    return {
      draw(age, dt) {
        const [x, y, z, size] = route(clamp(age, 0, life)), r = HEAD * size * scale, length = (70 + 78 * size) * scale, alive = age < life;
        const { spots, ahead: [ax, ay], grown } = trace(route, age, { since, life, length }), tip = spots.at(-1) || { x, y }, home = z < 0 ? 'far' : 'near';
        SHEETS.forEach((sheet, i) => {
          const path = sheetPath(spots, sheet, r, age, grown);
          if (alive) path[home] += bubblePath(x - ax * r * 0.16, y - ay * r * 0.16, r * sheet.bubble);
          put(tails.near[i], 'd', path.near);
          put(tails.far[i], 'd', path.far);
        });
        ramps.forEach((el) => { put(el, 'x1', n(x)); put(el, 'y1', n(y)); put(el, 'x2', n(tip.x)); put(el, 'y2', n(tip.y)); });
        flecks.forEach((el, i) => {
          const p = (age * 1.3 + i / FLECKS) % 1, spot = spots[Math.round(p * SAMPLES)] || { x, y, z, ax, ay }, off = ((i * 0.618) % 1 - 0.5) * 2 * r * (1.3 - p * 0.5);
          place(el, spot.z < 0 ? back : front);
          put(el, 'transform', `translate(${n(spot.x - spot.ay * off)} ${n(spot.y + spot.ax * off)}) scale(${n(Math.sin(p * Math.PI) * (0.55 + (i % 3) * 0.22) * scale)})`);
        });
        [coma, body].forEach((el) => { place(el, z < 0 ? back : front); put(el, 'opacity', alive ? 1 : 0); });
        put(coma, 'transform', `translate(${n(x)} ${n(y)}) scale(${n(r * 1.75)})`);
        [near, far, ...flecks].forEach((el) => put(el, 'opacity', n(clamp(1 - (age - life) / FADE, 0, 1))));
        head.aim(ax * 1.1, ay * 0.8);
        head.advance(age, dt);
        head.draw(age, x, y, r / 56);
        return [x, y];
      },
      done: (age) => age > life + FADE,
      remove() { [near, far, coma, body, ...flecks].forEach((el) => el.remove()); },
    };
  }

  root.Comet = { create };
})(window);

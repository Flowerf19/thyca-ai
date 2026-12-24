(function (root) {
  'use strict';

  const { TAU, clamp, n, times, seed, put, show, node, rgb, css, createLayer } = root.Kit;
  const { closedPath } = root.Globe;

  const RATE = 4.5, FEET = 44, BELLY = 34, DETAIL = { full: 14, plain: 7 }, STIR = { full: 0.03, plain: 0.07 };
  const STILL = { amount: 0, rise: 6, reach: 6, thick: 5, speed: 1, climb: 0, shake: 0, veil: 0 };
  const KINDS = {
    gale: {
      tone: { body: '#6FA5DE', light: '#F2F9FF', grain: '#A9D2F7' },
      gather: { rise: 44, reach: 15, thick: 8, speed: 7, shake: 0.5 }, wrap: { rise: 48, reach: 12, thick: 7, speed: 8 },
      stream: { flight: 0.55, strands: 6, long: 0.5, gap: 0.045, thick: [6.5, 11.5], sway: 6, waves: 1.3, weave: 0.7, spread: 40, grains: 8, veil: 0.5, core: 0.9 },
    },
    sand: {
      tone: { body: '#CF8A5A', light: '#EFC096', grain: '#B8713F' }, indoors: { body: '#8A3F26', light: '#F4CBA0', grain: '#FBE3C6' },
      gather: { rise: 54, reach: 14, thick: 18, speed: 6.4 }, wrap: { rise: 50, reach: 11, thick: 16, speed: 3 },
      stream: { flight: 0.8, strands: 8, long: 0.62, gap: 0.05, thick: [7, 40], sway: 12, waves: 1.1, weave: 2, spread: 36, grains: 48, veil: 0.24, core: 0.34 },
    },
    heat: {
      tone: { body: '#F58A3C', light: '#FFDDA6', grain: '#F58A3C' },
      gather: { rise: 58, reach: 13, thick: 12, speed: 2.2, climb: 0.3 }, wrap: { rise: 54, reach: 11, thick: 11, speed: 1.8, climb: 0.34 },
      stream: { flight: 0.85, strands: 7, long: 0.46, gap: 0.07, thick: [7, 15], sway: 9, waves: 1.3, weave: 0.8, spread: 40, grains: 14, veil: 0.45, core: 0.85 },
    },
    air: {
      tone: { body: '#F0A277', light: '#FFE9D6', grain: '#FFD2B4' },
      stream: { flight: 0.9, strands: 7, long: 0.7, gap: 0.08, thick: [6, 10], sway: 6, waves: 1.4, weave: 0.6, spread: 74, grains: 10, veil: 0.5, core: 0.9 },
    },
  };
  const WISPS = [
    { high: 0, lead: 0.4, span: 2.3, pace: 1, thick: 1 },
    { high: 0.2, lead: 3.3, span: 2, pace: 1.12, thick: 0.85 },
    { high: 0.38, lead: 1.7, span: 1.7, pace: 0.92, thick: 1 },
    { high: 0.56, lead: 4.9, span: 1.8, pace: 1.2, thick: 0.75 },
    { high: 0.76, lead: 0.1, span: 1.5, pace: 1.06, thick: 0.8 },
    { high: 1, lead: 2.6, span: 1.3, pace: 1.3, thick: 0.6 },
  ];
  const AROUND = [...WISPS, ...WISPS.map((wisp) => ({ ...wisp, lead: wisp.lead + Math.PI }))];
  const GRAINS = [[0.1, 0.9, 9], [0.3, 2.6, 5], [0.5, 4.4, 11], [0.7, 5.6, 7], [0.95, 1.6, 10], [0.2, 3.5, 12], [0.6, 0.2, 6], [0.85, 3, 13]];
  const PAIR = '<path data-dye="body" fill-opacity=".42"/><path data-dye="light" fill-opacity=".85"/>';
  const GRIT = '<path data-dye="grain" fill="none" stroke-width="2" stroke-linecap="round"/>';

  function ribbon(spine, width) {
    const left = [], right = [], end = spine.length - 1;
    spine.forEach(([x, y], i) => {
      const a = spine[Math.max(0, i - 1)], b = spine[Math.min(end, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], far = Math.hypot(dx, dy) || 1, w = width(i / end) / 2;
      left.push([x - dy / far * w, y + dx / far * w, 1]);
      right.unshift([x + dy / far * w, y - dx / far * w, 1]);
    });
    return closedPath([...left, ...right]);
  }

  const girth = (y) => Math.max(24, 56 * Math.sqrt(Math.max(0, 1 - (y / 51) ** 2)));
  function wispPaths(wisp, i, now, turns, plain, inside) {
    const samples = plain ? DETAIL.plain : DETAIL.full, phase = turns.speed, rising = clamp(now.climb * 8, 0, 1);
    const high = rising ? (wisp.high + turns.climb) % 1 : wisp.high, body = 1 - rising + rising * Math.sin(high * Math.PI) ** 0.7;
    const y = (inside ? BELLY : FEET) - now.rise * high, rx = girth(y) + now.reach + high * 3, head = wisp.lead + phase * wisp.pace;
    const spots = times(samples + 1, (j) => {
      const p = j / samples, a = head + (p - 1) * wisp.span * (1 + now.veil * 0.7), r = rx * (1 + 0.05 * Math.sin(a * 2 + i * 1.7) - (1 - p) * 0.05);
      return { p, near: Math.sin(a), at: [Math.cos(a) * r, y + Math.sin(a) * r * 0.27 + Math.sin(a * 3 + phase + i) * 1.4 + (1 - p) * 2.5] };
    });
    const girthAt = (spot, k) => now.thick * body * wisp.thick * k * (spot.p ** 0.9 * (1 - spot.p) ** 0.45 * 2.1) * (0.86 + spot.near * 0.24) * (1 + 0.34 * Math.sin(spot.p * 17 + i * 2.1 - phase * 1.6));
    const run = (front, k) => {
      const parts = [], shown = (one) => one && (front ? one.near >= 0 : one.near < 0);
      let open = [];
      spots.forEach((spot, j) => {
        if (shown(spot) || shown(spots[j - 1]) || shown(spots[j + 1])) open.push(spot);
        else { parts.push(open); open = []; }
      });
      parts.push(open);
      return parts.filter((list) => list.length > 2).map((list) => ribbon(list.map((spot) => spot.at), (p) => { const spot = list[Math.round(p * (list.length - 1))]; return girthAt(spot, k) * (shown(spot) ? 1 : 0.12); })).join(' ');
    };
    return [run(true, 1), run(true, 0.5), inside ? '' : run(false, 1), plain || inside ? '' : run(false, 0.5)];
  }

  const flow = (kind, phase) => ({ kind, state: { amount: 1, ...KINDS[kind][phase] } });
  function around({ back, front, plain, inside, murk }) {
    const far = node(back, PAIR), near = node(front, `${murk ? `<rect x="-76" y="-76" width="152" height="152" fill="${murk}"/>` : ''}${PAIR}${GRIT}`);
    const veil = murk && near.firstElementChild, grit = near.lastElementChild, dyed = [near, far].flatMap((el) => [...el.querySelectorAll('[data-dye]')]);
    const paths = [near, far].flatMap((el) => [...el.querySelectorAll('[fill-opacity]')]), wisps = (inside ? AROUND : WISPS).filter((_, i) => !plain || i % 3 !== 1);
    const layer = createLayer(null, RATE, ['speed', 'climb']);
    let stirred = null;
    layer.aim({ ...STILL, body: rgb('#FFFFFF'), light: rgb('#FFFFFF'), grain: rgb('#FFFFFF') });
    return {
      aim(state, kind) {
        const { now } = layer;
        if (!state) { layer.aim({ ...now, amount: 0 }); return; }
        const { tone, indoors } = KINDS[kind], dye = Object.fromEntries(Object.entries(inside && indoors || tone).map(([key, hex]) => [key, rgb(hex)]));
        layer.aim({ ...STILL, ...state, ...dye });
        if (now.amount < 0.01) { layer.rest(); layer.now.amount = 0; }
      },
      rest() { layer.rest(); stirred = null; },
      advance: layer.advance,
      draw(time, x, y) {
        const { now, turns } = layer, shown = now.amount < 0.01 ? 0 : now.amount;
        [near, far].forEach((el) => show(el, shown));
        if (!shown) { stirred = null; return; }
        const place = `translate(${n(x + Math.sin(time * 46) * now.shake)} ${n(y)})`;
        [near, far].forEach((el) => put(el, 'transform', place));
        if (veil) show(veil, now.veil);
        const moved = stirred ? Math.abs(turns.speed - stirred.phase) + (Math.abs(now.rise - stirred.rise) + Math.abs(now.reach - stirred.reach) + Math.abs(now.thick - stirred.thick)) * 0.06 : 1;
        if (moved < (plain ? STIR.plain : STIR.full)) return;
        stirred = { rise: now.rise, reach: now.reach, thick: now.thick, phase: turns.speed };
        dyed.forEach((el) => put(el, el === grit ? 'stroke' : 'fill', css(now[el.dataset.dye])));
        const drawn = wisps.map((wisp, i) => wispPaths(wisp, i, now, turns, plain, inside));
        paths.forEach((el, k) => put(el, 'd', drawn.map((one) => one[k]).join(' ')));
        put(grit, 'd', GRAINS.map(([high, lead, out], i) => {
          const a = lead + turns.speed * (1.1 + i * 0.07), level = (inside ? BELLY : FEET) - now.rise * high, r = girth(level) + now.reach + out * 0.6;
          return Math.sin(a) > -0.1 ? `M ${n(Math.cos(a) * r)} ${n(level + Math.sin(a) * r * 0.27 - out * 0.5)} h .01` : '';
        }).join(' '));
      },
    };
  }

  const PAST = 1.32, taper = (q) => q ** 0.7 * (1 - q) ** 0.35 * 1.9, thin = (p) => clamp((PAST - p) / (PAST - 0.95), 0, 1);
  function stream(parent, kind, { route, scale, hold = 0 }) {
    const { tone, stream: { flight, strands, long, gap, thick, sway, waves, weave, spread, grains, veil, core } } = KINDS[kind], lap = flight * (PAST + long);
    const el = node(parent, `<path fill="${tone.body}" fill-opacity="${veil}"/><path fill="${tone.light}" fill-opacity="${core}"/><path fill="none" stroke="${tone.grain}" stroke-width="${n(3 * scale)}" stroke-linecap="round"/>`);
    const lanes = times(strands, (i) => ({ lane: i / (strands - 1) * 2 - 1, late: gap * i * 2 % (gap * strands), phase: i * weave, wide: thick[0] + seed(i, 3) * (thick[1] - thick[0]) }));
    const spot = (p, off) => {
      const [x, y] = route(p), [u, v] = route(p + 0.01), far = Math.hypot(u - x, v - y) || 1;
      return [x - (v - y) / far * off, y + (u - x) / far * off];
    };
    const drift = (p, lane, phase, age) => (lane * spread * (0.4 + 0.6 * Math.sin(clamp(p, 0, 1) * Math.PI)) + sway * Math.sin(p * waves * TAU + phase - age * 5)) * scale;
    return {
      life: lap + gap * strands + hold,
      reach: flight,
      draw(age) {
        const drawn = ['', ''];
        lanes.forEach(({ lane, late, phase, wide }) => {
          const since = age - late, round = Math.floor(since / lap), head = (since - Math.max(0, round) * lap) / flight, tail = head - long;
          const from = clamp(tail, 0, PAST), to = clamp(head, 0, PAST);
          if (round * lap > hold || to - from < 0.03) return;
          const spine = times(13, (j) => { const p = from + (to - from) * j / 12; return spot(p, drift(p, lane, phase, age)); });
          [1, 0.45].forEach((k, layer) => { drawn[layer] += ribbon(spine, (q) => { const p = from + (to - from) * q; return wide * scale * k * thin(p) * taper(clamp((p - tail) / long, 0, 1)); }); });
        });
        [...el.children].slice(0, 2).forEach((path, i) => put(path, 'd', drawn[i]));
        put(el.lastElementChild, 'd', times(grains, (i) => {
          const since = age - seed(i, 5) * (gap * strands + hold), p = since / flight / (0.8 + seed(i, 6) * 0.4);
          if (p < 0 || p > 1) return '';
          const [x, y] = spot(p, drift(p, seed(i, 7) * 2.6 - 1.3, i, age));
          return `M ${n(x)} ${n(y)} h .01`;
        }).join(' '));
      },
      remove: () => el.remove(),
    };
  }

  function trail(parent, kind, width) {
    const { tone } = KINDS[kind], el = node(parent, `<path fill="${tone.body}" fill-opacity=".34"/><path fill="${tone.light}" fill-opacity=".8"/>`);
    return {
      draw(past) {
        if (past.length > 2) [1, 0.5].forEach((k, i) => put(el.children[i], 'd', ribbon(past, (p) => width * k * (1 - p) ** 0.8)));
      },
      remove: () => el.remove(),
    };
  }

  root.Wind = { KINDS, flow, around, stream, trail };
})(window);

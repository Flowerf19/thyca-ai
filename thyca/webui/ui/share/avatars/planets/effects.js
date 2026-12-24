(function (root) {
  'use strict';

  const { EXPRESSIONS, PLANETS, FAMOUS_MOONS, CRITTERS, CatBody, Wind } = root;
  const { TAU, clamp, n, ease, times, seed } = root.Kit;
  const INK = '#2B1D1B';
  const fade = (p) => Math.min(1, p * 6, (1 - p) * 2.5);
  const orbit = (angle, rx, ratio, tilt) => {
    const r = tilt * Math.PI / 180, x = Math.cos(angle) * rx, y = Math.sin(angle) * rx * ratio;
    return [x * Math.cos(r) - y * Math.sin(r), x * Math.sin(r) + y * Math.cos(r), Math.sin(angle)];
  };

  const fit = (svg, size) => `<g transform="scale(${size})">${svg}</g>`;
  const stroke = (d, color, width, alpha = 1) => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-opacity="${alpha}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const puff = (dark, mid, light) => `<g fill="${dark}"><circle cx="-6" cy="3" r="7"/><circle cx="6" cy="3.5" r="7.4"/><circle cx="1" cy="-3" r="8.6"/></g><g fill="${mid}"><circle cx="-6.6" cy="1.8" r="6"/><circle cx="5" cy="2.2" r="6.2"/><circle cx="0" cy="-4" r="7.4"/></g><circle cx="-2.4" cy="-6" r="3.6" fill="${light}"/>`;
  const burst = (spikes, long, short, ragged = 0) => times(spikes * 2, (i) => { const a = i / spikes * Math.PI, r = i % 2 ? short : long + seed(i) * ragged; return `${i ? 'L' : 'M'} ${n(Math.cos(a) * r)} ${n(Math.sin(a) * r)}`; }).join(' ') + ' Z';
  const polygon = (points) => `M ${points.map((point) => point.join(' ')).join(' L ')} Z`;
  const ball = (r, light, mid, dark) => `<circle r="${r}" fill="${dark}"/><circle cx="${-r * 0.12}" cy="${-r * 0.12}" r="${r * 0.86}" fill="${mid}"/><circle cx="${-r * 0.32}" cy="${-r * 0.36}" r="${r * 0.42}" fill="${light}"/>`;
  const bust = (name, mood, r, face) => fit(CatBody.still(CRITTERS[name], mood, { id: `bust-${name}`, line: 78 / r, fit: face }), n(r / 56));

  const HEART = 'M 0 -5 C -3.6 -13 -14 -12 -14 -2.8 C -14 5.2 -6 9.6 0 14 C 6 9.6 14 5.2 14 -2.8 C 14 -12 3.6 -13 0 -5 Z';
  const heart = `<path d="${HEART}" transform="translate(1.2 1.8)" fill="#A82355"/><path d="${HEART}" fill="#F0527F"/><ellipse cx="-6.4" cy="-5.4" rx="3.4" ry="2.2" transform="rotate(-32 -6.4 -5.4)" fill="#FFFFFF" fill-opacity=".85"/>`;
  const steam = puff('#BFC7CF', '#E6EBEF', '#FFFFFF'), soot = puff('#4A4145', '#6F6468', '#938789');
  const dust = '<path d="M -13 3 C -14 -3 -8 -5 -6 -4 C -5 -10 4 -11 6 -5 C 11 -6 14 -1 12 3 C 9 7 -9 8 -13 3 Z" fill="#DDA070" fill-opacity=".8"/><path d="M -8 0 C -7 -5 2 -8 4 -2 C 2 -1 -3 2 -8 0 Z" fill="#FAE0BF" fill-opacity=".7"/>';
  const crystal = '<path d="M 0 -13 L 6.5 -4 L 4.6 9 L 0 13 L -5 8 L -6.5 -4 Z" fill="#A9DDF6"/><path d="M 0 -13 L 6.5 -4 L 4.6 9 L 0 13 L 1.4 -3 Z" fill="#5FAEDB"/><path d="M 0 -13 L -6.5 -4 L 1.4 -3 Z" fill="#F3FCFF"/>';
  const rock = '<path d="M -6 -3 L -1 -6.4 L 5.4 -4 L 6.4 2 L 2 6 L -5 4.6 Z" fill="#8D7263"/><path d="M -6 -3 L -1 -6.4 L 5.4 -4 L 1 -.6 Z" fill="#CDB29C"/><path d="M 6.4 2 L 2 6 L -5 4.6 L 1 -.6 Z" fill="#674E45"/>';
  const drip = '<path d="M 0 -7 C -2 -3 -4.4 -.6 -4.4 2.2 C -4.4 4.8 -2.4 6.6 0 6.6 C 2.4 6.6 4.4 4.8 4.4 2.2 C 4.4 -.6 2 -3 0 -7 Z" fill="#6FC3F2"/><ellipse cx="-1.6" cy="1.6" rx="1" ry="1.7" fill="#FFFFFF"/>';
  const ember = '<circle r="3.4" fill="#F07A24"/><circle cx="-.7" cy="-.8" r="1.9" fill="#FFE27A"/>';
  const phobos = PLANETS.mars.moons[0].rock.body;
  const lump = `<path d="${phobos}" fill="#5F4C48"/><path d="${phobos}" transform="translate(-.5 -.5) scale(.86)" fill="#A9907F"/><ellipse cx="-2.8" cy="-1" rx="1.9" ry="1.5" fill="#5F4C48"/><ellipse cx="1.6" cy="-2.6" rx="2" ry=".9" fill="#E6D5C5"/>`;
  const flash = `<path d="${burst(10, 50, 26, 14)}" fill="#F0642A"/><path d="${burst(10, 34, 17, 9)}" fill="#FFD75A"/><circle r="13" fill="#FFFDF0"/>`;
  const prominence = '<path d="M -13 8 C -15 -10 -8 -24 14 -36 C 9 -25 20 -14 13 8 Z" fill="#F2602A"/><path d="M -9 8 C -10 -7 -5 -17 9 -26 C 6 -17 13 -9 9 8 Z" fill="#FF9E2C"/><path d="M -5 8 C -6 -2 -2 -10 5 -15 C 4 -8 8 -3 5 8 Z" fill="#FFE07A"/>';
  const plaster = '<g transform="rotate(-28)"><rect x="-17" y="-6" width="34" height="13" rx="6.5" fill="#B9825A"/><rect x="-17" y="-7" width="34" height="13" rx="6.5" fill="#F3CDA6"/><rect x="-6.5" y="-7" width="13" height="13" fill="#E6B589"/><g fill="#B9825A"><circle cx="-2.6" cy="-2.6" r="1"/><circle cx="2.6" cy="-2.6" r="1"/><circle cx="-2.6" cy="2" r="1"/><circle cx="2.6" cy="2" r="1"/></g></g>';
  const bead = `<circle r="19" fill="#FFF3C4" fill-opacity=".4"/><path d="${burst(9, 24, 8, 10)}" fill="#FFFBE6" fill-opacity=".9"/><circle r="9" fill="#FFFFFF"/>`;

  const CHUNK = [[-45, -77], [-15, -65], [18, -67], [46, -78], [65, -45], [71, 3], [57, 43], [21, 60], [-25, 59], [-58, 43], [-71, 5], [-62, -43]];
  const CORE = [[-31, -52], [-10, -49], [12, -50], [33, -53], [47, -33], [52, 1], [42, 31], [15, 45], [-19, 44], [-43, 31], [-53, 3], [-46, -32]];
  const facet = (from, to, fill, alpha) => `<path d="${polygon([...CHUNK.slice(from, to + 1), ...CORE.slice(from, to + 1).reverse()])}" fill="${fill}" fill-opacity="${alpha}"/>`;
  const block = `<path d="${polygon(CHUNK)}" fill="#C4E9FB" fill-opacity=".3"/>${facet(0, 3, '#FFFFFF', 0.8)}${facet(9, 11, '#FFFFFF', 0.42)}${facet(4, 6, '#69B4DE', 0.3)}${facet(6, 8, '#4C9CCB', 0.34)}` +
    `<path d="${CHUNK.map(([x, y], i) => `M ${x} ${y} L ${CORE[i].join(' ')}`).join(' ')} ${polygon(CORE)}" fill="none" stroke="#FFFFFF" stroke-width="1.5" stroke-opacity=".75" stroke-linejoin="round"/>` +
    `<path d="${polygon(CHUNK)}" fill="none" stroke="#74BBE2" stroke-width="2.6" stroke-linejoin="round"/>${stroke('M -59 -20 L -62 6 L -54 28 M -50 -40 L -53 -30', '#FFFFFF', 4, 0.95)}`;
  const snow = '<circle r="2.6" fill="#FFFFFF" stroke="#A9D8F0" stroke-width=".9"/>';

  const PROJECTILES = { crystal: { art: crystal, spin: 420 }, heart: { art: fit(heart, 1.15), spin: 0 } };
  const DEBRIS = { ember, rock, soot, ice: fit(crystal, 0.8), dust: fit(dust, 0.8), steam: fit(steam, 0.8), flash };
  const CLOSE_UP = { bold: 1.4, spread: 1.16, drop: 3 };

  const BARE = { items: [], place: () => [0, 0, 0, 0] };
  const tint = (color, alpha) => ({ color, alpha: typeof alpha === 'function' ? alpha : () => alpha });
  const windy = (kind, phase, color, alpha) => ({ wind: Wind.flow(kind, phase), ...(color && { tint: tint(color, alpha) }), ...BARE });
  const join = (...groups) => {
    const owner = groups.flatMap((g, k) => g.items.map((_, i) => [k, i]));
    return { items: groups.flatMap((g) => g.items), place: (t, i, ...rest) => groups[owner[i][0]].place(t, owner[i][1], ...rest) };
  };
  const vapour = (art, count, spread, rise, from = 0) => ({
    items: times(count, () => art),
    place: (t, i) => {
      const age = t - from - i * 0.16, p = (age / 1.5) % 1;
      return age < 0 ? [0, 0, 0, 0] : [(seed(i) - 0.5) * spread + Math.sin(p * 5 + i) * 6, -42 - p * rise, 0.5 + p * 0.75, fade(p) * 0.9];
    },
  });
  const drops = (columns, top, fall) => ({ items: columns.map(() => drip), place: (t, i) => { const p = (t * 0.95 + seed(i, 9)) % 1; return [columns[i], top + p * p * fall, 1.05 - p * 0.2, fade(p)]; } });
  const swarm = (art, count, rx, ratio, tilt, speed, size) => ({
    items: times(count, () => art),
    place: (t, i) => {
      const [x, y, z] = orbit(seed(i) * TAU + t * speed * (0.8 + seed(i, 2) * 0.4), rx * (0.88 + seed(i, 3) * 0.3), ratio, tilt);
      return [x, y + (seed(i, 4) - 0.5) * 16, size * (0.7 + seed(i, 5) * 0.6) * (1 + z * 0.22), 0.95, t * 60 * (seed(i, 6) - 0.5) + i * 40, z];
    },
  });

  const portrait = (moon, r) => `<circle r="${r}" fill="${moon.dark}"/><g transform="translate(${n(r * -0.07)} ${n(r * -0.07)}) scale(.92)">${CatBody.moonMarkup({ ...moon, r }, moon.mid)}</g><ellipse cx="${n(r * -0.36)}" cy="${n(r * -0.44)}" rx="${n(r * 0.3)}" ry="${n(r * 0.2)}" fill="#FFFFFF" fill-opacity=".5"/>`;
  const PEBBLES = [['#E9DCCB', '#B9A592', '#6E5B50'], ['#DAD6D6', '#A29C9E', '#5E585E'], ['#E6C9A8', '#B48E6C', '#6B4C3A']];
  const parade = ({ leads, crowd, rx, wide, tilt, rebel }) => {
    const heads = leads.map(([name, r]) => portrait(FAMOUS_MOONS[name], r)), tail = heads.length * 0.56 + 0.26;
    return {
      hideMoons: Infinity, still: 2,
      items: [...heads, ...times(crowd, (i) => ball(2 + seed(i, 4) * 1.6, ...PEBBLES[i % 3]))],
      place: (t, i) => {
        const lead = i < heads.length, back = lead ? i * 0.56 : tail + (i - heads.length) * 3.5 / crowd, out = ease(t * 1.7 - (lead ? i * 0.12 : 0.3 + seed(i) * 0.3));
        const [x, y, z] = rebel && !i ? orbit(1.6 - t * 0.95, rebel.rx, 0.3, rebel.tilt) : orbit(1.6 - back + t * 0.95, lead ? rx : rx + (seed(i, 2) - 0.5) * wide, 0.3, tilt);
        return [x * out, (y + (lead ? 0 : (seed(i, 3) - 0.5) * 13)) * out, out * (1 + z * 0.16), out, 0, z];
      },
    };
  };
  const backOut = (p) => { const q = Math.min(1, p) - 1; return 1 + 2.7 * q ** 3 + 1.7 * q ** 2; };
  const beat = (t) => 1 + 0.16 * Math.exp(-(((t * 1.5) % 1 - 0.15) ** 2) / 0.008) + 0.09 * Math.exp(-(((t * 1.5) % 1 - 0.42) ** 2) / 0.012);

  const LIST = {
    gale: windy('gale', 'gather'), blown: windy('gale', 'wrap'),
    storm: windy('sand', 'gather', '#D9854F', 0.3), dusty: windy('sand', 'wrap', '#C9804E', 0.42),
    warmth: windy('heat', 'gather', '#FF8A3C', (t) => 0.16 + 0.05 * Math.sin(t * 3)), warmed: windy('heat', 'wrap', '#FF8A3C', 0.14),
    flare: {
      tint: tint('#FFF6C8', (t) => 0.14 + 0.1 * Math.sin(t * 9)),
      ...join(
        { items: times(11, () => prominence), place: (t, i) => { const a = (i + seed(i, 3) * 0.5) / 11 * TAU, k = (0.55 + seed(i, 4) * 0.6) * (0.8 + 0.3 * Math.sin(t * 5 + i * 1.9)) * ease(t * 3); return [Math.cos(a) * 52, Math.sin(a) * 52, k, 1, a * 180 / Math.PI + 90 + Math.sin(t * 4 + i) * 9, -1, i % 2 ? -1 : 1]; } },
        { items: times(10, () => ember), place: (t, i) => { const p = (t * 0.9 + seed(i)) % 1, a = seed(i, 2) * TAU; return [Math.cos(a) * (56 + p * 52), Math.sin(a) * (56 + p * 52), 1.2 - p * 0.7, fade(p)]; } },
      ),
    },
    icy: { tint: tint('#E8F8FF', 0.2), ...swarm(crystal, 11, 88, 0.3, -16, 2.6, 0.72) },
    giving: { still: 3, lend: (t) => (t < 0.5 ? -0.3 * ease(t / 0.5) : t < 1.7 ? 1 : 1 - backOut((t - 1.7) / 0.5)), ...BARE },
    struck: { ride: true, tint: tint('#FF7FA8', 0.2), items: [heart], place: (t) => [0, 26, 1.15 * beat(t) * (t < 0.2 ? 1.4 - t * 2 : 1), 1] },
    roche: {
      hideMoons: 1, still: 3.4,
      items: times(27, (i) => (i ? rock : fit(lump, 1.75) + stroke('M -7 -3 L -2 0 L -4 4 M 1 -8 L 3 -3 L 7 -1', INK, 1.4))),
      place: (t, i) => {
        const fall = ease(t / 1.1), rx = 104 - fall * 22 + (seed(i, 3) - 0.5) * 15 * ease(t - 1.1);
        const spread = i ? ((i / 27) - 0.5) * TAU * ease((t - 1.1) / 1.5) : 0;
        const [x, y, z] = orbit(0.5 + t * 1.5 + spread, rx, 0.27, 16), shiver = t < 1.1 ? Math.sin(t * 50) * fall * 2.4 : 0;
        return [x + shiver, y, (i ? 0.62 + seed(i, 4) * 0.6 : 1) * (1 + z * 0.16), Number(Boolean(i) === t >= 1.1), seed(i, 5) * 360 + t * 40, z];
      },
    },
    moonPride: { moonGrow: 5.5, ...BARE },
    ringPride: { gleam: true, ...BARE },
    clearing: { hideMoons: Infinity, ...BARE },
    galileans: parade({ leads: [['io', 8.6], ['europa', 7.8], ['ganymede', 10.4], ['callisto', 9.4]], crowd: 14, rx: 88, wide: 22, tilt: -11 }),
    cronians: parade({ leads: [['titan', 10.6], ['enceladus', 7]], crowd: 30, rx: 98, wide: 30, tilt: -20 }),
    uranians: parade({ leads: [['titania', 8.4], ['oberon', 8.2], ['umbriel', 7.4], ['ariel', 7.4], ['miranda', 6]], crowd: 9, rx: 86, wide: 14, tilt: -80 }),
    neptunians: parade({ leads: [['triton', 10], ['proteus', 7], ['nereid', 6], ['larissa', 5.6]], crowd: 12, rx: 86, wide: 20, tilt: -16, rebel: { rx: 100, tilt: 26 } }),
    plutonians: parade({ leads: [['charon', 11], ['hydra', 5], ['nix', 4.8], ['kerberos', 3.6], ['styx', 3.3]], crowd: 0, rx: 88, wide: 0, tilt: -14 }),
    bloodMoon: {
      hideMoons: Infinity, still: 2,
      items: [bust('moon', EXPRESSIONS.MOON.doze, 26, CLOSE_UP), bust('bloodMoon', EXPRESSIONS.LIST.smug, 26, CLOSE_UP)],
      place: (t, i) => { const p = ease(t / 0.9); return [106 - p * 22, 14 - p * 38, 0.5 + p * 0.75, i ? ease((t - 0.8) / 0.9) : 1, Math.sin(t * 1.6) * 6]; },
    },
    eclipse: {
      still: 2,
      items: ['<circle r="62" fill="none" stroke="#FFF3C4" stroke-width="5" stroke-opacity=".9"/>', `<g style="--planet-ink:#A79CCB">${bust('shadow', EXPRESSIONS.MOON.doze, 60.5)}</g>`, bead],
      place: (t, i) => {
        const x = -190 * (1 - ease(t / 1.2)) + 190 * ease((t - 3.7) / 0.9), cover = clamp(1 - Math.abs(x) / 24, 0, 1);
        if (i === 1) return [x, 0, 1, clamp(4 - Math.abs(x) / 45, 0, 1)];
        if (i === 0) return [0, 0, 1 + Math.sin(t * 4) * 0.015, cover];
        return [44, -43, cover * (1 + Math.sin(t * 6) * 0.12), cover, t * 12];
      },
    },
    shield: {
      items: ['<circle r="80" fill="#73E8CF" fill-opacity=".2"/><circle r="80" fill="none" stroke="#2FB9A6" stroke-width="4"/><circle r="80" fill="none" stroke="#D8FFF4" stroke-width="1.6"/>' + stroke('M -66 -26 A 71 71 0 0 1 -26 -66', '#FFFFFF', 6, 0.85) + stroke('M -71 -8 A 71 71 0 0 1 -70 -12', '#FFFFFF', 6, 0.85), ...['#41D69B', '#7BE3E0', '#A98BEA'].map((color) => stroke('M -44 0 C -30 -14 -18 10 -4 -3 S 26 -12 44 2', color, 8, 0.7))],
      place: (t, i) => (i ? [Math.sin(t * 2 + i) * 6, -60 - i * 7, 0.9 + Math.sin(t * 3 + i) * 0.1, 0.85, Math.sin(t * 1.4 + i) * 5, i === 1 ? 1 : -1] : [0, 0, Math.min(1, 0.6 + t * 3) + Math.sin(t * 22) * 0.05 * Math.exp(-t * 3), 1]),
    },
    airless: { strip: true, tint: tint('#8E4B3C', 0.35), wind: { kind: 'sand', state: { amount: 0 } }, ...BARE },
    burnt: { still: 1.6, tint: tint('#5A2E22', (t) => 0.66 - 0.4 * ease((t - 1.4) / 1.8)), ...join(vapour(fit(soot, 0.9), 5, 80, 48, 0.1), { items: times(7, () => ember), place: (t, i) => { const a = seed(i) * TAU, p = clamp(1 - t / 2.2, 0, 1); return [Math.cos(a) * 46, Math.sin(a) * 40, 0.8 + Math.sin(t * 9 + i) * 0.3, p]; } }) },
    bruised: { ride: true, badge: true, tint: tint('#7C3F86', 0.22), items: [plaster], place: (t) => [31, 14, t < 0.3 ? 1.5 - t * 1.6 : 1, 1] },
    frozen: {
      tint: tint('#BFE8FA', 0.3), coat: block, items: times(5, () => snow),
      place: (t, i) => { const p = (t * 0.4 + seed(i)) % 1; return [(i - 2) * 36 + Math.sin(p * 6 + i) * 6, -92 + p * 140, 0.7 + seed(i, 3) * 0.6, fade(p)]; },
    },
    sizzle: { tint: tint('#BFE6F7', (t) => 0.5 * Math.exp(-t * 0.9)), ...vapour(steam, 8, 120, 62) },
    sweaty: { tint: tint('#F0502E', (t) => 0.42 + 0.08 * Math.sin(t * 6)), wind: Wind.flow('heat', 'wrap'), ...drops([-50, 48, -30, 58, 34], -34, 62) },
    melting: { tint: tint('#F6B28A', 0.3), wind: Wind.flow('heat', 'wrap'), ...drops([-47, -33, -19, -5, 9, 23, 37, 49], 26, 40) },
    fuming: { tint: tint('#E9402E', (t) => 0.3 + 0.12 * Math.sin(t * 7)), items: times(6, () => fit(steam, 0.7)), place: (t, i) => { const p = (t * 1.5 + Math.floor(i / 2) / 3) % 1, s = i % 2 ? 1 : -1; return [s * (40 + p * 36), -46 - p * 30, 0.4 + p * 0.8, fade(p)]; } },
    dim: { night: true, tint: tint('#17142E', 0.55), ...BARE },
    moonless: { hideMoons: Infinity, still: 2, night: true, tint: tint('#17142E', (t) => 0.55 * ease((t - 0.5) / 0.3)), ...BARE },
  };

  root.EFFECTS = { LIST, PROJECTILES, DEBRIS };
})(window);

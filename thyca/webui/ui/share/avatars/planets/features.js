(function (root) {
  'use strict';

  const { TAU, clamp, n, times, seed, thump, put, show, css, createLayer } = root.Kit;
  const { closedPath } = root.Globe;

  const RATE = 6;
  const LEVEL = { tilt: 0, open: 0, size: 1, drop: 0, sway: 0, pace: 0, spin: 0, glint: 0, shake: 0 };

  function halfRing(inner, outer, ratio, front, solid = true) {
    const s = front ? 1 : 0, y = front && solid ? -0.35 : 0;
    return `M ${-outer} ${y} A ${outer} ${n(outer * ratio)} 0 0 ${1 - s} ${outer} ${y}` +
      ` L ${inner} ${y} A ${inner} ${n(inner * ratio)} 0 0 ${s} ${-inner} ${y} Z`;
  }
  function wall(radius, ratio, front, h) {
    const ry = n(radius * ratio), s = front ? 0 : 1;
    return `M ${-radius} -0.7 A ${radius} ${ry} 0 0 ${s} ${radius} -0.7 L ${radius} ${h} A ${radius} ${ry} 0 0 ${1 - s} ${-radius} ${h} Z`;
  }
  const nearEdge = (r, ratio, from, to) => `M ${n(-r * Math.cos(from))} ${n(r * ratio * Math.sin(from))} A ${n(r)} ${n(r * ratio)} 0 0 0 ${n(-r * Math.cos(to))} ${n(r * ratio * Math.sin(to))}`;
  function icePaths(ring, count, ratio, spun, time) {
    const halves = [['', ''], ['', '']], [bright, outer] = ring.layers.filter(([, , fill]) => !fill);
    for (let i = 0; i < count; i++) {
      const lane = i % 3 ? bright : outer, radius = lane[0] + 1.2 + seed(i, 1) * (lane[1] - lane[0] - 2.4);
      const a = (i + seed(i, 2) * 0.8) / count * TAU + spun, x = n(Math.cos(a) * radius), y = n(Math.sin(a) * radius * ratio), half = halves[Math.sin(a) > 0 ? 1 : 0];
      if (i % 6) half[0] += `M ${x} ${y} h .01 `;
      else {
        const r = n(0.8 + 1.5 * Math.max(0, Math.sin(time * 3.1 + i * 1.7)));
        half[1] += `M ${n(x - r)} ${y} a ${r} ${r} 0 1 0 ${2 * r} 0 a ${r} ${r} 0 1 0 ${-2 * r} 0 Z `;
      }
    }
    return halves.flat();
  }

  const Ring = {
    defs: (id, { ring }) => (ring ? `<linearGradient id="${id}-ring" gradientUnits="userSpaceOnUse" x1="-93" y1="0" x2="93" y2="0"><stop offset="0" stop-color="${ring.top[0]}"/><stop offset=".42" stop-color="${ring.top[1]}"/><stop offset=".78" stop-color="${ring.top[2]}"/><stop offset="1" stop-color="${ring.top[3]}"/></linearGradient>` +
      `<linearGradient id="${id}-sheen" gradientUnits="userSpaceOnUse" x1="-93" y1="0" x2="5" y2="0"><stop offset=".1" stop-color="#FFFBEF" stop-opacity=".85"/><stop offset="1" stop-color="#FFFBEF" stop-opacity="0"/></linearGradient>` +
      `<linearGradient id="${id}-wall" gradientUnits="userSpaceOnUse" x1="-93" y1="0" x2="93" y2="0"><stop offset="0" stop-color="${ring.side[0]}"/><stop offset=".5" stop-color="${ring.side[1]}"/><stop offset="1" stop-color="${ring.side[2]}"/></linearGradient>` +
      `${ring.cast ? `<radialGradient id="${id}-cast" gradientUnits="userSpaceOnUse" cx="${ring.cast[0]}" cy="${ring.cast[1]}" r="${ring.cast[2]}"><stop offset=".2" stop-color="#6E4148" stop-opacity=".62"/><stop offset=".6" stop-color="#6E4148" stop-opacity=".3"/><stop offset="1" stop-color="#6E4148" stop-opacity="0"/></radialGradient>` : ''}` : ''),
    layers: (id, { ring }) => ring.layers.map(([, , fill, alpha]) => `<path fill="${fill || `url(#${id}-ring)`}" fill-opacity="${alpha || 1}"/>`).join(''),
    ice: ({ ring }, hero) => (ring.ice ? `<path data-ice="1" fill="none" stroke="#FFFFFF" stroke-width="${hero ? 1.5 : 2}" stroke-linecap="round"/><path data-ice="1" fill="#FFFFFF"/>` : ''),
    back: (id, planet, hero) => (planet.ring ? `<g data-part="ringBack"><path data-part="backWall" fill="url(#${id}-wall)" fill-opacity="${planet.ring.lip}"/><g data-part="backLayers">${Ring.layers(id, planet)}</g>` +
      `${planet.ring.cast ? `<path data-part="cast" fill="url(#${id}-cast)"/>` : ''}<path data-tint="1" data-part="backTint"/>${Ring.ice(planet, hero)}</g>` : ''),
    front: (id, planet, hero) => (planet.ring ? `<g data-part="ringFront"><path data-part="frontWall" fill="url(#${id}-wall)"/><g data-part="frontLayers">${Ring.layers(id, planet)}</g><path data-part="sheen" fill="none" stroke="url(#${id}-sheen)" stroke-width="1.1" stroke-linecap="round"/><path data-part="gleam" fill="none" stroke="#FFFFFF" stroke-width="4.4" stroke-linecap="round"/>` +
      `<path data-tint="1" data-part="frontTint"/>${Ring.ice(planet, hero)}</g>` : ''),
    shade: ({ ring }, hero, soft) => (ring ? `<g data-part="ringShade"><path data-part="ringShadePath" fill="${ring.shade}" fill-opacity="${hero ? 0.5 : 0.26}" ${soft}/></g>` : ''),
    create({ ring }, svg, part, hero) {
      const { base, moods } = ring.hoop || {}, layer = createLayer({ base: { ...LEVEL, ...base }, moods }, RATE, ['pace', 'spin']);
      const sides = [[...part.backLayers.children], [...part.frontLayers.children]], grains = [...svg.querySelectorAll('[data-ice]')], rim = ring.outer - 0.9, middle = (ring.inner + ring.outer) / 2;
      const solid = ring.layers.map(([from, to]) => ring.layers.some(([inner, outer, fill]) => !fill && inner <= from && outer >= to));
      return Object.assign(layer, {
        draw({ time, x, y, lean, ratio, tilt, lag, gleam, since }) {
          const { now, turns } = layer, slant = n(tilt + now.tilt + Math.sin(turns.pace) * now.sway), size = n(now.size * 100) / 100;
          const open = clamp(ratio + now.open + Math.cos(turns.pace) * now.sway * 0.007, 0.1, 0.5);
          const drift = Math.cos(turns.pace) * now.sway * 0.4 + Math.sin(time * 47) * now.shake;
          const place = `translate(${n(x + drift)} ${n(y - lag + 3 + now.drop)}) rotate(${slant}) scale(${size})`;
          const halves = [false, true].map((front) => ring.layers.map(([inner, outer], i) => halfRing(inner, outer, open, front, solid[i])));
          const bare = halves.map((paths) => paths.filter((_, i) => !ring.layers[i][2]).join(' ')), lip = wall(ring.outer, open, true, ring.wall);
          put(part.ringBack, 'transform', place);
          put(part.ringFront, 'transform', place);
          put(part.backWall, 'd', wall(ring.inner, open, false, ring.wall));
          put(part.frontWall, 'd', lip);
          sides.forEach((group, side) => group.forEach((el, i) => put(el, 'd', halves[side][i])));
          if (part.cast) put(part.cast, 'd', bare[0]);
          put(part.backTint, 'd', bare[0]);
          put(part.frontTint, 'd', `${lip} ${bare[1]}`);
          put(part.sheen, 'd', nearEdge(rim, open, 0.09, 1.47));
          show(part.gleam, gleam * 0.9);
          if (gleam) { const sweep = (since * 0.85 % 1) * (Math.PI + 0.9) - 0.45; put(part.gleam, 'd', nearEdge(middle, open, clamp(sweep - 0.32, 0.02, 3.12), clamp(sweep + 0.32, 0.03, 3.13))); }
          put(part.ringShade, 'transform', `rotate(${n(-lean)}) translate(${ring.shadow[0]} ${n(ring.shadow[1] - lag + now.drop)}) rotate(${slant}) scale(${size})`);
          put(part.ringShadePath, 'd', halfRing(ring.shadow[2], ring.shadow[3], open * 1.12, true));
          if (grains.length) icePaths(ring, hero ? ring.ice : ring.ice / 2, open, turns.spin, time).forEach((d, i) => { put(grains[i], 'd', d); show(grains[i], now.glint); });
        },
      });
    },
  };

  function tongues(sheet, phase, now, size, plain) {
    const count = plain && now.spike < 8 ? 42 : 54, base = 62 + sheet * 8.5, swell = 1.4 + sheet * 1.1, way = sheet % 2 ? -1 : 1, lobes = 5 + sheet;
    return closedPath(times(count, (i) => {
      const a = i / count * TAU, up = 0.65 - 0.35 * Math.sin(a);
      const ripple = Math.sin(a * 5 + phase * 0.7 * way + sheet * 2) + 0.7 * Math.sin(a * 3 - phase * 0.5 * way + sheet);
      const tongue = (1 - Math.abs(Math.sin(a * lobes + phase * 0.45 * way + sheet))) ** 1.6 * (0.7 + 0.3 * Math.sin(phase * 1.9 + a * 2 + sheet));
      const radius = 57 + (base - 57 + swell * now.wave * ripple + now.spike * up * tongue * (0.7 + sheet * 0.3)) * size + Math.sin(phase * 1.1 - sheet * 0.8) * 1.3;
      return [Math.cos(a) * radius, Math.sin(a) * radius, 1];
    }), false, plain);
  }
  const Corona = {
    defs: (id, { corona }) => (corona ? `<radialGradient id="${id}-corona"><stop data-glow="inner" offset=".5" stop-opacity=".75"/><stop data-glow="outer" offset=".66" stop-opacity=".36"/><stop data-glow="outer" offset=".82" stop-opacity=".12"/><stop data-glow="outer" offset="1" stop-opacity="0"/></radialGradient>` +
      `<radialGradient id="${id}-flame" data-part="flame" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="100"><stop data-glow="inner" offset=".56" stop-opacity=".6"/><stop data-glow="outer" offset=".76" stop-opacity=".3"/><stop data-glow="outer" offset="1" stop-opacity=".05"/></radialGradient>` : ''),
    back: (id, { corona }) => (corona ? `<g data-part="corona"><circle data-part="halo" r="106" fill="url(#${id}-corona)"/>${[2, 1, 0].map((sheet) => `<path data-sheet="${sheet}" fill="url(#${id}-flame)"/>`).join('')}</g>` : ''),
    create({ corona }, svg, part, hero) {
      const layer = createLayer(corona, RATE, ['speed']), sheets = [...svg.querySelectorAll('[data-sheet]')], stops = [...svg.querySelectorAll('[data-glow]')];
      return Object.assign(layer, {
        draw({ time, x, y, sx, sy }) {
          const { now, turns } = layer, flicker = 1 - now.flicker * (0.5 + 0.5 * Math.sin(time * 13) * Math.sin(time * 7.3)), size = now.size * (1 + Math.sin(time * 1.1) * now.breath);
          put(part.corona, 'transform', `translate(${n(x + Math.sin(time * 43) * now.shake)} ${n(y)}) scale(${n(sx)} ${n(sy)})`);
          show(part.corona, now.light * flicker);
          put(part.halo, 'transform', `scale(${n(size)})`);
          put(part.flame, 'r', n(57 + size ** 2 * 41));
          stops.forEach((el) => put(el, 'stop-color', css(now[el.dataset.glow])));
          sheets.forEach((el) => put(el, 'd', tongues(Number(el.dataset.sheet), turns.speed, now, size, !hero)));
        },
      });
    },
  };

  const Heart = {
    create({ heart }) {
      const layer = createLayer(heart, RATE, ['rate']);
      return Object.assign(layer, { swell: () => 1 + thump(layer.turns.rate) * layer.now.push * 3.2 });
    },
  };

  root.Features = { Ring, Corona, Heart };
})(window);

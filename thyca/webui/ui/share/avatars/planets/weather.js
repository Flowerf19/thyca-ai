(function (root) {
  'use strict';

  const { times, put, show, css, mix, createLayer } = root.Kit;
  const { shape, oval, arc, sweep, gather } = root.Globe;

  const RATE = 4, FLASH = { every: 1.5, long: 0.34 };
  const CLEAR = { pace: 1, size: 1, show: 1, hide: 0, heat: 0, gloom: 0, bolt: 0, ice: 0, ember: 0, night: 0, spark: 0, thick: 1, breath: 0, beat: 1.2, fold: 0, whole: 1, glow: '#FF4A14' };
  const MOODS = {
    calm: { pace: 0.6, size: 0.96 }, thinking: { pace: 1.5 }, focused: { pace: 0.8 }, smug: { pace: 1.9, size: 1.05 }, love: { pace: 1.5, size: 1.06 }, confused: { pace: 0.8, size: 0.95 },
    excited: { pace: 3, size: 1.08 }, hype: { pace: 5, size: 1.14 }, angry: { pace: 6.5, size: 1.3 }, alert: { pace: 0.2, size: 1.14 }, dizzy: { pace: 6, size: 1.1 },
    scared: { pace: 3, size: 0.8 }, cold: { pace: 0.4, size: 0.78 }, sleep: { pace: 0.2, size: 0.74 }, yawn: { pace: 0.4, size: 0.86 }, error: { pace: 0.2, size: 0.78 },
  };
  const BOLT = 'M 3 -11 L -6 1.6 L -.6 1.6 L -3.4 11 L 6.4 -2.4 L .8 -2.4 L 5 -11 Z';
  const SHORE = times(36, (i) => [i * 10, 2.6 * Math.sin(i * 0.873) + 1.7 * Math.sin(i * 2.443 + 1)]);
  const FLOCKS = [[-124, 42, 20], [-44, -2, 22], [30, 42, 17], [112, -4, 21], [170, 44, 19], [216, -40, 20]];
  const SPOT = { sway: [9, 9, 0.2] };

  const shaded = (mark, gloom) => mark.dim && mix(mark.stroke || mark.fill, mark.dim, gloom);
  const drift = (mark, { weather: { now, turns } }) => ({ when: turns.pace, stretch: Math.round(10 + Math.min(10, now.pace * 0.9)) / 10, color: shaded(mark, now.gloom) });
  const whirl = (mark, { weather: { now, turns } }) => {
    const [w, h] = mark.scale || [1, 1];
    return {
      move: { scale: [w * now.size, h * now.size], start: now.hide, turn: turns.pace * (mark.whirl || 0) },
      alpha: (mark.opacity || 1) * now.show * (mark.heat ? now.heat : 1), color: shaded(mark, now.gloom),
    };
  };
  const freeze = (mark, { weather: { now: { ice } } }) => ({ hidden: ice < 0.02, move: { at: [0, mark.pole * (94 - ice * (52 - mark.more * 0.4) - mark.more * ice)], turn: 0 } });

  const clouds = (look) => gather(FLOCKS.flatMap(([lon, lat, reach]) => [[0, 0, 1, 1.9, 0.95], [reach * 0.55, -4.6, 0.62, 1.4, 0.75], [-reach * 0.5, 4, 0.45, 1.1, 0.6]]
    .map(([x, y, long, thick, opacity], i) => shape(lon + x, lat + y, sweep(reach * long, 1.2, thick), { fill: '#FFFFFF', opacity, spin: 0.24, act: drift, fine: i === 2, ...look }))));
  const vortex = (rings, stroke, dim = {}) => {
    const white = { fill: '#FFFFFF', act: whirl, dim: dim.fill, ...SPOT };
    return [
      ...[[24, 12.4], [20, 10], [15, 7.2]].map(([w, h], i) => oval(0, -23, w, h, { ...white, fill: rings[i][0], opacity: rings[i][1] })),
      ...[[17.4, 8.4, 0.4, 1.7, 1.5], [17, 8.2, 3.6, 1.5, 1.3], [9, 4.2, 1.8, 2.2, 1.2]].map(([w, h, from, long, width]) => arc(0, -23, w, h, from, long, { stroke, width, whirl: 0.8, act: whirl, dim: dim.stroke, ...SPOT })),
      shape(-1, -36.5, sweep(23, 8, 3), { ...white, opacity: 0.95 }), shape(12, -41.5, sweep(12, 4, 1.5), { ...white, opacity: 0.7 }),
    ];
  };
  const iceCaps = [1, -1].flatMap((pole) => [[5, '#A9D8F0', 0.75], [0, '#F7FCFF', 0.96]].map(([more, fill, opacity]) => ({ points: SHORE, act: freeze, pole, more, fill, opacity })));

  const flash = (time, i) => {
    const t = (time + i * 0.62) % FLASH.every;
    return t > FLASH.long ? 0 : (t > 0.09 && t < 0.15 ? 0.25 : 1 - t / FLASH.long * 0.6);
  };
  const looks = ({ base, moods = {} }) => [base, ...Object.values(moods)];
  const uses = (planet, key) => Boolean(planet.weather) && looks(planet.weather).some((look) => look && look[key]);
  const fog = (key, fill, alpha) => `<rect data-part="${key}" data-veil="${key}" x="-72" y="-72" width="144" height="144" fill="${fill}" fill-opacity="${alpha}"/>`;

  const defs = (id, planet) => (uses(planet, 'ember') ? `<radialGradient id="${id}-ember" gradientUnits="userSpaceOnUse" cx="4" cy="58" r="84"><stop data-ember="1" offset=".1" stop-opacity=".95"/><stop data-ember="1" offset=".5" stop-opacity=".5"/><stop data-ember="1" offset="1" stop-opacity="0"/></radialGradient>` : '');
  const veils = (id, planet) => (uses(planet, 'night') ? fog('night', '#0B1638', 0.68) : '') + (uses(planet, 'ember') ? fog('ember', `url(#${id}-ember)`, planet.emberDepth || 1) : '');
  const bolts = ({ bolts: spots = [] }) => spots.map(([x, y, size, turn]) => `<g data-bolt="1"><g transform="translate(${x} ${y}) rotate(${turn}) scale(${size})"><ellipse rx="18" ry="14" fill="#FFF3B8" fill-opacity=".3"/><path d="${BOLT}" fill="#FFE24A" stroke="#B56A1E" stroke-width="1.4" stroke-linejoin="round"/></g></g>`).join('');

  function create({ weather, air }, svg) {
    const moods = Object.fromEntries([...new Set([...Object.keys(MOODS), ...Object.keys(weather.moods || {})])].map((name) => [name, { ...MOODS[name], ...(weather.moods || {})[name] }]));
    const layer = createLayer({ base: { ...CLEAR, ...(air ? { air } : {}), ...weather.base }, moods }, RATE, ['pace', 'beat']);
    const pick = (name) => [...svg.querySelectorAll(`[data-${name}]`)];
    const fogs = pick('veil'), skies = pick('sky'), embers = pick('ember'), strikes = pick('bolt');
    const pulse = () => 1 + Math.sin(layer.turns.beat) * layer.now.breath;
    return Object.assign(layer, {
      swell: () => layer.now.thick * pulse(),
      draw(time, still) {
        const { now } = layer;
        fogs.forEach((el) => show(el, now[el.dataset.veil] * pulse()));
        embers.forEach((el) => put(el, 'stop-color', css(now.glow)));
        if (now.air) skies.forEach((el) => put(el, 'stop-color', css(now.air)));
        strikes.forEach((el, i) => show(el, now.bolt * (still ? 1 : flash(time, i))));
      },
    });
  }

  root.Weather = { clouds, vortex, iceCaps, whirl, defs, veils, bolts, create };
})(window);

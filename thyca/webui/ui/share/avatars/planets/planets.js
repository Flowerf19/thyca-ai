(function (root) {
  'use strict';

  const { TAU, thump, mix, css } = root.Kit;
  const { shape, oval, arc, sweep, gather } = root.Globe;
  const { clouds, vortex, iceCaps, whirl } = root.Weather;

  const land = (fill, points, extra) => ({ at: [0, 0], points, fill, spin: 0.11, start: -124, crisp: true, ...extra });

  const area = (points) => points.reduce((sum, [x, y], i) => { const [u, v] = points[(i + 1) % points.length]; return sum + x * v - u * y; }, 0);
  const wound = (points) => (area(points) < 0 ? [...points].reverse() : points);
  const fuse = (lands) => lands.reduce((out, { points, ...look }) => {
    const last = out[out.length - 1];
    if (last && !look.opacity && !last.opacity && last.fill === look.fill) last.parts.push(wound(points));
    else out.push({ ...look, parts: [wound(points)] });
    return out;
  }, []);

  const GREEN = '#7C9C5C', SAND = '#D2B380';
  const DESERT = '#E8A062', ICE = '#EDF5F6';
  const RED_SPOT = { sway: [21, 9, 0.2] };

  const cap = (lat, extra) => ({ at: [0, lat], points: Array.from({ length: 24 }, (_, i) => [i * 15, 0]), ...extra });
  const tones = (warm, dark, core, rim) => [['#FFFDF6', 0.72], ['#FFF6E8', 0.3], [warm, 0.12], [dark, 0.42], [core, 0.66], [rim, 0.58]];
  const MERCURY_DRIFT = { sway: [0, 11, 0.17] };
  const twinkle = (mark, { time }) => ({ alpha: mark.opacity * (0.72 + 0.28 * Math.sin(time * 2.2 + mark.phase)) });
  const lava = (mark, { time, weather: { now } }) => ({ alpha: mark.opacity * now.ember * (0.86 + 0.14 * Math.sin(time * 5 + mark.phase)), hidden: now.ember < 0.02 });
  const smoulder = (mark, { weather: { now } }) => ({ color: mix(mark.stroke, '#FFF0A8', now.ember) });
  const gleam = (mark, { time, weather: { now } }) => {
    const size = Math.max(0, now.spark * (0.45 + 0.65 * Math.sin(time * 3.1 + mark.phase * 1.7)));
    return { hidden: size < 0.12, move: { scale: [size, size], turn: 0 } };
  };
  const MERCURY_PIT = { rim: '#E9DDCF', hole: '#6E5F59', floor: '#A89788', ...MERCURY_DRIFT };
  const crater = (lon, lat, size, { rim, hole, floor, ...drift } = MERCURY_PIT) => [
    oval(lon + size * 0.14, lat - size * 0.14, size * 1.18, size * 1.18, { fill: rim, opacity: 0.75, ...drift }),
    oval(lon, lat, size, size, { fill: hole, opacity: 0.62, ...drift }),
    oval(lon + size * 0.16, lat - size * 0.18, size * 0.76, size * 0.74, { fill: floor, opacity: 0.95, ...drift }),
  ];
  const hollow = (lon, lat, size, phase) => [
    ...crater(lon, lat, size).slice(0, 2),
    oval(lon + size * 0.1, lat - size * 0.12, size * 0.76, size * 0.72, { fill: '#5E9CC4', opacity: 0.95, ...MERCURY_DRIFT }),
    ...[[-0.26, 0.16, 0.3], [0.3, 0.08, 0.24], [0.06, -0.34, 0.27]].map(([x, y, k], i) => oval(lon + size * (x + 0.1), lat + size * (y - 0.12), size * k, size * k * 0.85, { fill: '#D9F6FF', opacity: 1, act: twinkle, phase: phase + i * 1.9, ...MERCURY_DRIFT })),
  ];
  const basin = (size, wobble) => Array.from({ length: 22 }, (_, i) => {
    const a = i / 22 * TAU, k = size * (1 + wobble * (Math.sin(a * 3 + 1) * 0.6 + Math.sin(a * 5 + 2.4) * 0.4));
    return [Math.cos(a) * k * 1.12, Math.sin(a) * k * 0.86];
  });
  const crack = (angle, from, to, kink) => [0, 0.35, 0.7, 1].map((p, i) => {
    const a = angle + [0, kink, -kink * 0.6, kink * 0.5][i], k = from + (to - from) * p;
    return [Math.cos(a) * k * 1.12, Math.sin(a) * k * 0.86];
  });
  const FISSURES = [[[-8, -22], [2, -17], [10, -21], [20, -15], [30, -19], [42, -12]], [[-22, -48], [-12, -52], [-4, -47], [8, -54], [20, -50]], [[-46, -20], [-54, -12], [-62, -16], [-72, -8]], [[30, 48], [40, 42], [48, 46], [58, 38]]];
  const CRACKS = [[0.2, 5, 23, 0.1], [0.95, 3, 17, -0.14], [1.5, 7, 22, 0.1], [2.2, 4, 19, 0.13], [2.75, 9, 24, -0.08], [3.4, 3, 18, 0.12], [4.05, 6, 23, -0.1], [4.6, 4, 15, 0.16], [5.2, 8, 23, 0.09], [5.8, 3, 18, -0.12]].map((c) => crack(...c));
  const haze = (lon, lat, reach, bend, thick, fill, opacity) => [[1.35, 0.4], [0.8, 0.6]].map(([k, share]) => shape(lon, lat, sweep(reach * (0.7 + k * 0.3), bend, thick * k), { fill, opacity: opacity * share, spin: -0.17 }));
  const MARS_DRIFT = { sway: [0, 6, 0.16] };
  const volcano = (lon, lat, size) => [
    oval(lon + size * 0.34, lat - size * 0.34, size * 1.02, size * 0.96, { fill: '#7A3324', opacity: 0.38, ...MARS_DRIFT }),
    ...[[1, 0, '#CB6E45'], [0.8, 0.16, '#DC8255'], [0.6, 0.31, '#EA9C6D'], [0.4, 0.44, '#F6BB91'], [0.2, 0.5, '#8E3F2B']].map(([k, up, fill]) => oval(lon - size * up, lat + size * up * 0.8, size * k, size * k * 0.94, { fill, ...MARS_DRIFT })),
  ];
  const slant = (points) => points.map(([x, y]) => [x, y - x * 0.36 + Math.sin(x * 0.13) * 2.4 - x * x * 0.009]);
  const GORGE = slant([[-30, 5.2], [-25, 3.4], [-19, 2], [-14, 3], [-9, 2.4], [-6, 5.4], [-2, 6.4], [2, 4], [6, 5], [10, 2.8], [16, 2], [21, 2.6], [27, 1.2], [31, -0.4], [26, -2.2], [20, -1.6], [14, -3.4], [8, -2.6], [3, -4.6], [-3, -4.4], [-8, -2.6], [-14, -3], [-19, -2], [-25, -5], [-30, -6], [-26, -2], [-23, 0.4]]);
  const SPURS = [slant([[8, 7.4], [14, 6.6], [20, 6], [14, 5.2]])];
  const canyon = (lon, lat) => [
    ...[...SPURS, GORGE].map((points) => shape(lon + 0.8, lat - 1.5, points, { fill: '#F4B388', opacity: 0.85, crisp: true, ...MARS_DRIFT })),
    ...[...SPURS, GORGE].map((points) => shape(lon, lat, points, { fill: '#8F3E2A', crisp: true, ...MARS_DRIFT })),
    shape(lon - 0.4, lat + 0.5, slant([[-20, 0.6], [-13, 1.4], [-7, 1.2], [-3, 3.4], [2, 2], [8, 1.6], [15, 0.8], [23, 0.6], [15, -1], [8, -0.8], [2, -2], [-6, -1.2], [-13, -1]]), { fill: '#5E2420', opacity: 0.85, crisp: true, ...MARS_DRIFT }),
  ];
  const frost = (lat, fill, opacity) => ({ at: [0, lat], points: Array.from({ length: 24 }, (_, i) => [i * 15, 1.6 * Math.sin(i * 0.785 + 1) + Math.sin(i * 1.309)]), fill, opacity, ...MARS_DRIFT });
  const FESTOON = [[-22, 7], [-12, 6.6], [-4, 4.4], [4, 0.6], [12, -2.4], [21, -3.4], [28, -2.6], [21, -2], [13, 0.2], [6, 3.6], [-2, 7]];
  const HOLLOW = [[-36, 1.4], [-27, 5.4], [-17, 11.4], [0, 14.4], [17, 11.6], [27, 6.4], [36, 2.4], [28, -4.6], [16, -11.6], [0, -14], [-17, -11.6], [-28, -4.8]];
  const GALILEANS = {
    io: { light: '#FFF6B4', mid: '#F0CC55', dark: '#A8782C', specks: [[-0.3, 0.2, 0.3, '#D9702E', 0.75], [-0.3, 0.2, 0.13, '#5E3320', 0.9], [0.42, -0.3, 0.2, '#D9813A', 0.7], [0.3, 0.5, 0.16, '#C46A30', 0.7]] },
    europa: { light: '#FFFFFF', mid: '#EADFD0', dark: '#9A8274', cracks: { color: '#D3A48B', width: 0.06, lines: [[[-0.5, -0.02], [-0.1, -0.16], [0.36, 0.06]], [[-0.24, 0.3], [-0.06, 0.06], [-0.02, -0.34]]] }, specks: [[0.3, 0.46, 0.24, '#C98F72', 0.4]] },
    ganymede: { light: '#F0E6D8', mid: '#B5A08C', dark: '#665348', specks: [[-0.3, -0.18, 0.42, '#7B6557', 0.65], [0.44, 0.3, 0.3, '#7B6557', 0.6], [0.36, -0.46, 0.13, '#FFFFFF', 0.9], [-0.2, 0.56, 0.15, '#FFFFFF', 0.8]] },
    callisto: { light: '#B59A84', mid: '#7A6353', dark: '#42332D', specks: [[-0.36, -0.24, 0.17, '#F6E9D6', 0.9], [0.3, -0.4, 0.1, '#F6E9D6', 0.85], [0.1, 0.14, 0.13, '#F6E9D6', 0.85], [0.5, 0.26, 0.1, '#F6E9D6', 0.8], [-0.24, 0.48, 0.11, '#F6E9D6', 0.85]] },
  };
  const CRONIANS = {
    titan: { light: '#FFE3A0', mid: '#F0AC4F', dark: '#AE652C', haze: [[1.24, '#F3B765', 0.22], [1.13, '#FFC56E', 0.5]], specks: [[-0.1, 0.3, 0.55, '#C97A35', 0.3], [0.2, -0.1, 0.4, '#C97A35', 0.22]] },
    enceladus: { light: '#FFFFFF', mid: '#CDE9F4', dark: '#5F92B0', cracks: { color: '#6FB4D2', lines: [[[-0.7, 0.1], [-0.1, 0.1], [0.4, 0.74]], [[-0.44, 0.56], [0, 0.44], [0.16, 0.86]]] } },
  };
  const tumble = (every, long) => (t) => {
    const p = Math.min(1, t % every / long);
    return { turn: 360 * p * p * (3 - 2 * p), x: 0, y: 14 * Math.sin(p * Math.PI) };
  };
  const rock = (turn, slide) => ({ turn, x: turn * slide, y: 0 });
  const ROLL = {
    excited: tumble(3.2, 0.95), hype: tumble(1.7, 0.85),
    angry: (t) => rock(15 * Math.sin(t * 7.5), 0.6), dizzy: (t) => rock(26 * Math.sin(t * 2.6), 0.3), sleep: (t) => rock(10 * Math.sin(t * 1.2), 0.8),
    alert: (t) => rock(48 * Math.sin(t * 6) * Math.exp(-t * 1.9), 0.3), scared: (t) => rock(-20 * (1 - Math.exp(-t * 4)), 0.6),
  };
  const URANIANS = {
    miranda: { light: '#FFFFFF', mid: '#CDD5DC', dark: '#6F7C8A', specks: [[-0.34, -0.3, 0.42, '#8795A3', 0.6], [0.42, 0.36, 0.38, '#8795A3', 0.55], [0.5, -0.44, 0.2, '#F7FBFF', 0.9]], cracks: { color: '#5F6E7D', lines: [[[-0.7, 0.16], [-0.4, 0.4], [-0.1, 0.64]], [[-0.1, 0.64], [0, 0.3], [0.1, -0.04]]] } },
    ariel: { light: '#FFFFFF', mid: '#E4E8EC', dark: '#8792A0', cracks: { color: '#A9B4C0', width: 0.06, lines: [[[-0.1, -0.02], [0.16, -0.16], [0.46, -0.1]], [[-0.4, 0.4], [-0.16, 0.24], [0.1, 0.34]]] } },
    umbriel: { light: '#8E939B', mid: '#5F646D', dark: '#33373F', specks: [[0.12, -0.62, 0.24, '#E8EDF2', 0.9], [-0.3, 0.2, 0.28, '#454A53', 0.7]] },
    titania: { light: '#F6EBE0', mid: '#C9B5A5', dark: '#735F55', specks: [[-0.4, 0.34, 0.24, '#93796A', 0.55], [0.3, -0.42, 0.16, '#FFF8EE', 0.9]], cracks: { color: '#A08777', width: 0.06, lines: [[[-0.02, 0.04], [0.24, 0.12], [0.4, 0.42]]] } },
    oberon: { light: '#E4CBBB', mid: '#AF9182', dark: '#5F4A43', specks: [[-0.3, -0.26, 0.2, '#6B4F46', 0.75], [0.34, 0.12, 0.24, '#6B4F46', 0.7], [-0.06, 0.52, 0.15, '#6B4F46', 0.7], [0.36, -0.5, 0.12, '#FFF3EA', 0.85]] },
  };
  const PHOBOS = { body: 'M -5.6 -1.4 C -5.4 -4.4 -2.4 -5 .4 -4.4 C 3 -4 5.4 -3 6 -.4 C 6.4 2.4 4 4.4 1 4.2 C -.8 4.1 -1.6 4.9 -3.4 4 C -5.2 3 -5.8 1 -5.6 -1.4 Z', pits: [[-2.7, -0.6, 2.1], [2.4, 1.8, 0.9], [2.2, -2, 0.7]] };
  const DEIMOS = { body: 'M -4 -.6 C -3.8 -3 -1.4 -3.2 .6 -3 C 3 -2.8 4.2 -1 3.8 .8 C 3.4 2.8 1.2 2.8 -.6 2.9 C -2.8 3 -4.2 1.6 -4 -.6 Z', pits: [[1.2, 0.8, 0.7]] };
  const HEART = Array.from({ length: 36 }, (_, i) => {
    const a = i / 36 * TAU;
    return [18 * Math.sin(a) ** 3, 14.5 * Math.cos(a) - 5.6 * Math.cos(2 * a) - 2.2 * Math.cos(3 * a) - 1.1 * Math.cos(4 * a)];
  });
  const NEPTUNIANS = {
    triton: { light: '#FFF6F2', mid: '#F0BFB8', dark: '#97707C', specks: [[0.26, -0.4, 0.4, '#CBDCDD', 0.75], [-0.38, -0.1, 0.2, '#CBDCDD', 0.55], [-0.2, 0.48, 0.13, '#B77F86', 0.55]] },
    proteus: { light: '#A9A4A8', mid: '#77727A', dark: '#3E3B44', specks: [[-0.24, 0.12, 0.36, '#57525C', 0.7], [0.42, -0.34, 0.16, '#C9C4C8', 0.6]] },
    nereid: { light: '#F4F6F8', mid: '#BFC5CC', dark: '#6C747F', specks: [[0.3, 0.2, 0.22, '#99A1AB', 0.6]] },
    larissa: { light: '#D8CFC8', mid: '#A39890', dark: '#5D544F', specks: [[-0.3, 0.3, 0.24, '#7D726B', 0.65], [0.34, -0.1, 0.18, '#7D726B', 0.55]] },
  };
  const HEART_DRIFT = { sway: [-6, 10, 0.18] };
  const CLEFT = [[1.8, -12], [-2.6, -6.6], [2.4, -1.6], [-1.8, 2.6]];
  const HALVES = [[1, [...HEART.slice(0, 19), ...CLEFT]], [-1, [...HEART.slice(18), HEART[0], ...[...CLEFT].reverse()]]];
  const beat = (mark, { heart: { now, turns }, lent, given }) => {
    const [w, h] = mark.scale || [1, 1], { role, half = 0 } = mark, split = now.crack > 0.04;
    const size = Math.max(0, now.size * (1 + thump(turns.rate) * now.push) * (1 - lent));
    const alpha = { dye: split ? 0 : Math.max(now.dye, given), half: Number(split), whole: split ? 0 : mark.opacity || 1 }[role];
    return { alpha, color: role === 'dye' && css(now.hue), move: { start: half * now.crack * 5, scale: [w * size, h * size], turn: -half * now.crack * 0.2 } };
  };
  const beating = (points, extra) => shape(0, -26, points, { act: beat, role: 'whole', ...HEART_DRIFT, ...extra });
  const blob = (x, y, rx, ry) => Array.from({ length: 10 }, (_, i) => [x + Math.cos(i / 5 * Math.PI) * rx, y + Math.sin(i / 5 * Math.PI) * ry]);
  const PLUTONIANS = {
    charon: { light: '#F6F1EE', mid: '#BDB3B0', dark: '#6A6068', cap: { level: -0.42, color: '#A9553F', alpha: 0.6 }, specks: [[0.36, 0.3, 0.2, '#6F6A72', 0.32], [-0.2, 0.58, 0.13, '#6F6A72', 0.28]] },
    nix: { light: '#FFFFFF', mid: '#D9D3CF', dark: '#8A807E', specks: [[0.2, 0.2, 0.34, '#B56A58', 0.55]] },
    hydra: { light: '#FFFFFF', mid: '#DDE3E8', dark: '#87909B', specks: [[-0.2, 0.36, 0.26, '#A9B3BE', 0.6]] },
    kerberos: { light: '#D9D2CE', mid: '#A79E9B', dark: '#625A5A' },
    styx: { light: '#EFE9E4', mid: '#BDB4AE', dark: '#766D69' },
  };

  root.FAMOUS_MOONS = { ...GALILEANS, ...CRONIANS, ...URANIANS, ...NEPTUNIANS, ...PLUTONIANS };
  root.PLANETS = {
    mercury: {
      tilt: -4, ratio: 0.1, skin: '#BFAE9E', inner: ['#C98C7C', '#D3A494'], contour: ['#A9805F', '#38436B'],
      emberDepth: 0.6, weather: {
        base: { spark: 0.3 },
        moods: {
          calm: { spark: 0.2 }, smug: { ember: 0.3, spark: 0.5 }, excited: { spark: 1 }, love: { spark: 1 }, hype: { ember: 0.8, spark: 0.7 }, angry: { ember: 1, spark: 0 }, alert: { whole: 0.94, spark: 0.6 },
          scared: { whole: 0.8, spark: 0.1 }, cold: { ice: 1, spark: 0, whole: 0.94 }, sleep: { night: 0.68, spark: 0.12 }, yawn: { night: 0.3, spark: 0.2 }, error: { night: 0.4, spark: 0 },
        },
      },
      shade: [['#FFEBD0', 0.75], ['#FFCB94', 0.42], ['#DDA078', 0.16], ['#64698A', 0.42], ['#3D4A76', 0.66], ['#7F9FD0', 0.62]], bands: [], moons: [],
      marks: [
        ...gather([
          ...[[-70, 8, 8], [74, 6, 8], [-24, -62, 7], [66, -46, 6], [-34, 50, 8], [30, 52, 6]].flatMap(([lon, lat, size]) => crater(lon, lat, size)),
          ...[[27, -38, 9.5, 1], [62, -20, 8, 3], [44, -62, 8, 5]].flatMap(([lon, lat, size, phase]) => hollow(lon, lat, size, phase)),
        ]),
        shape(-27, -29, basin(19.5, 0.07), { fill: '#F3DDBF', opacity: 0.55, ...MERCURY_DRIFT }), shape(-26.6, -29.4, basin(17.3, 0.08), { fill: '#D58F52', opacity: 0.62, ...MERCURY_DRIFT }), shape(-28, -28.4, basin(12, 0.16), { fill: '#EDB676', opacity: 0.55, ...MERCURY_DRIFT }),
        shape(-27, -29, basin(17, 0.1), { act: lava, light: true, phase: 0, fill: '#FF6A1C', opacity: 0.85, ...MERCURY_DRIFT }), shape(-27, -29, basin(8, 0.14), { act: lava, light: true, phase: 1, fill: '#FFD75E', opacity: 0.9, ...MERCURY_DRIFT }),
        ...gather(FISSURES.flatMap((points) => [['#FF4A14', 3.8, 0.5], ['#FFC04A', 1.2, 1]].map(([stroke, width, opacity]) => shape(0, 0, points, { act: lava, light: true, phase: 2, open: true, stroke, width, opacity, ...MERCURY_DRIFT })))),
        ...gather(CRACKS.map((points, k) => shape(-27, -29, points, { act: smoulder, open: true, scale: [0.66, 0.66], stroke: '#8C5233', width: k % 3 ? 0.75 : 1.05, ...MERCURY_DRIFT }))),
        ...crater(-35, -35, 2.8),
        ...iceCaps,
        ...[[29, -40, 1], [63, -22, 3], [45, -64, 5], [-46, -10, 2]].flatMap(([lon, lat, phase]) => [[11, '#8FDCFF', 0.45], [4.6, '#FFFFFF', 1]].map(([size, fill, opacity]) => oval(lon, lat, size, size, { act: gleam, light: true, phase, fill, opacity, ...MERCURY_DRIFT }))),
      ],
    },
    venus: {
      tilt: -20, ratio: 0.12, air: '#F3DFC6', weather: {
        base: { breath: 0.04, glow: '#FF9A5C' },
        moods: {
          angry: { thick: 1.6, ember: 0.95, breath: 0.14, beat: 5, glow: '#F2431C', air: '#FF7A3D' }, hype: { thick: 1.5, ember: 0.75, breath: 0.12, beat: 6, glow: '#FF7A22', air: '#FFA64F' },
          excited: { thick: 1.25, ember: 0.4, beat: 3, glow: '#FFAE4A', air: '#FFCF8A' }, love: { thick: 1.35, ember: 0.65, breath: 0.1, beat: 2.4, glow: '#FF8FA0', air: '#FFB3B0' },
          smug: { thick: 1.15, ember: 0.3 }, focused: { thick: 0.85 }, alert: { thick: 1.3 },
          sleep: { thick: 0.6, breath: 0.16 }, yawn: { thick: 0.7, breath: 0.1 }, error: { thick: 0.5, air: '#CFC8C4' },
          scared: { thick: 0.55, ember: 0.4, breath: 0.12, beat: 9, glow: '#A9C6E0', air: '#BFD3E4' }, cold: { thick: 0.5, ember: 0.7, breath: 0.12, beat: 10, glow: '#8FBCE6', air: '#A9CDEB' },
        },
      }, skin: '#F0E9E1', inner: ['#E3AE98', '#EBC3B1'], contour: ['#CDB9A6', '#5F6470'],
      shade: [['#FFFFFF', 0.85], ['#FFFFFF', 0.4], ['#EADFD4', 0.1], ['#A9A6AB', 0.4], ['#6F7480', 0.66], ['#B4BAC4', 0.6]], bands: [], moons: [],
      marks: [0, 120, 240].flatMap((lon) => [
        ...haze(lon - 20, -10, 34, -3, 8, '#EDB98F', 0.6), ...haze(lon + 46, 26, 26, 4, 5, '#EDBE9A', 0.42),
        ...haze(lon, 50, 48, -4, 4, '#FFFFFF', 0.9), ...haze(lon + 24, -20, 52, 7, 3.4, '#FFFFFF', 0.95),
        ...haze(lon + 70, -42, 56, 9, 4.4, '#FFFFFF', 0.85), ...haze(lon + 10, -34, 40, 8, 2.4, '#C9B9AD', 0.5),
      ]),
    },
    mars: {
      ring: {
        inner: 65, outer: 81, layers: [[65, 70, '#C98A5E', 0.5], [70, 81], [74.5, 75.3, '#A9603A', 0.55]], wall: 1.2, lip: 0.3,
        shadow: [4, 4, 65, 78], shade: '#6E2F22', top: ['#F6CFA6', '#E7A878', '#CF8355', '#B96A42'], side: ['#C07A4E', '#9C5636', '#7A3E2A'],
      },
      tilt: 4, ratio: 0.4, air: '#F4AC80', airDepth: 0.4, skin: '#D8764A', inner: ['#B9503C', '#C96A4C'], contour: ['#B25A36', '#5E2A26'],
      shade: tones('#E28A5A', '#97402C', '#642D31', '#A0564A'), bands: [],
      marks: [
        shape(-24, -34, [[-26, 3], [-12, 9], [6, 7], [24, 11], [34, 2], [20, -8], [-4, -10], [-20, -6]], { fill: '#8C3F2B', opacity: 0.5, ...MARS_DRIFT }),
        shape(72, 14, [[-24, 2], [-8, 8], [12, 5], [22, -2], [8, -9], [-14, -8]], { fill: '#8C3F2B', opacity: 0.42, ...MARS_DRIFT }),
        ...volcano(-58, 36, 10), ...canyon(12, -5),
        frost(69, '#F6D3BB', 0.75), frost(72.5, '#DCE8F0', 1), frost(75, '#FFFFFF', 1),
      ],
      wind: {
        kind: 'sand', inside: true,
        base: { amount: 0.92, rise: 14, reach: 7, thick: 9.2, speed: 1.1, shake: 0 },
        moods: {
          calm: { rise: 9, thick: 7.5, speed: 0.6 }, thinking: { rise: 11, speed: 0.8 }, focused: { rise: 10, speed: 0.8 }, smug: { rise: 20, speed: 1.9 }, love: { rise: 16, speed: 1.5 },
          excited: { rise: 24, thick: 10.2, speed: 2.5 }, hype: { rise: 34, reach: 10, thick: 11.9, speed: 3.8 }, angry: { rise: 64, reach: 8, thick: 17, speed: 4.4, veil: 0.68 },
          alert: { rise: 18, reach: 15, speed: 1.8 }, confused: { rise: 12, speed: 0.7 }, dizzy: { rise: 32, thick: 9.5, speed: 3.2 },
          scared: { rise: 7, reach: 4, thick: 6.1, speed: 2.4, shake: 1.2 }, cold: { rise: 5, reach: 3, thick: 5.4, speed: 1, shake: 1.2 },
          sleep: { amount: 0.6, rise: 2, reach: 5, thick: 5.1, speed: 0.25 }, yawn: { rise: 6, thick: 6.8, speed: 0.5 }, error: { amount: 0.45, rise: 1, thick: 5.1, speed: 0.2 },
        },
      },
      pair: true,
      moons: [
        { r: 5, rx: 82, ratio: 0.3, tilt: 12, speed: 0.95, phase: 2.6, light: '#E6D5C5', mid: '#A9907F', dark: '#5F4C48', rock: PHOBOS },
        { r: 3.6, rx: 101, ratio: 0.32, tilt: 8, speed: 0.5, phase: -0.5, light: '#F2E6D8', mid: '#C2AB97', dark: '#75615A', rock: DEIMOS },
      ],
    },
    uranus: {
      ringed: true,
      tilt: -82, ratio: 0.23, lift: 14, lean: -90, air: '#A9ECEF', skin: '#9FDDE2', inner: ['#D99AA0', '#E5B4B4'], contour: ['#6FB9C4', '#2F6478'],
      shade: tones('#86CCD6', '#4590A6', '#38607F', '#6FA9BD'),
      blush: '#FF4F86',
      ring: {
        inner: 63.6, outer: 73.4, layers: [[63.6, 73.4, '#CFEFF4', 0.2], [64, 64.8, '#3E6679', 0.75], [66, 66.9, '#3E6679', 0.8], [68.1, 69, '#4C7A8E', 0.85], [70.6, 73.4]], wall: 1.3, lip: 0.2,
        shadow: [3.5, 1, 63, 71], shade: '#1F5F7C', top: ['#86AEBE', '#B4D4DC', '#DDF0F2', '#F4FCFC'], side: ['#456C82', '#5F8FA1', '#93BECA'],
      },
      bands: [],
      marks: [
        cap(-24, { fill: '#6FBFCC', opacity: 0.35 }), cap(33, { fill: '#6DBECB', opacity: 0.42 }), cap(41, { fill: '#D8F7F5', opacity: 0.75 }), cap(57, { fill: '#FFFFFF', opacity: 0.8 }),
        ...[[-30, -20, 11, 0.14, 0.6], [26, -31, 9, 0.19, 0.5]].flatMap(([lon, lat, long, pace, opacity]) => [oval(0, lat, long, 2.2, { fill: '#F4FFFE', opacity, sway: [lon, 7, pace] }), oval(8, lat - 3.4, long * 0.55, 1.4, { fill: '#F4FFFE', opacity: opacity * 0.8, sway: [lon, 7, pace] })]),
      ],
      roll: ROLL,
      pair: true,
      moons: [
        { ...URANIANS.titania, r: 5.6, rx: 88, ratio: 0.45, tilt: -82, speed: 0.5, phase: 0.9 },
        { ...URANIANS.miranda, r: 4.8, rx: 96, ratio: 0.36, tilt: -78, speed: 0.72, phase: 3.7 },
      ],
    },
    neptune: {
      ring: {
        inner: 66, outer: 77, layers: [[66, 77, '#BFD8FF', 0.16], [67, 67.9, '#9FC0F5', 0.7], [70.5, 71.3, '#9FC0F5', 0.6], [74.4, 77]], wall: 1.1, lip: 0.2,
        shadow: [3.5, 4, 65, 75], shade: '#152A66', top: ['#A9C6FF', '#C9DCFF', '#E3EDFF', '#F4F8FF'], side: ['#5D7FC4', '#7C9CDA', '#A9C2EE'],
      },
      tilt: -20, ratio: 0.2, air: '#8DBBFF', skin: '#4576CF', inner: ['#C98BB4', '#D6A3C2'], contour: ['#7FAEF0', '#1C2F70'],
      shade: tones('#5C8CE0', '#2A4AA0', '#232F70', '#5575BE'),
      bands: [[58, 44, '#6E9BE6', 0.5], [30, 20, '#34609F', 0.35], [4, -5, '#6A98E4', 0.45], [-36, -46, '#2F56AE', 0.45]],
      marks: [
        ...clouds(), ...vortex([['#2F56B4', 0.4], ['#24439A', 0.6], ['#172B6E', 0.85]], '#7FA6EE'),
      ],
      blush: '#FF5F9E',
      weather: {
        moods: { smug: { fold: 0.3 }, excited: { pace: 5, fold: 0.7 }, hype: { pace: 9, fold: 1.1 }, angry: { fold: 0.6 }, scared: { hide: 120 }, sleep: { show: 0.16 }, yawn: { show: 0.5 }, error: { show: 0.45 } },
      },
      wind: {
        kind: 'gale',
        base: { amount: 0, rise: 12, reach: 6, thick: 3, speed: 1.5, shake: 0 },
        moods: {
          excited: { amount: 0.75, rise: 24, reach: 9, thick: 4.5, speed: 5 }, hype: { amount: 1, rise: 38, reach: 11, thick: 5.5, speed: 7.5 }, angry: { amount: 1, rise: 36, reach: 13, thick: 8, speed: 6.5, shake: 0.7 },
        },
      },
      moons: [{ ...NEPTUNIANS.triton, r: 6.6, rx: 98, ratio: 0.36, tilt: -30, speed: -0.45, phase: 1.5 }],
    },
    pluto: {
      tilt: -12, ratio: 0.1, air: '#9CCBF5', airDepth: 0.5, skin: '#D8B796', inner: ['#C98672', '#D59E86'], contour: ['#A98263', '#583A35'],
      shade: tones('#D9AB84', '#95654E', '#66474C', '#A2807A'), bands: [[82, 52, '#F6E3C8', 0.5], [6, -12, '#C98C66', 0.22]],
      marks: [
        shape(-62, -21, [[-46, 9], [-30, 11], [-14, 10.4], [2, 11.6], [15, 9.6], [26, 6], [32, 0], [27, -5.6], [15, -8.6], [0, -9], [-16, -11], [-32, -9.6], [-46, -9]], { fill: '#8F4A36', opacity: 0.78, ...HEART_DRIFT }),
        beating(HEART, { fill: '#8F4A36', opacity: 0.35, scale: [1.07, 1.07] }),
        beating(HEART, { fill: '#FFFBF3' }),
        beating([[-15.4, 4], [-13, 8.6], [-8, 9.8], [-3.4, 7], [-1.6, 1.4], [-2.2, -6], [-4.4, -9.6], [-9, -5.4], [-13.4, -0.4]], { fill: '#FFFFFF' }),
        ...[[8, 5.4, 2.4, 1.8], [12.6, 1.6, 1.8, 1.4], [6.4, -1.6, 1.7, 1.3], [3.8, -8, 1.4, 1.1]].map((spot) => beating(blob(...spot), { fill: '#E9CDB4', opacity: 0.8 })),
        beating(HEART, { role: 'dye', fill: '#FFFFFF' }),
        beating([[-13.4, 5.4], [-10.8, 8.6], [-7, 8.8], [-9.4, 6.6], [-11.8, 3]], { fill: '#FFFFFF', opacity: 0.85 }),
        ...HALVES.map(([half, points]) => beating(points, { role: 'half', half, fill: '#EE9DB2', crisp: true })),
      ],
      heart: {
        base: { rate: 0.9, push: 0.08, size: 1.1, crack: 0, dye: 0, hue: '#FF5C93' },
        moods: {
          calm: { rate: 0.7, push: 0.05 }, thinking: { rate: 1 }, focused: { rate: 0.8, push: 0.06 }, smug: { rate: 1.1, push: 0.1 }, confused: { rate: 0.8, push: 0.06 }, alert: { rate: 1.8, push: 0.2 },
          love: { rate: 1.5, push: 0.22, size: 1.24, dye: 0.95 }, excited: { rate: 2.1, push: 0.15, size: 1.14, dye: 0.4 }, hype: { rate: 2.7, push: 0.19, size: 1.18, dye: 0.65 }, angry: { rate: 2.2, push: 0.2, size: 1.18, dye: 0.92, hue: '#E23A2C' },
          scared: { rate: 3.3, push: 0.15, size: 0.8 }, dizzy: { rate: 1.4, push: 0.1 }, cold: { rate: 0.28, push: 0.05, size: 0.86, dye: 0.8, hue: '#8CCBEF' },
          sleep: { rate: 0.4, push: 0.07 }, yawn: { rate: 0.5, push: 0.07 }, error: { rate: 0.2, push: 0, size: 1.06, crack: 1 },
        },
      },
      moons: [{ ...PLUTONIANS.charon, r: 9.5, rx: 97, ratio: 0.64, tilt: -14, speed: 0.35, phase: -0.6 }],
    },
    sun: {
      tilt: -8, ratio: 0.12, lift: 10, corona: {
        base: { size: 1, wave: 1, spike: 0, speed: 1, light: 0.92, breath: 0.01, flicker: 0, shake: 0, inner: '#FFC13D', outer: '#FF8A1C' },
        moods: {
          smug: { size: 1.05, spike: 4 }, thinking: { speed: 1.5 }, focused: { size: 0.92, wave: 0.5 }, confused: { wave: 1.7, speed: 1.5 },
          excited: { size: 1.12, wave: 1.5, spike: 6, speed: 2.4, light: 1 }, hype: { size: 1.12, wave: 1.2, spike: 11, speed: 3, light: 1 },
          alert: { size: 1.1, spike: 7, speed: 1.6, light: 1 }, angry: { size: 1.02, wave: 0.5, spike: 32, speed: 5, light: 1, inner: '#FF8A24', outer: '#EE2D16' },
          love: { size: 1.06, wave: 1.2, breath: 0.03, inner: '#FFA875', outer: '#FF4F78' }, sleep: { size: 0.8, wave: 0.4, speed: 0.5, light: 0.55, breath: 0.06 },
          yawn: { size: 0.88, wave: 0.6, speed: 0.6, light: 0.7, breath: 0.04 }, scared: { size: 0.72, wave: 0.5, speed: 4, light: 0.8, shake: 0.9 },
          cold: { size: 0.66, wave: 0.4, speed: 4, light: 0.62, shake: 1.1, inner: '#FFD98A', outer: '#FFAF5C' }, error: { size: 0.7, wave: 0.6, speed: 0.8, light: 0.6, flicker: 0.75 },
          dizzy: { wave: 2, speed: 5 },
        },
      }, skin: '#FFC94F', inner: ['#F08A35', '#F7A745'], contour: ['#E98A2C', '#D9641F'],
      shade: [['#FFFBE0', 0.95], ['#FFE98F', 0.6], ['#FFC24A', 0.1], ['#F58B28', 0.5], ['#E9651F', 0.72], ['#F58A35', 0.7]],
      bands: [], moons: [],
      marks: [
        ...gather(Array.from({ length: 44 }, (_, i) => {
          const lat = Math.asin(1 - 2 * (i + 0.5) / 44) * 180 / Math.PI, size = 6 + (i * 7 % 5) * 0.9;
          return oval(i * 137.5, lat, size / Math.max(0.35, Math.cos(lat * Math.PI / 180)), size, { fill: i % 3 ? '#FFE88F' : '#F9A435', opacity: 0.17, spin: 0.1 });
        })),
        ...gather([[-34, -34, 9], [-17, -29, 5], [96, 30, 8], [112, 34, 4.5], [205, -30, 9], [222, -25, 5]].flatMap(([x, y, r]) => [
          oval(x, y, r * 1.25, r, { fill: '#EE8424', opacity: 0.75, spin: 0.1 }), oval(x, y, r * 0.65, r * 0.52, { fill: '#8E3F17', opacity: 0.9, spin: 0.1 })])),
      ],
    },
    earth: {
      tilt: -23, ratio: 0.2, bolts: [[-33, 16, 1, 8], [44, 6, 0.8, -10]], weather: {
        moods: { angry: { gloom: 1, bolt: 1 }, cold: { ice: 1 }, scared: { gloom: 0.3 }, sleep: { night: 1 }, error: { gloom: 0.6, show: 0.6 } },
      }, air: '#86CBFF', skin: '#2F72A8', inner: ['#E79A92', '#F0B4A4'], contour: ['#A9E0F5', '#1F4A78'],
      shade: [['#F4FAFF', 0.5], ['#BBD9EA', 0.22], ['#4C88B5', 0.05], ['#1A4A7A', 0.42], ['#142F58', 0.66], ['#3F709F', 0.6]],
      bands: [],
      marks: [
        ...fuse([
          land(GREEN, [[-17, 15], [-10, 30], [10, 37], [32, 31], [43, 12], [51, 11], [40, -5], [35, -24], [20, -35], [12, -17], [9, 4], [-8, 5]]),
          land(GREEN, [[-9, 36], [-9, 43], [-1, 44], [-4, 48], [4, 52], [9, 57], [20, 55], [22, 60], [14, 57], [6, 61], [14, 68], [28, 71], [42, 67], [68, 69], [82, 74], [104, 78], [130, 72], [160, 70], [179, 67], [172, 60], [162, 58], [157, 51], [154, 59], [140, 58], [137, 53], [140, 47], [130, 42], [129, 35], [126, 35], [124, 40], [118, 39], [122, 37], [119, 34], [122, 30], [119, 25], [113, 22], [108, 21.5], [106, 19], [109, 14], [109, 11.5], [105, 8.6], [104.5, 10.5], [101, 13], [99.5, 10], [103, 5], [104, 1.4], [101, 3], [98, 9], [98, 15], [94, 17], [91, 22], [87, 21], [80, 15], [80, 11], [77.5, 8], [74, 14], [72, 21], [67, 25], [57, 26], [50, 30], [56, 25], [59, 22], [52, 16], [44, 12.5], [39, 21], [35, 29], [35, 36], [27, 37], [26, 40], [20, 38], [19, 42], [13, 45], [18, 40], [15, 38], [9, 44], [3, 42], [-2, 37]]),
          ...[
            [[95, 5.6], [99, 3], [104, -2], [106, -5.8], [102, -4.5], [98, 0]],
            [[105, -6], [110, -6], [115, -7.6], [114, -9], [107, -8]],
            [[109, 1.5], [113, 3.5], [117, 7], [119, 5], [117.5, 1], [116, -4], [111, -3.5]],
            [[119.5, 0.5], [125, 1.8], [121, -1], [123, -4.5], [120.5, -5.6], [119, -3]],
            [[131, -1], [138, -1.6], [146, -5.5], [150, -10.5], [143, -8.5], [138, -8], [133, -4]],
            [[120, 18.5], [122.4, 18.4], [122, 15], [124, 12.8], [120.5, 13.8]],
            [[122, 8], [125.6, 9.8], [126.4, 6.6], [124, 5.8]],
            [[120.2, 23], [121.6, 25.4], [121, 22]],
            [[108.6, 19.8], [111, 20], [109.6, 18.2]],
            [[130, 32], [131, 34.4], [136, 35.8], [140, 40], [141.6, 45], [145, 43.4], [141.6, 38], [140, 35], [135, 33.6]],
            [[79.7, 9.6], [82, 7.4], [80.4, 6]],
            [[-5, 50], [1.5, 52], [-2, 57], [-5, 58.4], [-4, 54]],
            [[44, -16], [50, -13], [48, -25], [44, -24]],
            [[173, -35], [178, -38], [172, -44], [167, -46], [172, -40]],
          ].map((points) => land(GREEN, points)),
          land(SAND, [[62, 43], [76, 42], [92, 44], [108, 44], [106, 39], [92, 37], [78, 36], [64, 38]], { opacity: 0.7 }),
          land(GREEN, [[-168, 66], [-156, 71], [-140, 69.5], [-128, 70], [-114, 68], [-100, 68], [-94, 71], [-87, 68], [-93, 62], [-94, 58.5], [-85, 55.5], [-82, 52.5], [-79.5, 51.5], [-79, 55], [-77, 58], [-78, 62], [-72, 61.5], [-68, 58.5], [-64, 60], [-61, 56], [-56, 52.5], [-60, 50], [-66, 50], [-65, 47], [-61, 46], [-66, 44], [-70, 43], [-71, 41], [-75, 39], [-76, 35], [-81, 31.5], [-80, 27], [-81, 25.2], [-82.8, 28], [-84, 30], [-89, 30], [-94, 29.5], [-97.4, 27], [-97.6, 22], [-95, 18.5], [-91, 18.6], [-90, 21.3], [-87, 21.4], [-88, 17], [-84, 15.8], [-83.5, 11], [-80, 9.2], [-77.5, 8.6], [-80, 7.4], [-83, 8.3], [-86, 11], [-88, 13], [-94, 16], [-99, 16.8], [-105, 20], [-106, 23.5], [-109.5, 27], [-112.8, 31.2], [-114.6, 31], [-111.5, 26.5], [-109.6, 23], [-112, 25], [-115, 29], [-117, 32.5], [-121, 35], [-124, 40], [-124, 47], [-128, 51], [-134, 58], [-140, 60], [-147, 61], [-152, 59.5], [-161, 55.5], [-158, 59], [-165, 61], [-161, 64]]),
          land(GREEN, [[-77.5, 8.5], [-75, 11], [-71.5, 12.3], [-68, 11], [-62, 10.6], [-57, 6], [-51.5, 4.5], [-50, 0], [-44, -2.5], [-38.5, -3.7], [-35, -6], [-35, -9], [-39, -13.5], [-39.5, -19], [-42, -23], [-48, -26], [-49, -29], [-53.5, -34], [-58, -34.5], [-57, -37.5], [-62, -39], [-65, -42], [-65.5, -46], [-69, -50], [-68.5, -53], [-66, -55], [-71, -54.5], [-75, -50], [-74, -44], [-73.5, -38], [-71.5, -30], [-70.3, -19], [-76, -14], [-81, -6], [-80, -2.5], [-80, 1], [-77.5, 4]]),
          ...[
            [[-80, 73], [-70, 70.5], [-62, 66.5], [-66, 63], [-73, 65], [-72, 68], [-85, 71]],
            [[-85, 22], [-80, 23], [-74.5, 20.2], [-78, 20.6]], [[-74, 19.8], [-69, 19.2], [-70, 18], [-74, 18.2]], [[-59, 48], [-55.5, 51], [-53, 47]],
          ].map((points) => land(GREEN, points)),
          land(ICE, [[-72, 78], [-60, 82], [-35, 83.5], [-20, 80], [-22, 72], [-32, 68], [-42, 60.5], [-50, 62], [-53, 68], [-57, 75]]),
          land(SAND, [[-118, 42], [-109, 43], [-104, 34], [-106, 27], [-113, 33]], { opacity: 0.8 }),
          land(SAND, [[-78, 0], [-75, -8], [-68, -16], [-66, -24], [-68.5, -34], [-71, -46], [-72, -44], [-71.5, -33], [-70, -22], [-73.5, -15], [-79, -6]], { opacity: 0.85 }),
          land(DESERT, [[114, -22], [114, -26], [115.5, -32], [118, -35], [123.5, -34], [129, -31.6], [134, -32.6], [136, -35], [138, -33], [138.5, -35.6], [141, -38.2], [146.5, -39], [150, -37.4], [151.5, -33], [153.5, -28], [152.5, -25], [149, -21], [146, -19], [145.3, -15], [142.5, -10.8], [141.6, -14], [140.5, -17.5], [137, -16], [135.5, -14.8], [136.8, -12.2], [132.5, -11.4], [130.2, -13.2], [128.5, -15], [125.5, -14.3], [122.2, -18], [118.5, -20.3]]),
          land(GREEN, [[142.5, -11.5], [145.3, -15], [146, -19], [149, -21], [152.5, -25], [153.5, -28], [151.5, -33], [150, -37.4], [146.5, -39], [141, -38.2], [144.5, -35.5], [148.5, -31.5], [149, -26], [145.5, -21], [143, -16]]),
          land(GREEN, [[144.8, -40.8], [148.2, -41], [147, -43.6]]),
          land(SAND, [[-14, 18], [-6, 30], [12, 34], [32, 29], [38, 17], [14, 14]]),
          land(SAND, [[38, 30], [50, 28], [57, 20], [46, 14]]),
        ]),
        ...iceCaps, ...clouds({ dim: '#C6CEDB' }), ...vortex([['#D5E6F6', 0.75], ['#FFFFFF', 0.95], ['#CFE1F3', 1]], '#6E9FCC', { fill: '#8A96AC', stroke: '#4A566E' }),
      ],
      moons: [{
        r: 15.3, rx: 101, ratio: 0.34, tilt: -14, speed: 0.4, phase: -0.6, critter: 'moon',
        moods: {
          sleep: 'deep', yawn: 'deep', alert: 'startle', scared: 'startle', cold: 'startle', error: 'startle', dizzy: 'startle',
          excited: 'cheer', hype: 'cheer', love: 'cheer', angry: 'aside', confused: 'aside',
        },
        wakes: ['shield'],
      }],
    },
    jupiter: {
      ring: {
        inner: 65, outer: 76, layers: [[65, 68, '#B98A66', 0.4], [69, 76], [72, 72.7, '#8F5E3C', 0.5]], wall: 1, lip: 0.25,
        shadow: [4, 7, 64, 74], shade: '#7A4A34', top: ['#FBE6C8', '#EBC79C', '#D3A273', '#BE8A5C'], side: ['#BF9066', '#9A6A46', '#7A4E36'],
      },
      tilt: -11, ratio: 0.15, air: '#FFC08A', airDepth: 0.8, skin: '#FFF1DE', inner: ['#D98D76', '#E5A184'], contour: ['#B9825F', '#6E4340'],
      shade: [['#FFFDF6', 0.85], ['#FFF3DF', 0.36], ['#EFB285', 0.12], ['#BD7253', 0.42], ['#8A5560', 0.66], ['#AE7570', 0.6]],
      bands: [[64, 48, '#CF9468', 0.7], [38, 32, '#EDB27C', 0.75, [0.9, 5, 0.3]], [25, 9, '#D96F35', 0.88, [1.3, 4.2, -0.35]], [20, 15, '#F0A35F', 0.85, [1, 5.4, 0.45]], [-7, -21, '#CF6231', 0.88, [1.5, 4.6, 0.4]], [-33, -39, '#E59A62', 0.8, [1.1, 5.2, -0.3]], [-47, -70, '#B97558', 0.75]],
      marks: [
        ...[-150, -78, -6, 66, 138].map((x) => shape(x, 0, FESTOON, { fill: '#E09A66', opacity: 0.75, spin: 0.2 })),
        ...[-160, -120, -80, 40, 100, 150].map((x) => oval(x, -43, 6, 3.2, { fill: '#FFF7EA', opacity: 0.85, spin: 0.2 })),
        shape(-27, -14, sweep(15, 2.4, 1.5), { fill: '#F3B98A', opacity: 0.85, ...RED_SPOT }), shape(-34, -18.4, sweep(12, -1.8, 1.1), { fill: '#F3B98A', opacity: 0.7, ...RED_SPOT }),
        shape(0, -24, HOLLOW, { fill: '#FFEBD2', act: whirl, ...RED_SPOT }),
        oval(0, -24, 20, 11, { fill: '#D9573A', act: whirl, ...RED_SPOT }), oval(0.6, -24.6, 15.5, 8, { fill: '#C23F2B', opacity: 0.9, act: whirl, ...RED_SPOT }),
        oval(0, -24, 20, 11, { fill: '#F01F12', opacity: 0.6, act: whirl, heat: true, ...RED_SPOT }),
        ...[[17.6, 9.3, 0.3, 1.9, '#F2926C', 1.7], [17.2, 9, 3.5, 1.5, '#F2926C', 1.5], [11.6, 6, 1.7, 1.7, '#EE8560', 1.5], [11.2, 5.8, 4.9, 1.4, '#8F2A20', 1.3], [6.2, 3.2, 0.2, 2.6, '#F7A882', 1.4]].map(([w, h, from, long, stroke, width]) => arc(0, -24, w, h, from, long, { stroke, width, whirl: 0.9, act: whirl, ...RED_SPOT })),
      ],
      bolts: [[-32, 27, 0.95, 0], [32, -9, 0.8, -16], [-6, 42, 0.8, 6]],
      weather: { moods: { smug: { heat: 0.2 }, love: { heat: 0.4 }, excited: { heat: 0.25 }, hype: { heat: 0.5, bolt: 0.8 }, angry: { heat: 1, bolt: 1 } } },
      pair: true,
      moons: [
        { ...GALILEANS.io, r: 5.8, rx: 86, ratio: 0.3, tilt: -11, speed: 0.75, phase: 2.5 },
        { ...GALILEANS.europa, r: 5.2, rx: 104, ratio: 0.42, tilt: -18, speed: 0.45, phase: -0.6 },
      ],
    },
    saturn: {
      ringed: true,
      tilt: -26.7, ratio: 0.25, air: '#FFD78F', airDepth: 0.9, skin: '#FBE8CC', inner: ['#D98D76', '#E5A184'], contour: ['#B9825F', '#6E4340'],
      shade: [['#FFFDF6', 0.9], ['#FFF3DF', 0.42], ['#F0B98C', 0.16], ['#C67F62', 0.44], ['#93606A', 0.66], ['#B67E78', 0.6]],
      ring: {
        inner: 62, outer: 94, layers: [[62, 69.5, '#C08A5A', 0.45], [81.5, 85.3, '#7A4A2E', 0.3], [69, 82], [73.4, 74, '#B0764F', 0.4], [84.8, 94], [84.8, 94, '#A8704C', 0.22], [90.6, 91.2, '#5E3F3A', 0.4]], wall: 1.5, lip: 0.45,
        shadow: [4, 10, 66, 88], shade: '#7A4340', cast: [52, -17, 27], top: ['#FFF3DA', '#FBDFB2', '#E9BC86', '#D9A877'], side: ['#D9A871', '#B0764F', '#8E5A48'],
        ice: 24,
        hoop: {
          base: { tilt: 0, open: 0, size: 1, drop: 0, sway: 0.6, pace: 1.5, spin: 0.35, glint: 0.55, shake: 0 },
          moods: {
            calm: { spin: 0.2, glint: 0.4 }, thinking: { sway: 3, pace: 2.2, spin: 0.6 }, focused: { spin: 0.7, size: 0.98 }, smug: { open: 0.05, sway: 2, spin: 0.9, glint: 1 }, love: { sway: 3.4, pace: 2.6, glint: 1 },
            excited: { open: 0.04, sway: 6, pace: 5.4, spin: 1.6, glint: 1 }, hype: { open: 0.08, sway: 11, pace: 8.4, spin: 3, glint: 1 }, angry: { tilt: -13, open: 0.13, size: 1.03, sway: 1.6, pace: 9, spin: 5, glint: 0.9 },
            alert: { tilt: -4, open: 0.08, size: 1.05 }, confused: { tilt: 7, sway: 3, pace: 1.8 }, dizzy: { drop: 3, sway: 9, pace: 3.6, spin: -1.4 }, scared: { size: 0.9, open: -0.04, shake: 0.9, glint: 0.2 }, cold: { size: 0.91, shake: 0.7, glint: 0.8 },
            sleep: { tilt: 10, drop: 9, sway: 2.6, pace: 0.8, spin: 0.08, glint: 0.15 }, yawn: { tilt: 5, drop: 4, pace: 1, spin: 0.15 }, error: { tilt: 15, drop: 12, sway: 0.4, spin: 0, glint: 0 },
          },
        },
      },
      bands: [[62, 44, '#EBC8A2', 0.5], [34, 19, '#F0BE8A', 0.6], [8, 1, '#E2B48D', 0.42], [-10, -27, '#E9AE78', 0.62], [-40, -54, '#CFA08C', 0.5]],
      marks: [], pair: true,
      moons: [
        { ...CRONIANS.titan, r: 7.4, rx: 107, ratio: 0.4, tilt: -19, speed: 0.42, phase: -0.75 },
        { ...CRONIANS.enceladus, r: 4.9, rx: 104, ratio: 0.33, tilt: -34, speed: 0.78, phase: 2.45 },
      ],
    },
  };

  const cratered = (pit) => [[-37, -24, 11], [40, -14, 8], [-29, 41, 7.5], [13, -45, 6, true], [35, 38, 5, true], [-60, -2, 5, true]]
    .flatMap(([lon, lat, size, fine]) => crater(lon, lat, size, pit).map((mark) => ({ ...mark, fine })));
  root.CRITTERS = {
    moon: {
      ratio: 0, skin: '#EADFC8', inner: ['#DDA08F', '#E6B7A4'], contour: ['#C2AF92', '#4A4560'],
      shade: tones('#EBD9B8', '#A1969C', '#676280', '#A9A6BC'), marks: cratered({ rim: '#FFFBEF', hole: '#94877A', floor: '#CFC3AE' }),
    },
    bloodMoon: {
      ratio: 0, skin: '#D65B3C', inner: ['#8E2A2A', '#A83A32'], contour: ['#F0936A', '#4E1620'],
      shade: tones('#EE8C5C', '#9A3230', '#5C1D2C', '#A8483F'), marks: cratered({ rim: '#F08A62', hole: '#7E241F', floor: '#BC4630' }),
    },
    shadow: {
      ratio: 0, skin: '#231D33', inner: ['#3A3352', '#3A3352'], contour: ['#5B5280', '#0D0B14'],
      shade: [['#6A5F8E', 0.5], ['#4B4268', 0.35], ['#2D2740', 0.1], ['#15121F', 0.5], ['#0D0B14', 0.8], ['#3A3352', 0.5]], marks: cratered({ rim: '#352E4A', hole: '#17131F', floor: '#2A2439' }),
    },
    comet: {
      ratio: 0, skin: '#C6E6F7', inner: ['#E79FB0', '#EDB9C4'], contour: ['#9CCBE8', '#2B5A8E'],
      shade: tones('#BDE2F6', '#6BA6D2', '#3F74AA', '#8CC2E8'),
      marks: [[34, -30, 4.2], [48, -16, 3], [22, -44, 3], [-44, -26, 3.4], [-30, -42, 2.6]].map(([lon, lat, size]) => oval(lon, lat, size, size, { fill: '#FFFFFF', opacity: 0.85 })),
    },
  };
})(window);

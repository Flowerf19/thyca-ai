(function (root) {
  'use strict';

  const { clamp, n, put, spring, step } = root.Kit;
  const { markPath, markMarkup } = root.Globe;
  const SWAP = 0.09, STILL = 0.7, SUBSTEP = 1 / 120, TURN = { full: 0.008, plain: 0.03 };
  const SHADE_STOPS = [0, 0.28, 0.52, 0.72, 0.88, 1];

  const BLOWN = 13;
  function bodyPath(yaw, pitch, fold = 0) {
    const o = yaw * 4, w = fold * BLOWN, e = o + w * 0.55, t = o + w, l = 1 - Math.max(0, -yaw) * 0.12, r = 1 - Math.max(0, yaw) * 0.12, up = -61.5 + pitch * 2.5 + Math.abs(fold) * 3.5;
    const tl = -49 + (up + 49) * l, tr = -49 + (up + 49) * r;
    return `M ${n(-17 + o)} -49 C ${n(-9 + o)} -52.4 ${n(9 + o)} -52.4 ${n(17 + o)} -49` +
      ` C ${n(21 + o)} -47.3 ${n(26.5 + e)} ${n(tr - 0.5)} ${n(32.5 + t)} ${n(tr)}` +
      ` C ${n(37 + t)} ${n(tr + 0.5)} ${n(39.5 + o * 0.6 + w * 0.3)} -43 44 -35.5 C 51.5 -26 56 -13 56 1 C 56 28.5 30.5 50.5 0 50.5` +
      ` C -30.5 50.5 -56 28.5 -56 1 C -56 -13 -51.5 -26 -44 -35.5 C ${n(-39.5 + o * 0.6 + w * 0.3)} -43 ${n(-37 + e)} ${n(tl + 0.5)} ${n(-32.5 + t)} ${n(tl)}` +
      ` C ${n(-26.5 + t)} ${n(tl - 0.5)} ${n(-21 + o)} -47.3 ${n(-17 + o)} -49 Z`;
  }
  function earPath(side, yaw, fold = 0) {
    const at = (x, share = 0) => n(x * side + yaw * 4 + fold * BLOWN * share), drop = Math.abs(fold) * 3, top = n(-56 + drop), brow = n(-55 + drop);
    return `M ${at(38)} -39 C ${at(37, 0.35)} -49 ${at(35, 0.9)} ${top} ${at(32, 0.95)} ${top} C ${at(29, 0.9)} ${brow} ${at(26, 0.35)} -49 ${at(23)} -45 C ${at(28)} -45 ${at(34)} -43 ${at(38)} -39 Z`;
  }

  function moonMarkup({ r, rock, specks = [], cracks, haze, cap }, fill) {
    if (rock) return `<path d="${rock.body}" fill="${fill}"/>${rock.pits.map(([x, y, size]) => `<ellipse cx="${x}" cy="${y}" rx="${size}" ry="${n(size * 0.86)}" fill="#4A3835" fill-opacity=".6"/><ellipse cx="${n(x + size * 0.2)}" cy="${n(y + size * 0.24)}" rx="${n(size * 0.7)}" ry="${n(size * 0.58)}" fill="#C9B2A0" fill-opacity=".75"/>`).join('')}`;
    const at = (v) => n(v * r);
    const mist = haze ? haze.map(([size, color, alpha]) => `<circle r="${at(size)}" fill="${color}" fill-opacity="${alpha}"/>`).join('') : '';
    const edge = cap && Math.sqrt(1 - cap.level ** 2);
    const crown = cap ? `<path d="M ${at(-edge)} ${at(cap.level)} A ${r} ${r} 0 0 1 ${at(edge)} ${at(cap.level)} Q ${at(0.1)} ${at(cap.level + 0.5)} ${at(-edge)} ${at(cap.level)} Z" fill="${cap.color}" fill-opacity="${cap.alpha}"/>` : '';
    return `${mist}<circle r="${r}" fill="${fill}"/>${crown}${specks.map(([x, y, size, color, alpha]) => `<ellipse cx="${at(x)}" cy="${at(y)}" rx="${at(size)}" ry="${at(size * 0.85)}" fill="${color}" fill-opacity="${alpha}"/>`).join('')}` +
      (cracks ? `<path d="${cracks.lines.map((line) => line.map(([x, y], i) => `${['M', 'Q', ''][i]} ${at(x)} ${at(y)}`).join(' ')).join(' ')}" fill="none" stroke="${cracks.color}" stroke-width="${at(cracks.width || 0.11)}" stroke-linecap="round"/>` : '');
  }

  function gradients(id, { shade, contour, inner, glow, lean = 0 }) {
    const upright = `data-upright="1" gradientTransform="rotate(${-lean})"`;
    return `<radialGradient id="${id}-shade" gradientUnits="userSpaceOnUse" ${upright} cx="${glow ? -9 : -15}" cy="${glow ? -9 : -16}" r="${glow ? 74 : 80}" fx="${glow ? -18 : -24}" fy="${glow ? -22 : -29}">` +
      `${shade.map(([color, alpha], i) => `<stop offset="${SHADE_STOPS[i]}" stop-color="${color}" stop-opacity="${alpha}"/>`).join('')}</radialGradient>` +
      `<linearGradient id="${id}-edge" gradientUnits="userSpaceOnUse" ${upright} x1="-38" y1="-44" x2="38" y2="40"><stop offset=".15" stop-color="${contour[0]}" stop-opacity=".25"/><stop offset="1" stop-color="${contour[1]}" stop-opacity=".75"/></linearGradient>` +
      `<linearGradient id="${id}-ear" x1="0" y1="0" x2="0" y2="1"><stop offset=".1" stop-color="${inner[0]}"/><stop offset=".5" stop-color="${inner[1]}" stop-opacity=".8"/><stop offset="1" stop-color="${inner[1]}" stop-opacity="0"/></linearGradient>`;
  }

  function fitFace(parts, { bold = 1, spread = 1, drop = 0, plain = false } = {}) {
    return parts.filter((part) => !plain || !part.fine).map(({ x, y, svg, eye }) => ({ x: x * spread, y: y + drop, svg, eye: Boolean(eye), bold }));
  }
  function placeFeature({ x, y, eye, bold }, { yaw = 0, pitch = 0, lid = 1, swap = 1, swell = 1 }) {
    const rest = Math.asin(x / 54), a = rest + yaw * 0.2;
    const wide = clamp(Math.cos(a) / Math.cos(rest), 0.6, 1.15) * (eye ? swell : 1), tall = eye ? lid * swell : 0.55 + swap * 0.45;
    return `translate(${n(54 * Math.sin(a) + (eye ? yaw * 1.2 : 0))} ${n(y + pitch * (eye ? 6.2 : 5))}) scale(${n(wide * bold)} ${n(tall * bold)})`;
  }
  function createFace(el, fit) {
    let features = [];
    const face = {
      mood: null, next: null, since: 0, swapAt: 0,
      wear(mood, time) {
        features = fitFace(mood.face, fit);
        el.innerHTML = features.map(({ svg }) => `<g>${svg}</g>`).join('');
        features.forEach((feature, i) => { feature.el = el.children[i]; });
        Object.assign(face, { mood, next: null, since: time });
      },
      express(name, time) { Object.assign(face, { next: name, swapAt: time }); },
      due: (time) => face.next !== null && time - face.swapAt > SWAP,
      opening: (time) => clamp(face.next ? 1 - (time - face.swapAt) / SWAP : (time - face.since) / SWAP, 0.08, 1),
      draw(pose) { features.forEach((feature) => put(feature.el, 'transform', placeFeature(feature, pose))); },
    };
    return face;
  }

  function portrait(look, { id, line = 1.6, time = 0, face = '', plain = false, ...pose }) {
    const { yaw = 0, pitch = 0 } = pose, outline = bodyPath(yaw, pitch), u = (name) => `url(#${id}-${name})`;
    const marks = look.marks.filter((mark) => !plain || !mark.fine);
    return `<defs>${gradients(id, look)}<clipPath id="${id}-body"><path data-cat="outline" d="${outline}"/></clipPath></defs><path data-cat="outline" d="${outline}" fill="${look.skin}"/>` +
      `<g data-cat="marks" clip-path="${u('body')}">${marks.map((mark) => markMarkup(mark, markPath(mark, time, yaw, look.ratio))).join('')}</g>` +
      [-1, 1].map((side) => `<path data-cat="ear" d="${earPath(side, yaw)}" fill="${u('ear')}" fill-opacity="${side < 0 ? 0.72 : 0.85}"/>`).join('') +
      `<path data-cat="outline" d="${outline}" fill="${u('shade')}"/><path data-cat="outline" d="${outline}" fill="none" stroke="${u('edge')}" stroke-width="${n(line)}"/><g data-cat="face">${face}</g>`;
  }
  const still = (look, mood, { fit, ...options }) => portrait(look, {
    ...options, plain: Boolean(fit && fit.plain),
    face: fitFace(mood.face, fit).map((feature) => `<g transform="${placeFeature(feature, options)}">${feature.svg}</g>`).join(''),
  });

  function createCritter(el, look, { id, moods, mood, line, fit, reach = 1 }) {
    const plain = Boolean(fit && fit.plain);
    el.innerHTML = portrait(look, { id, line, plain });
    const all = (name) => [...el.querySelectorAll(`[data-cat=${name}]`)];
    const outlines = all('outline'), ears = all('ear'), pits = [...all('marks')[0].children], marks = look.marks.filter((mark) => !plain || !mark.fine);
    const face = createFace(all('face')[0], fit), aim = { yaw: 0, pitch: 0 };
    const yaw = spring(0, 70, 13), pitch = spring(0, 70, 13), lean = spring(0, 85, 11);
    let worn = mood, pose = {}, turned = null;
    face.wear(moods[mood], 0);
    function settle(time) {
      if (face.due(time)) { worn = face.next; face.wear(moods[worn], time); }
      pose = face.mood.motion(time - face.since);
      yaw.target = aim.yaw + (pose.yaw || 0);
      pitch.target = aim.pitch + (pose.pitch || 0);
      lean.target = pose.lean || 0;
    }
    return {
      express(name, time) { if (name !== (face.next || worn)) face.express(name, time); },
      aim(x, y) { aim.yaw = x; aim.pitch = y; },
      advance(time, dt) {
        settle(time);
        for (let left = dt; left > 1e-6; left -= SUBSTEP) [yaw, pitch, lean].forEach((s) => step(s, Math.min(left, SUBSTEP)));
      },
      rest(time) {
        if (face.next) { worn = face.next; face.wear(moods[worn], time); }
        face.since = time - STILL;
        settle(time);
        [yaw, pitch, lean].forEach((s) => { s.value = s.target; s.v = 0; });
      },
      draw(time, x, y, size) {
        const swap = face.opening(time), tall = clamp(pose.sy || 1, 0.8, 1.2), hop = size * reach;
        put(el, 'transform', `translate(${n(x + (pose.x || 0) * hop)} ${n(y - (pose.y || 0) * hop)}) rotate(${n(lean.value)}) scale(${n(size / tall * 100) / 100} ${n(size * tall * 100) / 100})`);
        if (!turned || Math.abs(yaw.value - turned.yaw) + Math.abs(pitch.value - turned.pitch) > (plain ? TURN.plain : TURN.full)) {
          turned = { yaw: yaw.value, pitch: pitch.value };
          const outline = bodyPath(turned.yaw, turned.pitch);
          outlines.forEach((path) => put(path, 'd', outline));
          ears.forEach((path, i) => put(path, 'd', earPath(i ? 1 : -1, turned.yaw)));
          marks.forEach((mark, i) => put(pits[i], 'd', markPath(mark, 0, turned.yaw, look.ratio)));
        }
        face.draw({ yaw: yaw.value, pitch: pitch.value, lid: swap, swap, swell: pose.eye || 1 });
      },
    };
  }

  root.CatBody = { STILL, SUBSTEP, bodyPath, earPath, moonMarkup, gradients, createFace, createCritter, still };
})(window);

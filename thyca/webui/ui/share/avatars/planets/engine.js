(function (root) {
  'use strict';

  const { EXPRESSIONS, EFFECTS, CRITTERS, CatBody, Weather, Wind } = root;
  const { NS, RAD, clamp, n, ease, put, show, spring, step, mix, read, Motion } = root.Kit;
  const { markPath, markMarkup, bandPath, ripplePath } = root.Globe;
  const { STILL, SUBSTEP, bodyPath, earPath, moonMarkup, gradients, createFace, createCritter } = CatBody;
  const { Ring, Corona, Heart } = root.Features;

  const CX = 120, CY = 116, FLOOR = 184;
  const SETTLE = 1.2, LONGEST = 0.08;
  const CALM_FRAME = { normal: 0.03, slow: 0.06 }, SLOW_FRAME = 0.023, RETRY = 10;
  const SURFACE = { hero: { normal: 0.03, slow: 0.03 }, compact: { normal: 0.06, slow: 0.11 } };
  const BODY = 56, PAL = { turn: 0.9, reach: 1.5, line: 0.75, hero: { bold: 1.25, spread: 1.1, drop: 1 }, compact: { bold: 1.7, spread: 1.4, drop: 5, plain: true } };
  const CHEST = 26, JUMP = { crouch: 0.19, air: 0.46, high: 40, low: 10, total: 1.15 };
  const LEVEL = { turn: 0, x: 0, y: 0 }, AS_IS = {}, TURN = { depth: 0.5, glance: { most: 1, pull: 0 }, stare: { most: 1.7, pull: 0.55 } };
  const active = new Set();
  let serial = 0, frame = 0, last = 0, average = 1 / 60, calmFrame = CALM_FRAME.normal, slowUntil = 0;

  const surfaceOf = (planet, hero, light) => planet.marks.filter((mark) => (hero || !mark.fine) && Boolean(mark.light) === light);
  const inkAt = (night) => `--planet-ink:${mix('#2B1D1B', '#FFEFCF', ease((night - 0.4) / 0.25))}`;
  const COVER = 'x="-72" y="-72" width="144" height="144"';

  function markup(id, { hero, mini, podium, floor }, planet) {
    const u = (name) => `url(#${id}-${name})`;
    const { ring, air, corona, wind } = planet, soft = hero ? `filter="${u('soft')}"` : '', indoors = Boolean(wind && wind.inside);
    const moons = hero ? planet.moons : planet.moons.slice(0, planet.pair ? 2 : 1), line = hero ? 1 : mini ? 2.6 : 1.6;
    const upright = `data-upright="1" gradientTransform="rotate(${-(planet.lean || 0)})"`, dusk = corona ? '#E88A2A' : 'var(--planet-shadow,#543A2E)';
    const halo = (width, alpha) => (air ? `<path data-air="1" data-outline="1" fill="none" stroke="${u('air')}" stroke-width="${n(width * (planet.airDepth || 1))}" stroke-opacity="${hero ? alpha : alpha * 0.55}" stroke-linejoin="round" ${soft}/>` : '');
    const outer = halo(hero ? 9 : 5, 0.95);
    return `<defs>
${gradients(id, planet)}${Ring.defs(id, planet)}${Corona.defs(id, planet)}${Weather.defs(id, planet)}
${air ? `<linearGradient id="${id}-air" gradientUnits="userSpaceOnUse" ${upright} x1="-42" y1="-46" x2="42" y2="44"><stop data-sky="1" offset="0" stop-color="${air}"/><stop data-sky="1" offset=".6" stop-color="${air}" stop-opacity=".7"/><stop data-sky="1" offset="1" stop-color="${air}" stop-opacity=".3"/></linearGradient>` : ''}
${floor ? `<radialGradient id="${id}-floor"><stop offset="0" stop-color="${dusk}" stop-opacity=".5"/><stop offset=".5" stop-color="${dusk}" stop-opacity=".2"/><stop offset="1" stop-color="${dusk}" stop-opacity="0"/></radialGradient>` : ''}
${moons.map((m, i) => (m.critter ? '' : `<radialGradient id="${id}-moon${i}" cx=".38" cy=".36" r=".72" fx=".3" fy=".26"><stop offset="0" stop-color="${m.light}"/><stop offset=".45" stop-color="${m.mid}"/><stop offset="1" stop-color="${m.dark}"/></radialGradient>`)).join('')}
${podium ? `<linearGradient id="${id}-side"><stop offset="0" stop-color="var(--podium-a,#EFE3CD)"/><stop offset=".35" stop-color="var(--podium-b,#E6D6BB)"/><stop offset="1" stop-color="var(--podium-c,#BFA486)"/></linearGradient><linearGradient id="${id}-top" x1="0" y1="0" x2="1" y2=".3"><stop offset="0" stop-color="var(--podium-top-a,#FFFBF1)"/><stop offset="1" stop-color="var(--podium-top-b,#EBDDC5)"/></linearGradient>` : ''}
${hero ? `<filter id="${id}-soft" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="2.6"/></filter>` : ''}
${indoors ? `<radialGradient id="${id}-murk" gradientUnits="userSpaceOnUse" cx="-20" cy="-22" r="84"><stop offset="0" stop-color="#F3C594"/><stop offset=".5" stop-color="#DB9560"/><stop offset="1" stop-color="#8A4229"/></radialGradient>` : ''}
<clipPath id="${id}-body"><path data-outline="1"/></clipPath>
</defs>
${podium ? `<g><path d="M 28 186 L 28 201 A 92 17 0 0 0 212 201 L 212 186 Z" fill="${u('side')}"/><ellipse cx="120" cy="186" rx="92" ry="17" fill="${u('top')}"/></g>` : ''}
${floor ? `<ellipse data-part="floorWide" rx="82" ry="12" fill="${u('floor')}"/><ellipse data-part="floorCore" rx="42" ry="6.5" fill="${u('floor')}"/>` : ''}
<g data-part="moonBack"></g>${ring ? `<g data-part="airWrap">${outer}</g>` : ''}${Ring.back(id, planet, hero)}${Corona.back(id, planet)}<g data-part="fxBack"></g><g data-part="windBack"></g>
<g data-part="body">${ring ? '' : outer}<path data-outline="1" fill="${planet.skin}"/>
<g clip-path="${u('body')}"><g data-part="bands">${planet.bands.map((b) => `<path fill="${b[2]}" fill-opacity="${b[3]}"/>`).join('')}</g><g data-part="marks">${surfaceOf(planet, hero, false).map((mark) => markMarkup(mark)).join('')}</g>
<path data-part="earL" fill="${u('ear')}" fill-opacity=".72"/><path data-part="earR" fill="${u('ear')}" fill-opacity=".85"/>
<rect ${COVER} fill="${u('shade')}"/>${Weather.veils(id, planet)}<g data-part="lights">${surfaceOf(planet, hero, true).map((mark) => markMarkup(mark)).join('')}</g><rect data-tint="1" ${COVER}/>${halo(hero ? 8 : 5, 0.75)}${Ring.shade(planet, hero, soft)}</g>
<path data-outline="1" fill="none" stroke="${u('edge')}" stroke-width="${line}"/>${Weather.bolts(planet)}<g data-part="coat"></g><g data-part="face"></g><g data-part="fxBody"></g>${indoors ? `<g clip-path="${u('body')}"><g data-part="windInside"></g></g>` : ''}</g>
${Ring.front(id, planet, hero)}<g data-part="windFront"></g><g data-part="fxFront"></g><g data-part="moonFront"></g><g data-part="badge"></g>
${moons.map((m, i) => `<g data-moon="${i}">${m.critter ? '' : moonMarkup(m, u('moon' + i))}</g>`).join('')}`;
  }

  function mount(element, options) {
    const hero = options.variant === 'hero', mini = options.variant === 'mini', podium = Boolean(options.podium), floor = podium || Boolean(options.floor);
    const form = root.PLANETS[options.planet];
    if (!form) throw new Error(`Unknown planet: ${options.planet}`);
    const planet = { ...form, ring: (options.ring ?? Boolean(form.ringed)) ? form.ring : null, moons: options.moons === false ? [] : form.moons };
    const baseY = CY - (planet.lift || 0), upright = planet.lean || 0;
    const id = `planet25d-${++serial}`;
    const svg = document.createElementNS(NS, 'svg');
    const view = mini ? { x: 52, y: 46, width: 136, height: 124 } : { x: 0, y: 0, width: 240, height: podium ? 222 : floor ? 204 : 176 };
    svg.setAttribute('viewBox', Object.values(view).join(' '));
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('class', 'planet25d');
    svg.innerHTML = markup(id, { hero, mini, podium, floor }, planet);
    element.append(svg);

    const part = {}, pick = (name) => [...svg.querySelectorAll(`[data-${name}]`)];
    pick('part').forEach((el) => { part[el.dataset.part] = el; });
    const bands = [...part.bands.children], outlines = pick('outline'), airs = pick('air').map((el) => ({ el, width: Number(el.getAttribute('stroke-width')) }));
    const surface = [[part.marks, false], [part.lights, true]].flatMap(([group, light]) => surfaceOf(planet, hero, light).map((mark, i) => ({ mark, el: group.children[i] })));
    const moons = pick('moon'), uprights = pick('upright'), tints = pick('tint');

    const weather = planet.weather && Weather.create(planet, svg), ring = planet.ring && Ring.create(planet, svg, part, hero);
    const corona = planet.corona && Corona.create(planet, svg, part, hero), heart = planet.heart && Heart.create(planet);
    const layers = [weather, ring, corona, heart].filter(Boolean), swells = [weather, heart].filter(Boolean);
    const outside = Wind.around({ back: part.windBack, front: part.windFront, plain: !hero });
    const inside = planet.wind && planet.wind.inside ? Wind.around({ back: part.windBack, front: part.windInside, plain: !hero, inside: true, murk: `url(#${id}-murk)` }) : null;

    const yaw = spring(0, 70, 13), pitch = spring(0, 70, 13);
    const height = spring(0, 230, 13), squash = spring(1, 330, 17);
    const [satellite] = planet.moons, pal = satellite && satellite.critter && createCritter(moons[0], CRITTERS[satellite.critter], {
      id: `${id}-pal`, moods: EXPRESSIONS.MOON, mood: 'doze', reach: PAL.reach, line: (hero ? PAL.line : PAL.line * 1.6) * BODY / satellite.r, fit: hero ? PAL.hero : PAL.compact,
    });
    const ringY = spring(0, 190, 11), ringTilt = spring(0, 90, 7), moonY = pal ? spring(0, 190, 16) : spring(0, 75, 9);
    const lean = spring(0, 85, 11), slide = spring(0, 60, 8), leap = mini ? JUMP.low : JUMP.high;
    const blush = planet.blush ? `--planet-blush:${planet.blush};` : '', pace = SURFACE[hero ? 'hero' : 'compact'], face = createFace(part.face);
    let home = toward(0, 0, TURN.glance), gaze = home;
    let time = (serial % 5) * 0.4, jumpAt = -1, launched = false, landed = false, nextBlink = time + 2, visible = true, held = false;
    let roll = null, rollAt = 0, rollFrom = LEVEL, turned = LEVEL, thrown = 0, lit = 0;
    let feeling = EXPRESSIONS.resolve(options.expression || 'happy'), pose = {}, badges = [];
    let surfaceAt = -1, surfaceYaw = 0, surfaceRatio = 0, clock = -serial % 2 * CALM_FRAME.normal / 2, urgent = true;
    let worn = null, want = null, wornAt = 0, gain = 0, sprites = [], hushed = false;

    function wear(name) {
      const mood = EXPRESSIONS.LIST[name];
      layers.forEach((layer) => layer.wear(name));
      if (planet.roll) {
        rollFrom = { ...turned, turn: turned.turn - Math.round(turned.turn / 360) * 360 };
        roll = planet.roll[name];
        rollAt = time;
      }
      face.wear(mood, time);
      part.badge.innerHTML = mood.badge && !hushed && !mini ? mood.badge.items.slice(0, hero ? undefined : mood.badge.compact).map((item) => `<g>${item}</g>`).join('') : '';
      badges = [...part.badge.children];
    }

    function dress() {
      worn = want;
      wornAt = time;
      const { items, ride, coat } = worn ? worn.effect : { items: [] }, holder = ride ? part.fxBody : part.fxFront;
      [part.fxBack, part.fxFront, part.fxBody].forEach((el) => el.replaceChildren());
      holder.innerHTML = items.map((item) => `<g>${item}</g>`).join('');
      sprites = [...holder.children];
      part.coat.innerHTML = coat || '';
      tints.forEach((el) => (worn && worn.effect.tint ? put(el, 'fill', worn.effect.tint.color) : show(el, 0)));
    }

    function stir() {
      const { wind } = planet, gust = want && want.effect.wind, own = gust && wind && gust.kind === wind.kind ? gust.state : wind && read(wind, feeling);
      if (inside) inside.aim(own, wind.kind);
      if (gust && !(inside && own === gust.state)) outside.aim(gust.state, gust.kind);
      else outside.aim(inside ? null : own, wind && wind.kind);
    }

    function react() {
      stir();
      if (pal) pal.express(want && satellite.wakes.includes(want.name) ? 'startle' : satellite.moods[feeling] || 'doze', time);
    }

    function rolling() {
      const age = time - rollAt, { turn, x, y } = roll ? roll(age) : LEVEL, left = Math.exp(-age * 5);
      return { turn: turn + rollFrom.turn * left, x: x + rollFrom.x * left, y: y + rollFrom.y * left };
    }

    function settle(age) {
      const { mood } = face;
      pose = mood.motion(age);
      const heed = mood.track && Math.max(mood.track, gaze.pull);
      yaw.target = clamp(gaze.x * heed + (pose.yaw || 0), -gaze.most, gaze.most);
      pitch.target = clamp(gaze.y * heed + (pose.pitch || 0), -gaze.most, gaze.most);
      lean.target = pose.lean || 0;
    }

    function advance(dt) {
      if (face.due(time)) {
        const { next } = face;
        wear(next);
        if (EXPRESSIONS.LIST[next].jump) jump();
      }
      settle(time - face.since);
      gain = clamp(gain + (worn === want ? dt : -dt) * 9, 0, 1);
      if (worn !== want && gain === 0) dress();
      if (planet.roll) turned = rolling();
      layers.forEach((layer) => layer.advance(dt));
      const count = Math.max(1, Math.ceil(dt / SUBSTEP - 0.01));
      for (let i = 0; i < count; i++) move(dt / count);
      if (pal && orbiting()) pal.advance(time, dt);
      outside.advance(dt);
      if (inside) inside.advance(dt);
      if (time > nextBlink + 0.17) nextBlink = time + 2.2 + Math.random() * 3.4;
    }

    function move(dt) {
      time += dt;
      if (jumpAt >= 0) {
        const t = time - jumpAt, air = t - JUMP.crouch;
        if (air < 0) squash.target = 0.8;
        else if (air < JUMP.air) {
          if (!launched) { launched = true; squash.v = 3.4; }
          const p = air / JUMP.air;
          height.value = 4 * leap * p * (1 - p);
          height.v = 4 * leap * (1 - 2 * p) / JUMP.air;
          squash.target = 1 + 0.13 * Math.abs(1 - 2 * p);
        } else if (!landed) {
          landed = true;
          height.value = 0; height.v = -120;
          squash.target = 1; squash.v = -4.6;
          ringTilt.v += 34;
        }
        if (t > JUMP.total) { jumpAt = -1; launched = landed = false; }
      }
      if (!launched || landed) step(height, dt);
      ringY.target = moonY.target = height.value;
      ringTilt.target = yaw.value * -3;
      [yaw, pitch, squash, ringY, ringTilt, moonY, lean, slide].forEach((s) => step(s, dt));
    }

    function drawSurface(y, ratio) {
      const pause = calmFrame === CALM_FRAME.slow ? pace.slow : pace.normal;
      if (time - surfaceAt <= pause && time >= surfaceAt && Math.abs(y - surfaceYaw) <= 0.02 && Math.abs(ratio - surfaceRatio) <= 0.002) return;
      surfaceAt = time; surfaceYaw = y; surfaceRatio = ratio;
      const lending = worn && worn.effect.lend, live = { time, weather, heart, given: lending ? gain : 0, lent: lending ? worn.effect.lend(time - wornAt) * gain : 0 };
      bands.forEach((el, i) => { if (planet.bands[i][4]) put(el, 'd', ripplePath(planet.bands[i], ratio, time)); });
      surface.forEach(({ mark, el }) => {
        const { move: moved, when = time, stretch, alpha, color, hidden } = mark.act ? mark.act(mark, live) : AS_IS;
        put(el, 'd', hidden ? '' : markPath(moved ? { ...mark, ...moved } : mark, when, y, ratio, !hero, stretch));
        if (alpha !== undefined) put(el, mark.open ? 'stroke-opacity' : 'fill-opacity', n(alpha));
        if (color) put(el, mark.open ? 'stroke' : 'fill', color);
      });
    }

    function drawBadges(swap, lift) {
      const { mood } = face, size = hero ? 1 : 1.3, shown = worn && worn.effect.items.length && !worn.effect.badge ? 1 - gain : 1;
      badges.forEach((el, i) => {
        const [bx, by, grown, alpha, turn] = mood.badge.place(time - face.since, i);
        put(el, 'transform', `translate(${n(CX + bx)} ${n(baseY + by - lift)}) rotate(${n(turn || 0)}) scale(${n(Math.max(0, grown * size))})`);
        show(el, alpha * shown * (face.next ? swap : 1));
      });
    }

    function drawEffect(x, y) {
      if (!worn) return;
      const { effect, side } = worn, age = time - wornAt;
      if (effect.tint) tints.forEach((el) => show(el, clamp(effect.tint.alpha(age), 0, 1) * gain));
      show(part.coat, gain);
      sprites.forEach((el, i) => {
        const [ex, ey, size, alpha, turn, depth, flip] = effect.place(age, i, side);
        const holder = effect.ride ? part.fxBody : depth < 0 ? part.fxBack : part.fxFront, scale = Math.max(0, size);
        if (el.parentNode !== holder) holder.append(el);
        put(el, 'transform', `translate(${effect.ride ? `${n(ex)} ${n(ey)}` : `${n(x + ex)} ${n(y + ey)}`}) rotate(${n(turn || 0)}) scale(${n(scale * (flip || 1))} ${n(scale)})`);
        show(el, clamp(alpha, 0, 1) * gain);
      });
    }

    const orbiting = () => !mini || Boolean(worn && worn.effect.moonGrow);
    function drawMoons(hover) {
      if (!orbiting()) { moons.forEach((el) => show(el, 0)); return; }
      const grown = (worn && worn.effect.moonGrow || 0) * gain;
      moons.forEach((el, i) => {
        const m = planet.moons[i], a = m.phase + time * m.speed, r = m.tilt * RAD;
        const lx = m.rx * Math.cos(a), ly = m.rx * m.ratio * Math.sin(a), holder = Math.sin(a) > 0 ? part.moonFront : part.moonBack;
        if (el.parentNode !== holder) holder.append(el);
        const mx = CX + lx * Math.cos(r) - ly * Math.sin(r);
        const my = baseY - clamp(moonY.value, -8, 46) - hover * 0.4 + lx * Math.sin(r) + ly * Math.cos(r);
        const size = (1 + Math.sin(a) * 0.13) * (1 + grown / m.r);
        if (pal && !i) {
          pal.aim(-Math.cos(a) * PAL.turn, 0);
          pal.draw(time, mx, my, size * m.r / BODY);
        } else put(el, 'transform', `translate(${n(mx)} ${n(my)}) scale(${n(size)})`);
        show(el, worn && i < worn.effect.hideMoons ? 1 - gain : mini ? gain : 1);
      });
    }

    function drawFloor(lift, sx) {
      if (!floor) return;
      const high = clamp(lift / JUMP.high, -0.25, 1);
      put(part.floorWide, 'transform', `translate(${n(CX + 9 + high * 5)} ${FLOOR}) scale(${n((1 - high * 0.3) * sx)} ${n(1 - high * 0.25)})`);
      put(part.floorWide, 'opacity', n(1 - high * 0.5));
      put(part.floorCore, 'transform', `translate(${n(CX + 5 + high * 5)} ${FLOOR}) scale(${n((1 - high * 0.35) * sx)} 1)`);
      put(part.floorCore, 'opacity', n(clamp(1 - high * 1.1, 0, 1)));
    }

    function draw() {
      const y = yaw.value, p = pitch.value, now = weather ? weather.now : AS_IS;
      const hover = Math.sin(time * 1.5) * 1.6, breathe = 1 + Math.sin(time * 1.5 + 0.8) * 0.009;
      const sy = clamp(squash.value * breathe * (pose.sy || 1), 0.7, 1.22), sx = 1 / sy, whole = now.whole || 1;
      const swing = turned.turn + thrown, leaning = upright + swing;
      const lift = height.value + hover + (pose.y || 0) + turned.y, x = CX + (pose.x || 0) + slide.value + turned.x, top = baseY - lift;
      const ratio = planet.ratio + p * 0.055, tilt = planet.tilt + lean.value * 0.35 + ringTilt.value + Math.sin(time * 1.5 - 0.9) * 0.7, lag = clamp(ringY.value - height.value, -9, 8);
      const fold = (now.fold || 0) * (1 + 0.16 * Math.sin(time * 21)), outline = bodyPath(y, p, fold);
      const stance = `translate(${n(x)} ${n(top + 50.5)}) scale(${n(sx * whole * 100) / 100} ${n(sy * whole * 100) / 100}) translate(0 -50.5) rotate(${n(leaning + lean.value)})`;
      if (swing !== lit) {
        lit = swing;
        uprights.forEach((el) => put(el, 'gradientTransform', `rotate(${n(-leaning)})`));
      }
      outlines.forEach((el) => put(el, 'd', outline));
      put(part.body, 'transform', stance);
      if (ring) put(part.airWrap, 'transform', stance);
      put(part.earL, 'd', earPath(-1, y, fold));
      put(part.earR, 'd', earPath(1, y, fold));
      [part.bands, part.marks, part.lights].forEach((el) => put(el, 'transform', `rotate(${n(tilt - upright)})`));
      bands.forEach((el, i) => { if (!planet.bands[i][4]) put(el, 'd', bandPath(planet.bands[i][0], planet.bands[i][1], ratio)); });
      drawSurface(y, ratio);

      if (weather) weather.draw(time, Motion.still);
      if (corona) corona.draw({ time, x, y: top, sx, sy });
      if (ring) ring.draw({ time, x, y: top, lean: leaning, ratio, tilt: tilt + swing, lag, gleam: worn && worn.effect.gleam ? gain : 0, since: time - wornAt });
      put(part.face, 'style', blush + inkAt(Math.max(now.night || 0, worn && worn.effect.night ? gain : 0)));
      const bare = worn && worn.effect.strip ? n(1 - gain) : 1, swell = swells.reduce((size, layer) => size * layer.swell(), 1);
      airs.forEach(({ el, width }) => { put(el, 'stroke-width', n(width * swell)); put(el, 'opacity', bare); });

      const crouch = jumpAt >= 0 && !launched ? 0.45 : 1, swap = face.opening(time);
      const blink = face.mood.blink && time > nextBlink ? Math.max(0.08, Math.abs(1 - (time - nextBlink) / 0.085)) : 1;
      face.draw({ yaw: y, pitch: p, lid: Math.min(blink, crouch, swap), swap, swell: pose.eye || 1 });
      drawBadges(swap, Math.max(0, lift));
      drawEffect(x, top);
      outside.draw(time, x, top - lag);
      if (inside) inside.draw(time, 0, 0);
      drawMoons(hover);
      drawFloor(lift, sx * whole);
    }

    const lively = () => urgent || jumpAt >= 0 || face.next !== null || worn !== want || sprites.length > 0 || time - face.since < SETTLE || time > nextBlink ||
      (hero && (Math.abs(yaw.v) + Math.abs(pitch.v) > 0.4 || Math.abs(lean.v) > 12)) || Math.abs(slide.v) + Math.abs(height.v) > 6 || Math.abs(squash.v) > 0.1;
    const instance = {
      get running() { return visible && !held && !Motion.still; },
      tick(dt) {
        clock += dt;
        if (clock < calmFrame && !lively()) return;
        const passed = Math.min(Math.max(clock, 0), LONGEST);
        clock = 0;
        urgent = false;
        advance(passed);
        draw();
      },
    };

    function rest() {
      [yaw, pitch, height, ringY, ringTilt, moonY, slide].forEach((s) => { s.value = s.target = s.v = 0; });
      gaze = home;
      squash.value = squash.target = 1; squash.v = 0;
      jumpAt = -1; launched = landed = false;
      if (face.next) wear(face.next);
      [...layers, outside, inside].forEach((layer) => layer && layer.rest());
      turned = rollFrom = LEVEL;
      roll = null;
      time = face.since + STILL; nextBlink = time + 2;
      settle(STILL);
      if (worn !== want) dress();
      wornAt = time - (worn && worn.effect.still || STILL);
      gain = 1;
      [yaw, pitch, lean].forEach((s) => { s.value = s.target; s.v = 0; });
      if (pal) pal.rest(time);
      draw();
    }
    function jump() {
      if (jumpAt >= 0 || !instance.running) return;
      jumpAt = time;
      urgent = true;
    }
    function express(name, hush = false) {
      feeling = EXPRESSIONS.resolve(name);
      hushed = hush;
      react();
      if (!instance.running) { wear(feeling); rest(); return; }
      face.express(feeling, time);
    }
    function affect(name, side) {
      if (name && !Object.hasOwn(EFFECTS.LIST, name)) throw new Error(`Unknown effect: ${name}`);
      want = name ? { name, effect: EFFECTS.LIST[name], side: side < 0 ? -1 : 1 } : null;
      react();
      if (!instance.running) rest();
    }
    function shove(speed, turn) {
      if (!instance.running) return;
      urgent = true;
      slide.v += speed;
      lean.v += turn || 0;
    }
    function spin(angle) {
      if (angle === thrown) return;
      thrown = angle;
      urgent = true;
    }
    function hold(value) {
      if (held === value) return;
      held = value;
      if (held) rest(); else wake();
    }
    function toward(x, y, { most, pull }) {
      const a = upright * RAD, across = clamp(x, -1, 1) * most, down = clamp(y, -1, 1) * most;
      return { x: across * Math.cos(a) + down * Math.sin(a), y: down * Math.cos(a) - across * Math.sin(a), most, pull };
    }
    function look(x, y) { if (!Motion.still) gaze = toward(x, y, TURN.glance); }
    function attend(x, y) {
      const far = Math.hypot(x, y, TURN.depth);
      home = gaze = toward(x / far, y / far, TURN.stare);
      if (!instance.running) rest();
    }
    function onPointer(event) {
      if (event.pointerType === 'touch') return;
      const box = svg.getBoundingClientRect();
      look((event.clientX - box.left - box.width / 2) / 300, (event.clientY - box.top - box.height / 2) / 260);
    }
    const onLeave = () => look(0, 0);
    const onMotion = () => { if (Motion.still) rest(); wake(); };

    element.addEventListener('click', jump);
    if (hero) {
      document.addEventListener('pointermove', onPointer, { passive: true });
      document.documentElement.addEventListener('pointerleave', onLeave);
    }
    const unwatch = Motion.watch(onMotion);
    const observer = new IntersectionObserver((entries) => {
      visible = entries[entries.length - 1].isIntersecting;
      wake();
    });
    observer.observe(svg);
    active.add(instance);
    wear(feeling);
    react();
    dress();
    if (Motion.still) rest(); else { settle(0); draw(); }
    wake();

    return {
      jump,
      look,
      attend,
      express,
      affect,
      shove,
      spin,
      hold,
      view,
      center: { x: CX, y: baseY },
      chest: [-Math.sin(upright * RAD) * CHEST, Math.cos(upright * RAD) * CHEST],
      get lift() { return Math.max(0, height.value); },
      destroy() {
        active.delete(instance);
        observer.disconnect();
        element.removeEventListener('click', jump);
        document.removeEventListener('pointermove', onPointer);
        document.documentElement.removeEventListener('pointerleave', onLeave);
        unwatch();
        svg.remove();
      },
    };
  }

  function anyRunning() {
    return !document.hidden && [...active].some((item) => item.running);
  }
  function wake() {
    if (frame || !anyRunning()) return;
    last = 0;
    average = 1 / 60;
    frame = root.requestAnimationFrame(tick);
  }
  function measure(now, dt) {
    average += (dt - average) * 0.08;
    if (average > SLOW_FRAME) slowUntil = now + RETRY * 1000;
    calmFrame = now < slowUntil ? CALM_FRAME.slow : CALM_FRAME.normal;
  }
  function tick(now) {
    frame = 0;
    const dt = last ? Math.min((now - last) / 1000, LONGEST) : 1 / 60;
    if (last) measure(now, dt);
    last = now;
    active.forEach((item) => {
      if (item.running) item.tick(dt);
    });
    if (anyRunning()) frame = root.requestAnimationFrame(tick);
  }
  document.addEventListener('visibilitychange', wake);

  function join(instance) {
    active.add(instance);
    wake();
    return { wake, leave: () => active.delete(instance) };
  }

  root.Planet25D = { mount, join, isRunning: () => frame !== 0 };
})(window);

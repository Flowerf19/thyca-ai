(function (root) {
  'use strict';

  const { EFFECTS, SCENES, Comet, Wind, Planet25D } = root;
  const { clamp, n, node, Motion } = root.Kit;
  const TRAIL = 0.24, FLOATY = ['steam', 'dust', 'soot'], CURVE = { lift: 0.3, highest: 150, bow: 110 };
  const SWING = { reach: 92, ratio: 0.3, tilt: 8 * Math.PI / 180, turns: 1.5, size: 0.72 }, THROWN = 1.45, BLAST = 620;
  const BUBBLE = { gap: 5, edge: 6, high: 34, tail: 14 }, ROUNDS = 16;
  const NIGHT = `<rect width="100%" height="100%"/><g>${Array.from({ length: 46 }, (_, i) => `<circle cx="${(i * 61.8) % 100}%" cy="${(i * 37.3 + 9) % 100}%" r="${0.7 + (i % 4) * 0.45}"/>`).join('')}</g>`;

  /** Plays the scenes between planets over any layout. Each cast member tells where it stands (`spot`), which mood it rests in (`rest`), how to move it (`move`) and whether it wears a `ring` or `moons`. Planets that nobody on the team wears are skipped. `free` keeps a member out of leading roles and mood changes, `ready` gates the shows that start by themselves. */
  function create({ element, back, front, talk, cast, headroom, pause, free = () => true, ready = () => true, captions = () => true, onScene, onPaint }) {
    const actors = new Map(cast.map((member) => [member.id, { ...member, mood: member.rest(), effect: null, x: 0, y: 0, scale: 1, dx: 0, dy: 0 }])), order = [...actors.keys()];
    let time = 0, scene = null, stars = [], cues = [], flights = [], comets = [], gusts = [], bits = [], waves = [], carries = [], bubbles = [];
    let focus = null, dark = 0, darkness = 0, jolt = 0, highest = 0, span = 0, visible = true, auto = false, nextAuto = 0, lastId = null;

    const get = (id) => actors.get(id), has = (id) => actors.has(id), open = (id) => has(id) && free(id);
    const measure = () => { highest = headroom(); span = talk.clientWidth; actors.forEach((actor) => Object.assign(actor, actor.spot())); };
    const at = (when, run) => { cues.push({ when, run }); };
    function mood(id, name) {
      const actor = get(id);
      if (!open(id) || actor.mood === name) return;
      actor.mood = name;
      actor.avatar.express(name, !stars.includes(id));
    }
    function effect(id, name, side) {
      const actor = get(id);
      if (!actor || (actor.effect === name && !side)) return;
      actor.effect = name;
      actor.avatar.affect(name, side);
    }
    function dropBubble(bubble) {
      bubble.el.remove();
      bubbles = bubbles.filter((item) => item !== bubble);
    }
    const lowest = (id) => { const { y, dy, scale, avatar } = get(id); return Math.max(highest, y + dy - (74 + avatar.lift) * scale); };
    const level = (one, other) => Math.abs(one - other) < BUBBLE.high;
    function placeBubbles() {
      const inside = (left, half) => clamp(left, half + BUBBLE.edge, Math.max(half + BUBBLE.edge, span - half - BUBBLE.edge));
      const clash = (spot, other) => (level(spot.low, other.low) ? spot.half + other.half + BUBBLE.gap - (other.at - spot.at) : 0);
      const spots = bubbles.map(({ el, id, half }) => { const { x, dx } = get(id); return { el, half, want: x + dx, at: x + dx, low: lowest(id) }; }).sort((a, b) => a.want - b.want);
      for (let i = 0; i < ROUNDS; i++) {
        spots.forEach((spot, k) => spots.slice(k + 1).forEach((other) => {
          const push = Math.max(0, clash(spot, other)) / 2;
          spot.at -= push;
          other.at += push;
        }));
        spots.forEach((spot) => { spot.at = inside(spot.at, spot.half); });
      }
      spots.forEach(({ el, half, want, at: left, low }) => {
        el.style.transform = `translate(${n(left)}px,${n(low)}px) translate(-50%,-100%)`;
        el.style.setProperty('--tail', `${n(clamp(want - left, BUBBLE.tail - half, half - BUBBLE.tail))}px`);
      });
      return spots.find((spot, k) => Math.abs(spot.at - inside(spot.want, spot.half)) > spot.half - BUBBLE.tail || spots.slice(k + 1).some((other) => clash(spot, other) > BUBBLE.gap));
    }
    function say(id, text, life = 1.5) {
      if (!has(id) || !captions()) return;
      bubbles.filter((item) => item.id === id).forEach(dropBubble);
      const el = document.createElement('div');
      el.className = 'bubble';
      el.innerHTML = '<span></span>';
      el.firstElementChild.textContent = text;
      talk.append(el);
      bubbles.push({ el, id, until: time + life, half: el.offsetWidth / 2 });
      for (let stuck = placeBubbles(); stuck; stuck = placeBubbles()) {
        const oldest = bubbles.find((bubble) => bubble.id !== id && level(lowest(bubble.id), stuck.low));
        if (!oldest) break;
        dropBubble(oldest);
      }
    }
    function arc(from, to, { from: [ox, oy] = [0, 0], to: [tx, ty] = [0, 0], offset = 0, lift }) {
      const a = get(from), b = get(to);
      const start = [a.x + ox * a.scale, a.y + (oy + offset) * a.scale], end = [b.x + tx * b.scale, b.y + (ty + offset * 0.6) * b.scale];
      const bend = [(start[0] + end[0]) / 2, Math.min(start[1], end[1]) - lift * (a.scale + b.scale) / 2];
      return (p) => [0, 1].map((i) => (1 - p) ** 2 * start[i] + 2 * (1 - p) * p * bend[i] + p * p * end[i]);
    }
    function fly(when, duration, from, to, options) {
      at(when, () => {
        if (Motion.still) return;
        const { art, spin } = EFFECTS.PROJECTILES[options.art], sizes = [from, to].map((id) => (options.size || 1) * get(id).scale);
        flights.push({ el: node(front, art), born: time, duration, path: arc(from, to, options), spin, sizes });
      });
      return when + duration;
    }
    function drift(from, to) {
      const a = get(from), { scale } = a, [dx, dy] = Array.isArray(to) ? to.map((v) => v * scale) : [get(to).x - a.x, get(to).y - a.y], far = Math.hypot(dx, dy), steep = Math.abs(dy) / far;
      const bend = [dx / 2 + CURVE.bow * scale * steep * (dx < 0 ? -1 : 1), dy / 2 - Math.min(CURVE.highest * scale, far * CURVE.lift) * (1 - steep)];
      return (p) => [a.x + 2 * (1 - p) * p * bend[0] + p * p * dx, a.y + 2 * (1 - p) * p * bend[1] + p * p * dy];
    }
    function blow(when, from, to, kind, hold) {
      at(when, () => {
        if (Motion.still) return;
        const route = drift(from, to);
        gusts.push({ born: time, route, art: Wind.stream(back, kind, { route, scale: get(from).scale, hold }) });
      });
      return when + Wind.KINDS[kind].stream.flight;
    }
    function swing(id, way, duration) {
      const { x, y, scale } = get(id), { reach, ratio, tilt, turns, size } = SWING;
      return (t) => {
        const u = t / duration, a = (1 - u * (0.55 + 0.45 * u)) * turns * Math.PI * 2, r = reach * scale * (1 + 0.95 * Math.max(0, 1 - u) ** 2.4), dx = Math.cos(a) * r, dy = Math.sin(a) * r * ratio, z = Math.sin(a);
        return [x + way * (dx * Math.cos(tilt) + dy * Math.sin(tilt)), y - dx * Math.sin(tilt) + dy * Math.cos(tilt), z, size * (1 + z * 0.2) * Math.min(1, 0.1 + Math.max(0, t) * 5)];
      };
    }
    function comet(when, duration, from, to, { mood: face, windup = 0, ...options }) {
      at(when, () => {
        if (Motion.still) return;
        const way = side(from, to), spin = windup && swing(from, way, windup), [x, y] = windup ? spin(windup) : [0, 0], { scale, ...home } = get(from);
        const path = arc(from, to, windup ? { ...options, from: [(x - home.x) / scale, (y - home.y) / scale] } : options);
        const route = (t) => { const p = (t - windup) / duration; return p < 0 && windup ? spin(t) : [...path(p), 1, windup ? SWING.size + (THROWN - SWING.size) * Math.min(1, p * 4) : THROWN]; };
        comets.push({ born: time, art: Comet.create({ back, front, scale, mood: face, route, since: windup ? -0.3 : 0, life: windup + duration }) });
      });
      return when + windup + duration;
    }
    function spray(id, kind, count, [ox, oy] = [0, 0]) {
      if (Motion.still) return;
      const { scale, ...spot } = get(id), x = spot.x + ox * scale, y = spot.y + oy * scale, core = ox || oy ? 6 : 34, floaty = FLOATY.includes(kind);
      for (let i = 0; i < count; i++) {
        const angle = (i + Math.random() * 0.7) / count * Math.PI * 2, speed = (floaty ? 90 : 170) * (0.6 + Math.random() * 0.7) * scale;
        bits.push({ el: node(front, EFFECTS.DEBRIS[kind]), x: x + Math.cos(angle) * core * scale, y: y + Math.sin(angle) * core * scale, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed - (floaty ? 30 : 90) * scale, pull: (floaty ? -20 : 420) * scale, drag: floaty ? 1.8 : 0.4, turn: floaty ? 0 : Math.random() * 500 - 250, size: (0.5 + Math.random() * 0.55) * scale, life: 0.8 + Math.random() * 0.5, born: time });
      }
    }
    function boom(id) {
      if (Motion.still) return;
      const { x, y, scale } = get(id), reach = BLAST * scale;
      bits.push({ el: node(front, EFFECTS.DEBRIS.flash), x, y, vx: 0, vy: 0, pull: 0, drag: 0, turn: 30, size: 1.5 * scale, life: 0.42, born: time, burst: true });
      spray(id, 'ember', 12);
      spray(id, 'soot', 6);
      shake(9);
      actors.forEach((actor, other) => {
        const push = side(id, other) * clamp(1 - distance(id, other) / reach, 0, 1);
        if (other !== id) actor.avatar.shove(push * 150, push * 110);
      });
    }
    function shake(power) { jolt = Math.max(jolt, power); }
    const side = (a, b) => (get(b).x >= get(a).x ? 1 : -1);
    const distance = (a, b) => Math.hypot(get(a).x - get(b).x, get(a).y - get(b).y);
    const everyone = (except) => order.filter((id) => !except.includes(id));
    const wears = (id, gear = []) => gear.every((item) => get(id)[item]);
    function night(value) { dark = value; }

    const api = {
      at, has, wears, mood, effect, say, fly, blow, comet, spray, boom, shake, side, distance, everyone, night,
      scale: (id) => get(id).scale,
      name: (id) => get(id).label,
      gap: (a, b) => [get(b).x - get(a).x, get(b).y - get(a).y],
      chest: (id) => get(id).avatar.chest,
      room: (id, way) => { const { x, scale } = get(id); return clamp((way > 0 ? span - x : x) - 62 * scale, 24 * scale, 150 * scale); },
      shove: (id, speed, turn) => { if (has(id)) get(id).avatar.shove(speed, turn); },
      jump: (id) => get(id).avatar.jump(),
      focus: (id) => { if (has(id)) focus = id; },
      audience(except, name, fx) {
        const names = [name].flat();
        everyone(except).forEach((id, i) => { if (name) mood(id, names[i % names.length]); if (fx !== undefined) effect(id, fx); });
      },
      wave(when, id, speed) {
        [0, 0.13, 0.26].forEach((gap, i) => at(when + gap, () => {
          if (Motion.still) return;
          const color = ['#FFE08A', '#FF9A3C', '#F2642A'][i];
          waves.push({ el: node(back, `<circle fill="none" stroke="${color}"/>`).firstElementChild, x: get(id).x, y: get(id).y, speed, born: time, width: [16, 11, 7][i] });
        }));
      },
      carry(id, when, duration, path, trail) {
        at(when, () => {
          if (Motion.still) return;
          carries.push({ id, born: time, duration, path, past: [], trail: trail && Wind.trail(back, trail, 74 * get(id).scale) });
        });
      },
      end: (when) => at(when, finish),
    };

    function settle(id) {
      const actor = get(id);
      actor.dx = actor.dy = 0;
      actor.move(null);
      actor.avatar.spin(0);
    }
    function clear() {
      cues = [];
      carries.forEach(({ id }) => settle(id));
      flights = []; comets = []; gusts = []; bits = []; waves = []; carries = [];
      back.replaceChildren();
      front.replaceChildren();
      [...bubbles].forEach(dropBubble);
      actors.forEach((actor, id) => { effect(id, null); });
      focus = null;
      night(0);
    }
    const calm = () => actors.forEach((actor, id) => mood(id, actor.rest()));
    function finish() {
      clear();
      calm();
      scene = null;
      nextAuto = time + pause[0] + Math.random() * pause[1];
      onScene(null);
    }

    const guests = ({ source, only, theirs }) => (only || everyone([source])).filter((id) => open(id) && wears(id, theirs));
    function able(id) {
      const { source, own, needs = [], target } = SCENES[id];
      return (!source || (open(source) && wears(source, own))) && needs.every(open) && (!target || (order.length > 1 && guests(SCENES[id]).length > 0));
    }
    function targetFor(plan, wanted) {
      if (!plan.target) return null;
      const list = guests(plan);
      return [wanted, plan.target].find((planet) => list.includes(planet)) || list[0];
    }
    function play(id, options = {}) {
      const plan = SCENES[id];
      if (!plan) throw new Error(`Unknown scene: ${id}`);
      if (!able(id)) return false;
      clear();
      calm();
      measure();
      time = 0;
      const target = targetFor(plan, options.target), rolls = options.luck || [];
      stars = [plan.source, target, ...(plan.cast || [])];
      const text = plan.play(api, target, (i) => rolls[i] ?? Math.random());
      cues.sort((a, b) => a.when - b.when);
      scene = lastId = id;
      onScene({ id, target, text });
      loop.wake();
      return true;
    }
    function perform(source) {
      const choices = Object.keys(SCENES).filter((id) => (!source || SCENES[id].source === source) && able(id));
      const fresh = choices.filter((id) => id !== lastId), pool = fresh.length ? fresh : choices;
      if (!pool.length) return false;
      let mark = Math.random() * pool.reduce((sum, id) => sum + SCENES[id].weight, 0);
      const id = pool.find((item) => (mark -= SCENES[item].weight) <= 0) || pool[0], list = guests(SCENES[id]);
      return play(id, { target: list[Math.floor(Math.random() * list.length)] });
    }

    function advance(dt) {
      time += dt;
      while (cues.length && cues[0].when <= time) cues.shift().run();
      bubbles.filter((bubble) => time > bubble.until).forEach(dropBubble);
      darkness = Math.abs(dark - darkness) < 0.004 ? dark : darkness + (dark - darkness) * Math.min(1, dt * 5);
      jolt = jolt < 0.2 ? 0 : jolt * Math.exp(-dt * 7);
      bits = bits.filter((bit) => {
        if (time - bit.born > bit.life) { bit.el.remove(); return false; }
        bit.vx -= bit.vx * bit.drag * dt;
        bit.vy += (bit.pull - bit.vy * bit.drag) * dt;
        bit.x += bit.vx * dt;
        bit.y += bit.vy * dt;
        return true;
      });
      if (!scene && auto && time > nextAuto && !Motion.still && !(ready() && perform())) nextAuto = time + pause[0];
    }

    function drawFlights() {
      let eye = null;
      flights = flights.filter((f) => {
        const p = (time - f.born) / f.duration;
        if (p >= 1) { f.el.remove(); return false; }
        const [x, y] = f.path(p), size = (f.sizes[0] + (f.sizes[1] - f.sizes[0]) * p) * Math.min(1, 0.4 + p * 5) * (1 + Math.sin(p * Math.PI) * 0.4);
        f.el.setAttribute('transform', `translate(${n(x)} ${n(y)}) rotate(${n(f.spin * p)}) scale(${n(size)})`);
        eye = eye || [x, y];
        return true;
      });
      return eye;
    }

    function drawGusts() {
      let eye = null;
      gusts = gusts.filter(({ born, route, art }) => {
        const age = time - born;
        if (age > art.life) { art.remove(); return false; }
        art.draw(age);
        if (age < art.reach) eye = route(age / art.reach);
        return true;
      });
      return eye;
    }

    function drawComets(dt) {
      let eye = null;
      comets = comets.filter(({ born, art }) => {
        const age = time - born;
        if (art.done(age)) { art.remove(); return false; }
        eye = art.draw(age, dt);
        return true;
      });
      return eye;
    }

    function drawCarries() {
      carries = carries.filter((c) => {
        const actor = get(c.id), age = time - c.born;
        if (age >= c.duration) {
          settle(c.id);
          if (c.trail) c.trail.remove();
          return false;
        }
        const spot = c.path(age);
        actor.dx = spot.x; actor.dy = spot.y;
        actor.move(spot);
        actor.avatar.spin(spot.roll || 0);
        if (c.trail) {
          c.past.unshift({ at: [actor.x + spot.x, actor.y + spot.y], time });
          c.past = c.past.filter((step) => time - step.time < TRAIL);
          c.trail.draw(c.past.map((step) => step.at));
        }
        return true;
      });
    }

    function draw(dt) {
      const eye = [drawComets(dt), drawFlights(), drawGusts()].find(Boolean);
      drawCarries();
      bits.forEach((bit) => {
        const p = (time - bit.born) / bit.life, size = bit.burst ? bit.size * Math.min(1, 0.35 + p * 3) : bit.size * (1 - p * 0.35);
        bit.el.setAttribute('transform', `translate(${n(bit.x)} ${n(bit.y)}) rotate(${n(bit.turn * p)}) scale(${n(size)})`);
        bit.el.setAttribute('opacity', n(clamp((1 - p) * 2.4, 0, 1)));
      });
      waves = waves.filter((wave) => {
        const age = time - wave.born, alpha = 1 - age / 1.9;
        if (alpha <= 0) { wave.el.parentNode.remove(); return false; }
        Object.entries({ cx: n(wave.x), cy: n(wave.y), r: n(age * wave.speed), 'stroke-width': n(wave.width * (0.5 + alpha * 0.5)), 'stroke-opacity': n(alpha * 0.8) }).forEach(([key, value]) => wave.el.setAttribute(key, value));
        return true;
      });
      placeBubbles();
      if (Motion.still) darkness = dark;
      onPaint({ darkness: n(darkness), shift: jolt && !Motion.still ? [n(Math.sin(time * 71) * jolt), n(Math.cos(time * 59) * jolt * 0.7)] : null });
      const star = focus && get(focus), point = eye || (star && [star.x + star.dx, star.y + star.dy]);
      if (point) gaze(...point);
    }
    function gaze(x, y) {
      actors.forEach(({ avatar, scale, ...actor }) => avatar.look((x - actor.x - actor.dx) / (190 * scale + 60), (y - actor.y - actor.dy) / (190 * scale + 60)));
    }

    const loop = Planet25D.join({
      tick(dt) { advance(dt); draw(dt); },
      get running() { return visible && (scene !== null || darkness !== dark || jolt > 0 || (auto && !Motion.still)); },
    });
    const sight = new IntersectionObserver((entries) => {
      visible = entries[entries.length - 1].isIntersecting;
      loop.wake();
    });
    sight.observe(element);

    return {
      play,
      perform,
      able,
      measure,
      gaze,
      stop: finish,
      get playing() { return scene; },
      setAuto(value, wait = 0) { auto = value; nextAuto = time + wait; loop.wake(); },
      destroy() {
        clear();
        loop.leave();
        sight.disconnect();
      },
    };
  }

  root.Director = { create, NIGHT };
})(window);

(function (root) {
  'use strict';

  const { Director, Planet25D, PLANETS } = root;
  const WIDE = { small: 58, peak: 84, room: 104, pitch: 76, roomy: 100, snug: 0.74, rows: 0, arc: 13, back: 4, front: 24, badge: { x: 0.24, y: 0.63 }, chosen: { fill: 0.92, room: 1.34, up: 38 } };
  const MID = { ...WIDE, small: 48, peak: 76, room: 86, pitch: 58, roomy: 58 };
  const SLIM = { small: 48, peak: 62, room: 60, pitch: 50, roomy: 50, snug: 0.62, rows: 23, arc: 5, back: 4, front: 14, badge: { x: 0, y: 0.65 }, chosen: { fill: 0.93, room: 1.1, up: 20 } };
  const TALL = 120, LONG = 720, REACH = 1.9, NOTICE = 0.12, QUIET = 900, GREET = 1300;
  const SHARE = 0.21, SPARE = 16, FACE = 0.6, RINGED = { size: 0.93, up: 0.075 }, BARE = { size: 1, up: 0 }, LEVEL = { chosen: 40, aloft: 60 };
  const CREW = { share: 0.6, least: 1.16, most: 0.74, speaker: 1.2, up: 6, clear: 1.25, rows: { room: 1.15, size: 1.04, up: 8, lift: 32 } };
  const SHOW = { calm: 8, pause: [25, 25], headroom: 32, shake: 0.5, hint: 'Bấm để diễn' };
  const SWELL = 14, TRACK = 90, MIDST = 0.42, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), sum = (list) => list.reduce((total, v) => total + v, 0);

  /** The bar of characters. `sync` tells it who is on the team, who is chosen (nobody, one bot, or the members of an open group), who is speaking and who is talking to whom; everyone looks at the chosen one. */
  function create(nav, { onPick, onPeek, onDark, captions }) {
    nav.innerHTML = `<svg class="dock-path" aria-hidden="true"><path/></svg><svg class="dock-fx" aria-hidden="true"></svg><div class="dock-crew"><div class="pick" aria-hidden="true"><b></b><small></small></div><ul></ul></div><svg class="dock-fx is-front" aria-hidden="true"></svg><div class="dock-talk" aria-hidden="true"></div>`;
    const [path, back, crew, front, talk] = nav.children, line = path.firstElementChild, [pick, list] = crew.children, [title, role] = pick.children;
    let stars = [], chosen = new Set(), speaker = null, partners = new Map(), actors = new Map(), director = null, shape = '', performs = false, shy = null;
    let width = 0, height = 0, span = 0, rule = SLIM, big = 0, fit = 1, step = 0, lift = 0, peek = null, rest = [], touching = false, auto = false;

    const lone = () => (chosen.size === 1 ? stars[[...chosen][0]] : null);
    const lead = () => stars.find((star) => star.id === speaker) || lone();
    /** A small bar has no room for the whole team beside a group, so it shows only the members. */
    const absent = (i) => rule === SLIM && chosen.size > 1 && !chosen.has(i);
    const packed = () => rule === SLIM && chosen.size > 1 && width / chosen.size < rule.small * CREW.rows.room;
    const mood = (star) => (shy ? (shy === 'peek' ? 'confused' : 'offline') : star.mood);

    function member(i) {
      if (chosen.size === 1) return { size: big, slot: big * rule.chosen.room, up: rule.chosen.up };
      if (packed()) {
        const { room, size: grown, up, lift: high } = CREW.rows, size = rule.small * grown, back = [...chosen].indexOf(i) % 2;
        return { size: size * (stars[i].id === speaker ? CREW.speaker : 1), slot: Math.min(width / chosen.size, rule.small * room), up: up + back * clamp(height - up - size, 0, high) };
      }
      const least = rule.small * CREW.least, free = rule.rows ? least : (width - (stars.length - chosen.size) * rule.small * CREW.clear) / chosen.size / rule.chosen.room;
      const size = clamp(width * CREW.share / chosen.size / rule.chosen.room, clamp(free, rule.small, least), big * CREW.most) * (stars[i].id === speaker ? CREW.speaker : 1);
      return { size, slot: size * rule.chosen.room, up: rule.front + CREW.up };
    }
    function measure(swells) {
      const { small, peak } = rule, room = Math.max(rule.room, step + SWELL), crowd = swells.map((_, i) => (chosen.has(i) ? member(i) : null));
      const slots = swells.map((swell, i) => (crowd[i] ? crowd[i].slot : absent(i) ? 0 : (step + (room - step) * swell) * fit));
      const taken = sum(slots.filter((_, i) => crowd[i])), others = sum(slots) - taken;
      const pressed = Math.min(1, width / Math.max(taken, 1)), squeeze = others ? Math.min(1, (width - taken * pressed) / others) : 1;
      let edge = (width - taken * pressed - others * squeeze) / 2;
      return slots.map((full, i) => {
        const slot = full * (crowd[i] ? pressed : squeeze), at = edge + slot / 2;
        edge += slot;
        return { at, slot, size: crowd[i] ? crowd[i].size * stars[i].fit.size : (small + (peak - small) * swells[i]) * fit, up: crowd[i] ? crowd[i].up : 0 };
      });
    }
    const nearest = (x) => rest.reduce((best, spot, i) => (!absent(i) && (best < 0 || Math.abs(spot.at - x) < Math.abs(rest[best].at - x)) ? i : best), -1);

    function place(x = null) {
      if (!width) return;
      const { arc, back: away, front: near, badge } = rule, still = stars.map(() => 0);
      rest = measure(still);
      let spots = rest, swells = still;
      if (x !== null && stars.length > 1) {
        const first = nearest(x), pace = (rest.at(-1).at - rest[0].at) / (rest.filter((_, i) => !absent(i)).length - 1);
        swells = rest.map((spot) => Math.cos(Math.min(1, Math.abs(spot.at - x) / pace / REACH) * Math.PI / 2) ** 1.5);
        spots = measure(swells);
        const slack = clamp(x - (x - rest[first].at) * spots[first].size / rest[first].size - spots[first].at, spots[0].slot / 2 - spots[0].at, width - spots.at(-1).slot / 2 - spots.at(-1).at);
        spots = spots.map((spot) => ({ ...spot, at: spot.at + slack }));
      }
      stars.forEach((star, i) => {
        const { at, size, slot, up: raised } = spots[i], own = chosen.has(i), side = (at - width / 2) / (width / 2), behind = i % 2;
        const up = own ? raised + size * star.fit.up : near + (arc * side * side + away + lift * behind) * (1 - swells[i]), level = own ? LEVEL.chosen + Number(star.id === speaker) : Math.round(swells[i] * 10) * 2 + 1 - behind;
        Object.assign(star, { at, size, up, level, swell: swells[i] });
        star.item.style.transform = `translateX(${at.toFixed(1)}px)`;
        star.item.style.zIndex = level;
        star.body.style.transform = `translateY(${(-up).toFixed(1)}px) scale(${(size / big).toFixed(3)})`;
        star.badge.style.transform = `translate(${(size * badge.x).toFixed(1)}px,${(-up - size * badge.y).toFixed(1)}px)`;
        if (x === null) star.button.style.cssText = `left:${(-slot / 2).toFixed(1)}px;width:${slot.toFixed(1)}px`;
      });
      if (lone()) {
        const { at } = lone(), { slot } = spots[stars.indexOf(lone())];
        pick.style.transform = `translateX(${at.toFixed(1)}px)`;
        pick.style.setProperty('--room', `${(rule === WIDE ? slot : 2 * Math.min(at, width - at)).toFixed(0)}px`);
      }
    }
    function middle({ avatar: { view, center: { y } }, body, at, size, up }) {
      return { x: at, y: nav.clientHeight - up - (body.offsetHeight - (y - view.y) / view.width * big) * size / big, scale: size / view.width };
    }

    function goal(star) {
      const partner = stars.find(({ id }) => id === partners.get(star.id));
      if (partner) return partner;
      const heart = lead();
      if (heart) return heart === star ? null : heart;
      const members = stars.filter((_, i) => chosen.has(i));
      return !members.length || members.includes(star) ? null : Object.fromEntries(['at', 'up', 'size'].map((key) => [key, sum(members.map((item) => item[key])) / members.length]));
    }
    function attend(star) {
      if (!width) return;
      const to = goal(star), { avatar, at, size, up } = star;
      if (!to) { avatar.attend(0, 0); return; }
      avatar.attend((to.at - at) / size, (up - to.up) / size + (1 - to.size / size) * FACE);
    }
    function turn(star) {
      clearTimeout(star.timer);
      star.avatar.hold(false);
      attend(star);
      if (!star.awake) star.timer = setTimeout(() => star.avatar.hold(true), QUIET);
    }
    function wake(star, value) {
      if (star.awake === value) return;
      star.awake = value;
      turn(star);
    }
    function calm(star) {
      wake(star, star.busy || director.playing !== null);
      if (star.awake) attend(star);
    }
    const quiet = () => director?.setAuto(auto, SHOW.calm);
    function stop() { if (director?.playing) director.stop(); }

    function direct() {
      actors = new Map();
      stars.forEach((star) => { if (!actors.has(star.planet)) actors.set(star.planet, star); });
      director = Director.create({
        element: nav, back, front, talk, captions,
        free: (planet) => actors.get(planet).free,
        cast: [...actors.values()].map((star) => ({
          id: star.planet, label: star.name, avatar: star.avatar, ring: star.ring, moons: star.moons,
          rest: () => mood(star),
          spot: () => middle(star),
          move(spot) {
            const grown = star.size / big;
            star.art.style.transform = spot ? `translate(${(spot.x / grown).toFixed(1)}px,${(spot.y / grown).toFixed(1)}px) rotate(${(spot.turn || 0).toFixed(1)}deg) scale(${spot.scale.toFixed(3)})` : '';
            star.item.style.zIndex = spot ? (spot.over ? LEVEL.aloft : 0) : star.level;
            star.item.classList.toggle('is-aloft', Boolean(spot));
          },
        })),
        headroom: () => SHOW.headroom - nav.offsetTop,
        pause: SHOW.pause,
        ready: () => peek === null && !shy && !stars.some((_, i) => absent(i)) && !stars.some((star) => star.busy) && !document.querySelector('dialog[open]'),
        onScene() {
          nav.classList.toggle('is-playing', director.playing !== null);
          stars.forEach(calm);
        },
        onPaint({ darkness, shift }) {
          onDark(darkness);
          crew.style.transform = shift ? `translate(${shift.map((value) => `${value * SHOW.shake}px`)})` : '';
        },
      });
    }
    function gather(team) {
      if (director) { director.destroy(); onDark(0); nav.classList.remove('is-playing'); }
      stars.forEach((star) => { clearTimeout(star.timer); star.avatar.destroy(); });
      list.replaceChildren();
      stars = team.map((bot) => {
        list.insertAdjacentHTML('beforeend', '<li class="star"><button type="button"><span class="star-body"></span><b class="star-name"></b><i class="star-badge"></i></button></li>');
        const item = list.lastElementChild, button = item.firstElementChild, [body, name, badge] = button.children;
        const avatar = Planet25D.mount(body, { planet: bot.planet, variant: 'mini', expression: shy ? mood({}) : bot.mood, ring: bot.ring, moons: bot.moons }), art = body.firstElementChild, { view, center } = avatar;
        button.dataset.botId = bot.id;
        name.textContent = bot.name;
        art.style.transformOrigin = `${(center.x - view.x) / view.width * 100}% ${(center.y - view.y) / view.height * 100}%`;
        return { ...bot, item, button, body, art, badge, avatar, at: 0, size: 0, up: 0, level: 0, swell: 0, fit: bot.ring && PLANETS[bot.planet].lift ? RINGED : BARE, awake: bot.busy, timer: 0 };
      });
      peek = null;
      direct();
      quiet();
    }

    function caption() {
      const star = lone();
      pick.hidden = !star;
      if (!star) return;
      title.textContent = star.name;
      role.textContent = performs && stars[peek] === star && !touching && star.free ? SHOW.hint : star.role;
    }
    function label(star, i) {
      const own = chosen.has(i), act = performs && own && chosen.size === 1 ? ', bấm để xem hiệu ứng riêng' : '';
      star.button.setAttribute('aria-label', star.label + act);
      star.button.toggleAttribute('data-busy', star.busy);
      star.button.dataset.state = star.mood;
      star.button.dataset.selected = String(own);
      if (own) star.button.setAttribute('aria-current', 'true'); else star.button.removeAttribute('aria-current');
      star.button.tabIndex = i === ([...chosen][0] ?? 0) ? 0 : -1;
    }

    function sync({ team, chosen: picked = [], speaker: talker = null, pairs = [], performs: stage = false }) {
      const form = JSON.stringify(team.map(({ id, name, planet, ring, moons }) => [id, name, planet, ring, moons])), fresh = form !== shape, before = [...chosen].map((i) => stars[i].id), was = speaker, talked = partners;
      if (fresh) { shape = form; gather(team); }
      const busier = stars.some((star, i) => star.free && !team[i].free);
      stars.forEach((star, i) => {
        const { mood: next, busy, free, role: job, label: words } = team[i], changed = star.mood !== next;
        Object.assign(star, { mood: next, busy, free, role: job, label: words });
        if (changed && !shy && !fresh) star.avatar.express(next);
      });
      if (busier) { stop(); quiet(); }
      chosen = new Set(stars.map((_, i) => i).filter((i) => picked.includes(stars[i].id)));
      speaker = picked.length > 1 && picked.includes(talker) ? talker : null;
      partners = new Map(pairs);
      performs = stage;
      nav.classList.toggle('is-crew', chosen.size > 1);
      const moved = fresh || speaker !== was || before.join() !== [...chosen].map((i) => stars[i].id).join();
      caption();
      stars.forEach(label);
      if (!moved) {
        stars.forEach(calm);
        stars.filter((star) => !star.awake && partners.get(star.id) !== talked.get(star.id)).forEach(turn);
        return;
      }
      stop();
      quiet();
      pack();
      place();
      stars.forEach((star, i) => { star.awake = star.busy || (chosen.has(i) && !before.includes(star.id)); turn(star); });
      stars.filter((star, i) => chosen.has(i) && !before.includes(star.id)).forEach((star) => {
        if (!fresh) star.avatar.jump();
        star.timer = setTimeout(() => calm(star), GREET);
      });
    }

    function watch(x) {
      stars.forEach((star) => {
        if (star.swell <= NOTICE) { calm(star); return; }
        wake(star, true);
        star.avatar.look((x - star.at) / 130, 0.25);
      });
    }
    function peekAt(x) {
      quiet();
      place(x);
      watch(x);
      const next = nearest(x);
      if (peek === next) return;
      peek = next;
      caption();
      stars.forEach((star, i) => star.item.toggleAttribute('data-peek', i === peek));
      onPeek(stars[next].id);
    }
    function leave() {
      if (peek === null) return;
      peek = null;
      touching = false;
      nav.classList.remove('is-live');
      caption();
      stars.forEach((star) => star.item.removeAttribute('data-peek'));
      place();
      stars.forEach(calm);
      onPeek(null);
    }

    function local(event) {
      const box = nav.getBoundingClientRect();
      return (event.clientX - box.left) * width / box.width;
    }
    function onMove(event) {
      if (!stars.length || (event.pointerType === 'touch' ? !touching : director.playing)) return;
      const x = local(event), edge = rest[0].slot;
      if (!touching && (x < rest[0].at - edge || x > rest.at(-1).at + edge)) { leave(); return; }
      nav.classList.add('is-live');
      peekAt(x);
    }
    function onDown(event) {
      if (event.pointerType !== 'touch' || !stars.length) return;
      stop();
      touching = true;
      nav.setPointerCapture(event.pointerId);
      nav.classList.add('is-live');
      peekAt(local(event));
    }
    function onUp(event) {
      if (!touching) return;
      const star = stars[peek];
      leave();
      if (event.type === 'pointerup' && star) onPick(star.id);
    }
    function onClick(event) {
      const button = event.target.closest('button');
      if (event.pointerType === 'touch') return;
      if (event.detail && peek !== null) onPick(stars[peek].id);
      else if (button) onPick(button.dataset.botId);
    }
    function onKey(event) {
      const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key], from = stars.findIndex(({ button }) => button === document.activeElement);
      if (!move || from < 0) return;
      event.preventDefault();
      const shown = stars.filter((_, i) => !absent(i)), next = shown.indexOf(stars[from]) + move;
      shown[(next + shown.length) % shown.length].button.focus();
    }
    function onFocus(event) {
      if (event.target.matches(':focus-visible')) { stop(); peekAt(rest[stars.findIndex(({ button }) => button === event.target)].at); }
    }
    Object.entries({ pointermove: onMove, pointerdown: onDown, pointerup: onUp, pointercancel: onUp, pointerleave: leave, click: onClick, keydown: onKey, focusin: onFocus, focusout: leave })
      .forEach(([type, run]) => nav.addEventListener(type, run));

    function resize() {
      const { offsetWidth, offsetHeight, offsetTop, offsetLeft, parentElement } = nav;
      if (!offsetWidth || !offsetHeight) return;
      stop();
      width = offsetWidth;
      height = offsetHeight;
      span = parentElement.offsetWidth;
      rule = offsetHeight < TALL ? SLIM : width < LONG ? MID : WIDE;
      const { chosen: { fill, up } } = rule;
      big = Math.min((offsetHeight - up + Math.min(offsetTop, SPARE)) * fill, width * SHARE);
      nav.style.setProperty('--big', `${big.toFixed(1)}px`);
      nav.classList.toggle('is-slim', rule === SLIM);
      nav.classList.toggle('is-wide', rule === WIDE);
      path.style.left = `${-offsetLeft}px`;
      path.style.width = `${span}px`;
      path.setAttribute('viewBox', `0 0 ${span} ${TRACK}`);
      pack();
      place();
      stars.forEach(attend);
    }
    function pack() {
      if (!width) return;
      const { small, pitch, roomy, snug, rows, arc, back: away, front: near } = rule, others = Math.max(1, stars.length - chosen.size), left = absent(stars.findIndex((_, i) => !chosen.has(i))) ? width : Math.max(small, width - sum([...chosen].map((i) => member(i).slot)));
      stars.forEach((star, i) => { star.item.hidden = absent(i); });
      nav.classList.toggle('is-packed', packed());
      fit = Math.min(1, left / (others * small * snug));
      step = Math.min(clamp(width / (stars.length + 1), pitch, roomy), left / fit / others);
      lift = rows * clamp((small - step) / (small * (1 - snug)), 0, 1);
      const base = TRACK - near - away - small * MIDST, rise = arc * (span / width) ** 2;
      const ring = (higher) => `M 0 ${(base - rise - higher).toFixed(1)} Q ${span / 2} ${(base + rise - higher).toFixed(1)} ${span} ${(base - rise - higher).toFixed(1)}`;
      line.setAttribute('d', lift ? ring(0) + ring(lift) : ring(0));
    }
    new ResizeObserver(resize).observe(nav);

    return {
      sync,
      quiet,
      stop,
      play(scene) { leave(); return director.play(scene); },
      able: (scene) => director.able(scene),
      perform(id) {
        const star = stars.find((item) => item.id === id);
        leave();
        if (star.free && actors.get(star.planet) === star && director.perform(star.planet)) return;
        star.avatar.jump();
      },
      setAuto(value) { auto = value; quiet(); if (!value) stop(); },
      shy(value) {
        shy = value;
        stop();
        stars.forEach((star) => { star.avatar.express(mood(star), Boolean(shy)); turn(star); });
      },
      get playing() { return director?.playing ?? null; },
      spot(id) {
        const star = stars.find((item) => item.id === id);
        if (!star || !width) return null;
        const { x, y } = middle(star);
        return { x: nav.offsetLeft + x, y: nav.offsetTop + y };
      },
    };
  }

  root.Dock = { create };
})(window);

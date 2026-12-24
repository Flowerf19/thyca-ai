(function (root) {
  'use strict';

  const ICY = ['uranus', 'neptune', 'pluto'];
  const HOT = ['sun', 'mercury', 'venus'];
  const THROW = 0.5;
  const HEATED = {
    sun: { effect: 'flare', mood: 'smug', line: 'Thế mà nóng à?', reply: 'alert', retort: 'Dạ thua ạ…', note: (name) => `chẳng là gì, ${name} nóng hơn cả chục lần.` },
    mercury: { effect: 'warmed', mood: 'excited', line: 'Ấm ghê, thêm đi!', reply: 'confused', retort: 'Ơ, không nóng à?', note: (name) => `chỉ làm ấm phía tối của ${name}, vốn quen nóng rồi.` },
    icy: { effect: 'melting', mood: 'scared', line: 'Tan băng mất!!', reply: 'happy', note: (name) => `làm ${name} chảy nước.` },
    mild: { effect: 'sweaty', mood: 'confused', line: 'Nóng bừng!', reply: 'happy', note: (name) => `làm ${name} toát mồ hôi.` },
  };

  function prepare(s, source, charge, side, line) {
    s.at(0, () => { s.mood(source, 'smug'); s.effect(source, charge, side); s.say(source, line); s.focus(source); });
    s.at(THROW, () => s.shove(source, -90 * side, -60 * side));
  }
  const gift = ({ source, line, charge, art, from, chest, count = 1, gap = 0, flight = 0.75, lift, size = 1, land }) => (s, target) => {
    const side = s.side(source, target), hit = THROW + flight;
    prepare(s, source, charge, side, line);
    for (let i = 0; i < count; i++) s.fly(THROW + i * gap, flight, source, target, { art, size, from, to: chest && s.chest(target), lift: lift + i * 16, offset: (i - (count - 1) / 2) * 16 });
    s.at(hit, () => s.focus(target));
    land(s, target, hit, side);
  };
  const blast = ({ source, line, charge, kind, hold, land }) => (s, target) => {
    const side = s.side(source, target);
    prepare(s, source, charge, side, line);
    const hit = s.blow(THROW, source, target, kind, hold);
    s.at(hit, () => s.focus(target));
    land(s, target, hit, side);
  };

  function cometThrow(s, target, luck) {
    const side = s.side('jupiter', target), blocked = target === 'earth' && luck(0) < 0.45, rebound = blocked && luck(1) < 0.35;
    const launch = 1.1, edge = blocked ? [-96 * side, -24] : [-34 * side, -12];
    s.at(0, () => { s.mood('jupiter', 'smug'); s.effect('jupiter', 'clearing'); s.say('jupiter', 'Ném nè!'); s.focus('jupiter'); });
    const hit = s.comet(0, 0.75, 'jupiter', target, { mood: 'excited', windup: launch, to: edge, lift: 90 });
    s.at(launch, () => { s.mood('jupiter', 'hype'); s.shove('jupiter', -170 * side, -110 * side); });
    s.at(launch + 0.4, () => s.effect('jupiter', null));
    s.at(launch + 0.15, () => {
      s.mood(target, blocked ? 'smug' : 'scared');
      if (blocked) s.effect(target, 'shield');
      s.say(target, blocked ? 'Bật khiên!' : 'Ơ kìa?!', 0.6);
    });
    if (!blocked) {
      s.at(hit, () => {
        s.boom(target); s.mood(target, 'error'); s.effect(target, 'burnt'); s.shove(target, 420 * side, 260 * side);
        s.say(target, 'BÙM!!', 1.1); s.mood('jupiter', 'excited'); s.audience(['jupiter', target], 'alert'); s.focus(target);
      });
      s.at(hit + 1.4, () => { s.mood(target, 'dizzy'); s.say(target, 'Xì khói…', 1.5); s.audience(['jupiter', target], 'happy'); });
      s.end(hit + 3.4);
      return `Sao Mộc quăng sao chổi trúng ${s.name(target)}, cháy đen rồi xì khói.`;
    }
    s.at(hit, () => { s.spray(target, 'ice', 9, [edge[0] * 0.86, edge[1] * 0.86]); s.shove(target, 130 * side, 60 * side); s.say(target, rebound ? 'Phản đòn!!' : 'Chặn được!', 1.3); s.focus(target); });
    if (!rebound) {
      s.at(hit + 0.5, () => s.mood('jupiter', 'confused'));
      s.end(hit + 2.4);
      return 'Trái Đất bật khiên cực quang, chặn gọn sao chổi.';
    }
    const back = s.comet(hit, 0.7, target, 'jupiter', { mood: 'dizzy', from: edge, to: [34 * side, -12], lift: 100 });
    s.at(hit + 0.15, () => s.mood('jupiter', 'scared'));
    s.at(back, () => {
      s.boom('jupiter'); s.mood('jupiter', 'error'); s.effect('jupiter', 'bruised'); s.shove('jupiter', -380 * side, -240 * side);
      s.say('jupiter', 'Ối! Bật ngược!!', 1.6); s.mood(target, 'excited'); s.audience(['jupiter', target], 'alert'); s.focus('jupiter');
    });
    s.at(back + 1.5, () => { s.mood('jupiter', 'angry'); s.audience(['jupiter', target], 'happy'); });
    s.end(back + 3.2);
    return 'Trái Đất phản đòn, sao chổi bật ngược về Sao Mộc.';
  }

  function solarFlare(s) {
    s.at(0, () => { s.mood('sun', 'hype'); s.effect('sun', 'flare'); s.say('sun', 'Bão Mặt Trời!'); s.focus('sun'); });
    s.wave(0.6, 'sun', 520);
    if (s.has('mars')) {
      const [gx, gy] = s.gap('sun', 'mars'), far = Math.hypot(gx, gy);
      s.blow(0.6 + s.distance('sun', 'mars') / 520, 'mars', [gx / far * 230, gy / far * 230], 'air', 1.2);
    }
    s.everyone(['sun']).forEach((id) => {
      const hit = 0.6 + s.distance('sun', id) / 520, side = s.side('sun', id);
      s.at(Math.max(0.3, hit - 0.45), () => s.mood(id, 'alert'));
      s.at(hit, () => {
        s.shove(id, 170 * side, 110 * side);
        if (id === 'earth') { s.mood(id, 'smug'); s.effect(id, 'shield'); s.say(id, 'Bật khiên!', 1.7); }
        else if (id === 'mars') { s.mood(id, 'scared'); s.effect(id, 'airless'); s.say(id, 'Khí quyển ơi!', 1.7); }
        else if (id === 'mercury') { s.mood(id, 'error'); s.effect(id, 'burnt'); s.say(id, 'Nóng quá!', 1.6); }
        else s.mood(id, 'scared');
      });
      s.at(hit + 1.6, () => { if (!['earth', 'mars', 'mercury'].includes(id)) s.mood(id, 'happy'); });
    });
    s.end(4.4);
    return ['Bão Mặt Trời quét cả hệ.', s.has('earth') && 'Trái Đất có khiên.', s.has('mars') && 'Sao Hỏa bị thổi mất khí quyển.'].filter(Boolean).join(' ');
  }

  function phobosRing(s, target) {
    const rival = ['saturn', 'uranus'].includes(target) ? target : 'saturn', rest = s.everyone(['mars', rival]);
    s.at(0, () => { s.mood(rival, 'smug'); s.effect(rival, 'ringPride'); s.say(rival, 'Nhẫn xịn không?'); s.focus(rival); });
    s.at(0.9, () => { s.mood('mars', 'angry'); s.say('mars', 'Ta cũng muốn nhẫn!!'); s.focus('mars'); });
    s.at(2, () => { s.effect('mars', 'roche'); s.mood('mars', 'hype'); s.effect(rival, null); });
    s.at(3.1, () => { s.spray('mars', 'rock', 12); s.shake(6); s.say('mars', 'RẮC!!', 1); s.shove('mars', 0, 160); s.mood(rival, 'alert'); rest.forEach((id) => s.mood(id, id === 'jupiter' ? 'excited' : 'scared')); });
    s.at(4.7, () => { s.mood('mars', 'smug'); s.say('mars', 'Nhẫn tự chế!', 2.4); s.mood(rival, 'confused'); rest.forEach((id) => s.mood(id, id === 'jupiter' ? 'excited' : id === 'earth' ? 'scared' : 'confused')); });
    s.end(8);
    return `Thấy ${s.name(rival)} khoe nhẫn, Sao Hỏa xé vụn mặt trăng Phobos để tự làm một chiếc.`;
  }

  function flyby(s, target) {
    const side = s.side('mercury', target), from = s.gap('mercury', target), start = 0.45, reach = 0.4, turns = 1.5, home = 2.3;
    s.at(0, () => { s.mood('mercury', 'hype'); s.shove('mercury', -120 * side, -90 * side); s.focus('mercury'); });
    s.at(start, () => s.say('mercury', 'Vèo!!', 1.4));
    s.carry('mercury', start, home + 0.45 - start, (t) => {
      const k = s.scale(target), ring = (p) => { const a = (side > 0 ? Math.PI : 0) + p * turns * Math.PI * 2; return [from[0] + Math.cos(a) * 96 * k, from[1] + Math.sin(a) * 34 * k, Math.sin(a)]; };
      const out = Math.min(1, t / reach), back = Math.max(0, (t - (home - start)) / 0.45), [x, y, z] = ring(Math.max(0, Math.min(1, (t - reach) / (home - start - reach))));
      const glide = back ? 1 - back * back * (3 - 2 * back) : out * out * (3 - 2 * out);
      return { x: x * glide, y: y * glide - Math.sin(glide * Math.PI) * 24 * k, scale: 1 - glide * (0.42 - z * 0.12), turn: 16 * side * (1 - Math.abs(2 * glide - 1)), over: t < reach || back > 0 || z > 0 };
    }, 'heat');
    s.at(start + reach, () => { s.mood(target, 'alert'); s.focus(target); });
    s.at(start + reach + 0.7, () => { s.mood(target, 'dizzy'); s.say(target, 'Chóng mặt quá…', 1.9); });
    s.at(home + 0.45, () => { s.mood('mercury', 'excited'); s.shove('mercury', -120 * side, -120 * side); });
    s.end(4.7);
    return `Sao Thủy phóng vèo mấy vòng quanh ${s.name(target)}.`;
  }

  function bloodMoon(s) {
    s.at(0, () => { s.night(0.92); s.effect('earth', 'bloodMoon'); s.mood('earth', 'calm'); s.focus('earth'); s.audience(['earth', 'sun'], null, 'dim'); });
    s.at(1.4, () => { s.mood('earth', 'smug'); s.say('earth', 'Trăng máu ngầu chưa!', 2); s.audience(['earth', 'sun'], ['alert', 'love', 'excited', 'happy'], 'dim'); });
    s.at(3.9, () => s.night(0));
    s.end(4.5);
    return 'Trái Đất che ánh Mặt Trời, mặt trăng đỏ dần thành trăng máu.';
  }

  function bowling(s, target) {
    const side = s.side('uranus', target), [gx, gy] = s.gap('uranus', target), k = s.scale('uranus'), size = s.scale(target), far = Math.hypot(gx, gy), touch = Math.max(0.2, 1 - 53 * (k + size) / far);
    const start = 0.2, windup = 0.55, run = 0.6, hit = start + windup + run, rest = 0.35, home = 0.95, solid = ['jupiter', 'sun'].includes(target);
    const ease = (p) => p * p * (3 - 2 * p), angle = (dx, scale) => dx / (56 * scale) * 180 / Math.PI;
    s.at(0, () => { s.mood('uranus', 'smug'); s.say('uranus', 'Né ra nha!', 1.2); s.focus('uranus'); });
    s.at(0.8, () => { s.mood(target, 'alert'); s.focus(target); });
    s.carry('uranus', start, windup + run + rest + home, (t) => {
      const back = -30 * k / far, p = (t - windup) / run, q = (t - windup - run - rest) / home;
      const way = p < 0 ? back * ease(t / windup) : p < 1 ? back + (touch - back) * p * p : q < 0 ? touch - Math.sin(Math.min(1, (p - 1) * run / rest) * Math.PI) * 14 * k / far : touch * (1 - ease(q));
      return { x: gx * way, y: gy * way, scale: 1, roll: angle(side * way * far, k), over: true };
    });
    s.at(hit, () => { s.shove(target, 260 * side, 170 * side); s.spray(target, 'ice', 8, [-50 * side, 0]); });
    if (solid) {
      s.at(hit, () => { s.mood('uranus', 'dizzy'); s.mood(target, 'confused'); s.say(target, target === 'sun' ? 'Ai gõ cửa?' : 'Nhột à nha!', 1.6); });
      s.at(hit + rest + home, () => { s.mood(target, 'smug'); s.say('uranus', 'Cứng quá…', 1.6); s.focus('uranus'); });
      s.end(hit + 3.6);
      return `Sao Thiên Vương lăn tới húc, ${s.name(target)} to quá nên chẳng suy suyển.`;
    }
    const room = s.room(target, side), flight = 1.5;
    s.at(hit, () => { s.mood(target, 'error'); s.say('uranus', 'STRIKE!!', 1.5); });
    s.carry(target, hit, flight, (t) => { const p = t / flight, x = side * room * Math.sin(p * Math.PI); return { x, y: -46 * size * Math.abs(Math.sin(p * Math.PI * 2)) * (1 - p * 0.5), scale: 1, roll: angle(x, size), over: true }; });
    s.at(hit + flight, () => { s.mood(target, 'dizzy'); s.mood('uranus', 'hype'); });
    s.at(hit + flight + 1.1, () => { s.mood(target, 'angry'); s.say(target, 'Lăn kiểu gì vậy?!', 1.6); s.focus(target); });
    s.end(hit + flight + 3);
    return `Sao Thiên Vương nằm nghiêng gần 98 độ, lăn như bóng bowling húc văng ${s.name(target)}.`;
  }

  function moonFlex(s) {
    const flexers = { earth: 'moonPride', mars: 'moonPride', saturn: 'cronians', uranus: 'uranians', neptune: 'neptunians', pluto: 'plutonians' }, flexing = (id) => s.has(id) && s.wears(id, ['moons']);
    const boast = (when, id, line, life) => { if (flexing(id)) s.at(when, () => s.say(id, line, life)); };
    s.at(0, () => { s.mood('jupiter', 'smug'); s.effect('jupiter', 'galileans'); s.say('jupiter', 'Hơn 100 trăng nè!', 1.8); s.focus('jupiter'); });
    Object.entries(flexers).filter(([id]) => flexing(id)).forEach(([id, orbits], i) => s.at(0.7 + i * 0.12, () => { s.mood(id, ['earth', 'pluto'].includes(id) ? 'excited' : 'smug'); s.effect(id, orbits); }));
    boast(0.9, 'saturn', 'Ta hơn 280!', 1.6);
    boast(0.9, 'earth', 'Một mà chất!', 1.6);
    boast(1.9, 'neptune', 'Có bé chạy ngược!', 1.7);
    s.at(2.1, () => { s.mood('mercury', 'confused'); s.say('mercury', 'Không có trăng…', 1.7); s.focus('mercury'); s.mood('sun', 'confused'); });
    s.at(2.6, () => { s.mood('venus', 'angry'); s.effect('venus', 'fuming'); s.say('venus', 'Ai cần đâu!!', 1.8); s.shove('venus', 0, 90); });
    boast(3.4, 'pluto', 'Nhà có 5 bé!', 1.7);
    s.at(3.8, () => { s.mood('mercury', 'angry'); s.effect('mercury', 'fuming'); });
    s.end(5.8);
    return 'Ai có mặt trăng thì khoe, ai không có thì dỗi.';
  }

  function totalEclipse(s) {
    s.at(0, () => { s.effect('sun', 'eclipse'); s.effect('earth', 'moonless'); s.focus('sun'); s.mood('earth', 'alert'); s.say('earth', 'Trăng che rồi kìa!', 1.4); });
    s.at(0.5, () => { s.night(0.94); s.audience(['sun', 'earth'], 'alert', 'dim'); });
    s.at(1.4, () => {
      s.say('sun', 'Nhật thực kim cương!', 2.1);
      s.audience(['sun'], ['excited', 'alert', 'happy', 'love', 'excited']);
    });
    s.at(2, () => { s.say('pluto', 'Đẹp quá!', 1.6); });
    s.at(3.9, () => s.night(0));
    s.at(4.1, () => { s.mood('sun', 'excited'); s.audience(['sun', 'earth'], null, null); });
    s.at(4.5, () => s.effect('earth', null));
    s.end(5.4);
    return 'Trăng che kín Mặt Trời, lóe lên vòng kim cương cho cả hệ ngắm.';
  }

  function yawnChain(s, target) {
    const starter = target, others = s.everyone([starter]);
    const longest = Math.max(...others.map((id) => s.distance(starter, id)));
    s.at(0, () => { s.mood(starter, 'yawn'); s.say(starter, 'Oáááp…', 1.5); s.focus(starter); });
    s.at(1.6, () => s.mood(starter, 'sleep'));
    others.forEach((id) => {
      const caught = 0.7 + s.distance(starter, id) / longest * 1.7;
      s.at(caught, () => s.mood(id, 'yawn'));
      s.at(caught + 1.4, () => s.mood(id, 'sleep'));
    });
    s.at(1.4, () => s.night(0.9));
    s.at(5.2, () => { s.night(0); s.mood(starter, 'alert'); s.say(starter, 'Ủa, ngủ quên!!', 1.4); s.jump(starter); });
    s.at(5.4, () => s.audience([starter], 'alert'));
    s.end(7);
    return `${s.name(starter)} ngáp một cái, cả đội lây theo rồi giật mình tỉnh.`;
  }

  const LIST = {
    comet: { label: 'Ném sao chổi', source: 'jupiter', target: 'earth', weight: 1.6, play: cometThrow },
    flare: { label: 'Bão Mặt Trời', source: 'sun', cast: ['mercury', 'earth', 'mars'], weight: 1.2, play: solarFlare },
    ring: { label: 'Tự chế nhẫn', source: 'mars', own: ['moons'], target: 'saturn', only: ['saturn', 'uranus'], theirs: ['ring'], weight: 1.15, play: phobosRing },
    flyby: { label: 'Lao vèo', source: 'mercury', target: 'neptune', weight: 0.9, play: flyby },
    ice: {
      label: 'Mưa băng', source: 'saturn', own: ['ring'], target: 'mars', weight: 1,
      play: (s, target) => {
        const hot = HOT.includes(target);
        gift({ source: 'saturn', line: 'Tung băng!', charge: 'icy', art: 'crystal', count: 5, gap: 0.09, lift: 70, size: 1.15, land: (st, id, hit, side) => {
          st.at(hit, () => { st.spray(id, hot ? 'steam' : 'ice', 9); st.shove(id, 120 * side, 80 * side); st.effect(id, hot ? 'sizzle' : 'frozen'); st.mood(id, hot ? 'confused' : 'cold'); st.say(id, hot ? 'Xèo xèo!!' : 'Lạnh quá!', 1.8); st.mood('saturn', 'excited'); });
          if (!hot) st.at(hit + 2.4, () => { st.spray(id, 'ice', 14); st.effect(id, null); st.mood(id, 'angry'); st.shove(id, 0, 140); });
          st.end(hit + (hot ? 2.8 : 3.6));
        } })(s, target);
        return hot ? `Băng gặp nóng, ${s.name(target)} bốc hơi xèo xèo.` : `Sao Thổ tung mưa băng, ${s.name(target)} đông cứng.`;
      },
    },
    bowling: { label: 'Lăn bowling', source: 'uranus', target: 'neptune', weight: 1.1, play: bowling },
    gust: {
      label: 'Gió siêu thanh', source: 'neptune', target: 'pluto', weight: 0.85,
      play: (s, target) => {
        blast({ source: 'neptune', line: 'Vùùù!', charge: 'gale', kind: 'gale', hold: 0.5, land: (st, id, hit, side) => {
          if (id === 'jupiter') {
            st.at(hit, () => { st.effect(id, 'blown'); st.shove(id, 40 * side, 26 * side); st.mood(id, 'confused'); st.say(id, 'Có gió à?', 1.6); });
            st.at(hit + 1, () => { st.effect('neptune', null); st.effect(id, null); st.mood('neptune', 'confused'); });
            st.at(hit + 1.9, () => { st.mood(id, 'smug'); st.say('neptune', 'Nặng dữ vậy…', 1.6); st.focus('neptune'); });
            st.end(hit + 4);
            return;
          }
          const room = st.room(id, side);
          st.at(hit, () => { st.effect(id, 'blown'); st.mood(id, 'scared'); st.say(id, 'Bay mất!!', 1.3); });
          st.carry(id, hit, 1.7, (t) => { const p = t / 1.7, away = Math.sin(Math.min(1, p * 1.25) * Math.PI); return { x: side * room * away, y: -58 * st.scale(id) * away, scale: 1 - away * 0.12, turn: side * 360 * (1 - (1 - Math.min(1, p * 1.15)) ** 2), over: true }; });
          st.at(hit + 1.3, () => { st.effect(id, null); st.effect('neptune', null); });
          st.at(hit + 1.7, () => { st.mood(id, 'dizzy'); st.mood('neptune', 'excited'); });
          st.end(hit + 3.6);
        } })(s, target);
        if (target === 'jupiter') return 'Sao Mộc nặng nhất trong các hành tinh, gió siêu thanh cũng không xê dịch nổi.';
        return `Gió Sao Hải Vương hơn 2.000 km/h, thổi ${s.name(target)} lộn một vòng.`;
      },
    },
    sauna: {
      label: 'Phả hơi nóng', source: 'venus', target: 'uranus', weight: 0.9,
      play: (s, target) => {
        const { effect, mood, line, reply, retort, note } = HEATED[target] || (ICY.includes(target) ? HEATED.icy : HEATED.mild);
        blast({ source: 'venus', line: 'Hơi nóng đây!', charge: 'warmth', kind: 'heat', hold: 0.6, land: (st, id, hit) => {
          st.at(hit, () => { st.effect(id, effect); st.mood(id, mood); st.say(id, line, 1.9); });
          st.at(hit + 0.6, () => { st.effect('venus', null); st.mood('venus', reply); });
          if (retort) st.at(hit + 1.9, () => { st.say('venus', retort, 1.5); st.focus('venus'); });
          st.end(hit + (retort ? 3.8 : 3));
        } })(s, target);
        return `Hơi nóng Sao Kim ${note(s.name(target))}`;
      },
    },
    dust: {
      label: 'Bão bụi', source: 'mars', target: 'jupiter', weight: 0.9,
      play: (s, target) => {
        blast({ source: 'mars', line: 'Bão bụi!', charge: 'storm', kind: 'sand', hold: 0.4, land: (st, id, hit, side) => {
          st.at(hit, () => { st.effect(id, 'dusty'); st.mood(id, 'confused'); });
          st.at(hit + 0.7, () => { st.mood(id, 'yawn'); st.say(id, 'Há… há…', 0.9); });
          st.at(hit + 1.7, () => { st.mood(id, 'hype'); st.effect(id, null); st.spray(id, 'dust', 14); st.shove(id, -200 * side, -200 * side); st.say(id, 'Hắt xì!!', 1.4); st.shake(4); st.mood('mars', 'excited'); });
          st.end(hit + 3.4);
        } })(s, target);
        return `Bụi Sao Hỏa làm ${s.name(target)} hắt xì.`;
      },
    },
    heart: {
      label: 'Bắn trái tim', source: 'pluto', target: 'sun', weight: 1,
      play: (s, target) => {
        gift({ source: 'pluto', line: 'Tặng tim nè!', charge: 'giving', art: 'heart', from: [5, 28], chest: true, flight: 0.9, lift: 80, size: 1, land: (st, id, hit) => {
          st.at(hit, () => { st.effect(id, 'struck'); st.mood(id, 'love'); st.say(id, 'Yêu quá!', 1.8); });
          st.at(hit + 0.4, () => st.mood('pluto', 'excited'));
          st.end(hit + 3);
        } })(s, target);
        return `Sao Diêm Vương bắn tim, ${s.name(target)} đổ gục.`;
      },
    },
    blood: { label: 'Trăng máu', source: 'earth', own: ['moons'], weight: 0.85, play: bloodMoon },
    moons: { label: 'Khoe mặt trăng', source: 'jupiter', own: ['moons'], cast: ['mercury', 'venus'], weight: 1.05, play: moonFlex },
    eclipse: { label: 'Nhật thực', source: 'sun', needs: ['earth'], cast: ['earth'], weight: 0.95, play: totalEclipse },
    yawn: { label: 'Ngáp lây', source: null, target: 'uranus', weight: 0.9, play: yawnChain },
  };

  root.SCENES = LIST;
})(window);

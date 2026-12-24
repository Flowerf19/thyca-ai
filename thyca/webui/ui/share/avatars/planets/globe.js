(function (root) {
  'use strict';

  const { TAU, RAD, n, tenth, times } = root.Kit;
  const RADIUS = 57, LIMB = 58, RIPPLES = 14;

  const shape = (lon, lat, points, look) => ({ at: [lon, lat], points, ...look });
  const oval = (lon, lat, rx, ry, look) => shape(lon, lat, times(12, (i) => [Math.cos(i / 12 * TAU) * rx, Math.sin(i / 12 * TAU) * ry]), look);
  const arc = (lon, lat, rx, ry, from, long, look) => shape(lon, lat, times(9, (i) => [Math.cos(from + i / 8 * long), Math.sin(from + i / 8 * long)]), { scale: [rx, ry], open: true, ...look });
  const sweep = (reach, bend, thick) => {
    const xs = [-1, -0.7, -0.35, 0, 0.35, 0.7, 1], y = (x) => bend * (x * x - 0.4), w = (x) => thick * (1 - x * x) ** 0.7;
    return [...xs.map((x) => [x * reach, y(x) + w(x)]), ...xs.slice(1, -1).reverse().map((x) => [x * reach, y(x) - w(x) * 0.8])];
  };
  function gather(marks) {
    const groups = new Map();
    marks.forEach(({ at: [lon, lat], points, scale: [w, h] = [1, 1], ...look }) => {
      const key = JSON.stringify(look, (_, value) => (typeof value === 'function' ? value.name : value));
      if (!groups.has(key)) groups.set(key, { ...look, at: [0, 0], parts: [], centres: [] });
      groups.get(key).parts.push(points.map(([x, y]) => [lon + x * w, lat + y * h]));
      groups.get(key).centres.push(lon);
    });
    return [...groups.values()];
  }

  const turnOf = (mark, time, yaw) => ((mark.sway ? mark.sway[0] + mark.sway[1] * Math.sin(time * mark.sway[2]) : 0) + (mark.start || 0)) * RAD + time * (mark.spin || 0) + yaw * 0.2;
  const globes = new WeakMap();
  function globeOf(mark, stretch) {
    if (!globes.has(mark)) globes.set(mark, new Map());
    const known = globes.get(mark);
    if (!known.has(stretch)) {
      known.set(stretch, (mark.parts || [mark.points]).map((points, k) => {
        const centre = mark.centres ? mark.centres[k] : 0, [w, h] = mark.scale || [1, 1];
        return points.map(([x, y]) => {
          const lon = (mark.at[0] + centre + (x - centre) * w * stretch) * RAD, lat = (mark.at[1] + y * h) * RAD;
          return [Math.cos(lat) * Math.sin(lon), Math.cos(lat) * Math.cos(lon), Math.sin(lat)];
        });
      }));
    }
    return known.get(stretch);
  }
  function spinGlobe(mark, time, yaw, ratio, stretch) {
    const depth = Math.sqrt(1 - ratio * ratio), turn = turnOf(mark, time, yaw), c = Math.cos(turn), s = Math.sin(turn);
    return globeOf(mark, stretch).map((points) => points.map(([east, front, up]) => {
      const z = front * c - east * s;
      return [(east * c + front * s) * RADIUS, -(up * depth - z * ratio) * RADIUS, up * ratio + z * depth];
    }));
  }
  function project(mark, time, yaw, ratio) {
    const depth = Math.sqrt(1 - ratio * ratio), turn = turnOf(mark, time, yaw), c = Math.cos(mark.turn), s = Math.sin(mark.turn), [w, h] = mark.scale || [1, 1];
    return mark.points.map(([px, py]) => {
      const a = (mark.at[0] + (px * c - py * s) * w) * RAD + turn, b = (mark.at[1] + (px * s + py * c) * h) * RAD;
      const x = Math.cos(b) * Math.sin(a), y = Math.sin(b), z = Math.cos(b) * Math.cos(a);
      return [x * RADIUS, -(y * depth - z * ratio) * RADIUS, y * ratio + z * depth];
    });
  }

  function limbCross(p, q) {
    const t = p[2] / (p[2] - q[2]);
    return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, 0];
  }
  function closedPath(points, crisp, plain) {
    if (points.every((p) => p[2] < 0)) return '';
    const out = [];
    let exit = null, entry = null;
    const limb = (from, to) => {
      const a = Math.atan2(from[1], from[0]);
      let d = Math.atan2(to[1], to[0]) - a;
      d = Math.atan2(Math.sin(d), Math.cos(d));
      const steps = Math.max(2, Math.ceil(Math.abs(d) / 0.2));
      for (let i = 0; i <= steps; i++) out.push([Math.cos(a + d * i / steps) * (RADIUS + 3), Math.sin(a + d * i / steps) * (RADIUS + 3)]);
    };
    points.forEach((p, i) => {
      const q = points[(i + 1) % points.length];
      if (p[2] >= 0) out.push(p);
      if (p[2] >= 0 && q[2] < 0) exit = limbCross(p, q);
      if (p[2] < 0 && q[2] >= 0) {
        entry = limbCross(p, q);
        if (exit) { limb(exit, entry); exit = null; } else out.push(null);
      }
    });
    const gap = out.indexOf(null);
    if (gap >= 0) {
      const tail = out.splice(gap);
      tail.shift();
      const head = out.splice(0);
      out.push(...tail, ...head);
      limb(exit, entry);
    }
    if (crisp && plain) return `M${out.map((p) => `${tenth(p[0])} ${tenth(p[1])}`).join('L')}Z`;
    if (crisp) {
      const near = (p, q) => `${n(p[0] + (q[0] - p[0]) * 0.22)} ${n(p[1] + (q[1] - p[1]) * 0.22)}`;
      return out.map((p, i) => `${i ? 'L' : 'M'} ${near(p, out[(i + out.length - 1) % out.length])} Q ${n(p[0])} ${n(p[1])} ${near(p, out[(i + 1) % out.length])}`).join(' ') + ' Z';
    }
    const at = plain ? tenth : n, mid = (p, q) => `${at((p[0] + q[0]) / 2)} ${at((p[1] + q[1]) / 2)}`;
    return `M ${mid(out[out.length - 1], out[0])} Q ${at(out[0][0])} ${at(out[0][1])} ${out.map((p, i) => mid(p, out[(i + 1) % out.length])).join(' T ')} Z`;
  }
  function openPath(points) {
    let pen = false, d = '';
    points.forEach((p) => {
      if (p[2] < 0.02) { pen = false; return; }
      d += `${pen ? 'L' : 'M'} ${n(p[0])} ${n(p[1])} `;
      pen = true;
    });
    return d;
  }

  function markPath(mark, time, yaw, ratio, plain, stretch = 1) {
    const globe = mark.turn === undefined ? spinGlobe(mark, time, yaw, ratio, stretch) : [project(mark, time, yaw, ratio)];
    return globe.map((points) => (mark.open ? openPath(points) : closedPath(points, mark.crisp, plain))).filter(Boolean).join(' ');
  }
  const markMarkup = (mark, d = '') => (mark.open
    ? `<path d="${d}" fill="none" stroke="${mark.stroke}" stroke-width="${mark.width}" stroke-linecap="round" stroke-linejoin="round"/>`
    : `<path d="${d}" fill="${mark.fill}" fill-opacity="${mark.opacity || 1}"/>`);

  function bandPath(top, bottom, ratio) {
    const depth = Math.sqrt(1 - ratio * ratio);
    const at = (deg) => {
      const a = deg * RAD, rx = LIMB * Math.cos(a);
      return { rx: n(rx), ry: n(rx * ratio), y: n(-LIMB * Math.sin(a) * depth) };
    };
    const a = at(top), b = at(bottom);
    return `M ${-a.rx} ${a.y} A ${a.rx} ${a.ry} 0 0 0 ${a.rx} ${a.y} L ${b.rx} ${b.y} A ${b.rx} ${b.ry} 0 0 1 ${-b.rx} ${b.y} Z`;
  }
  function ripplePath([top, bottom, , , [size, waves, pace]], ratio, time) {
    const depth = Math.sqrt(1 - ratio * ratio);
    const edge = (lat, phase) => times(RIPPLES + 1, (i) => {
      const lon = (i / RIPPLES - 0.5) * Math.PI, a = lon * waves + time * pace + phase;
      const b = (lat + size * (Math.sin(a) + 0.5 * Math.sin(a * 1.9 + 1.3))) * RAD, out = i % RIPPLES ? LIMB : LIMB + 5;
      return [out * Math.cos(b) * Math.sin(lon), -LIMB * (Math.sin(b) * depth - Math.cos(b) * Math.cos(lon) * ratio), 1];
    });
    return closedPath([...edge(top, top), ...edge(bottom, bottom).reverse()]);
  }

  root.Globe = { shape, oval, arc, sweep, gather, closedPath, markPath, markMarkup, bandPath, ripplePath };
})(window);

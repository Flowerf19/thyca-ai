(function (root) {
  'use strict';

  const { clamp, lerp, smoothstep, hexRgb, lerpRgb, viewSize } = root.EclipseMath;
  const { MOON_R } = root.EclipseArt;

  const HANDOFF_MS = 240;
  const TAIL_MS = 40;
  const TAIL_PX = 46;
  const TURN = -2.3;
  const CARRY_MS = 220;
  const ECHO_MS = 320;
  const DOT_PX = 8;
  const STREAKS = 650;
  const SHADES = 12, FADES = 4;
  const HEAT = ['#f2bd4e', '#ec9a4c', '#e27350', '#dc8c9a', '#b288ab'];
  const DAWN = ['#cb8900', '#c17841', '#c25335', '#c8818e', '#8d6684'];
  const STAR_AREA = 1440 * 900 / 170;
  const SPARKLES = 7;
  const LOOKS = [0.5, 0.7, 0.9, 1.1, 1.3, 1.5].map((size) => ({ size, bright: size > 1, sparkle: false })).concat({ size: 1.5, bright: true, sparkle: true });

  const ramp = (hexes) => {
    const stops = hexes.map(hexRgb);
    return (t) => {
      const at = clamp(t, 0, 1) * (stops.length - 1), i = Math.min(stops.length - 2, Math.floor(at));
      return lerpRgb(stops[i], stops[i + 1], at - i).map(Math.round);
    };
  };
  const heatAt = ramp(HEAT), dawnAt = ramp(DAWN);

  function flowPoint(leg, t) {
    const s = leg.toDark ? t : 1 - t;
    const r = leg.r0 + (leg.r1 - leg.r0) * (1 - Math.pow(1 - s, 3.4)), a = leg.a0 + leg.turn * (1 - 0.55 * Math.pow(1 - s, 9) - 0.45 * Math.pow(1 - s, 2));
    return [leg.cx + r * Math.cos(a), leg.cy + r * Math.sin(a)];
  }

  function tailOf(leg, t) {
    const [x, y] = flowPoint(leg, t), [tx, ty] = flowPoint(leg, Math.max(0, t - TAIL_MS / leg.life));
    const length = Math.hypot(x - tx, y - ty), cut = length > TAIL_PX ? TAIL_PX / length : 1;
    return [(tx - x) * cut, (ty - y) * cut];
  }

  const outburst = (angle) => 300 + 75 * (1 - Math.cos(angle)) + Math.random() * 150;

  function makeStreaks(origin, toDark, lead) {
    const phase = Math.random() * Math.PI * 2, reach = Math.min(origin.maxRadius, 1050);
    const lobe = (a) => 0.76 + 0.13 * Math.sin(a * 3 + phase) + 0.08 * Math.sin(a * 5 - phase * 2) + 0.03 * Math.sin(a * 11);
    return Array.from({ length: STREAKS }, () => {
      const a0 = Math.random() * Math.PI * 2, r0 = origin.rim;
      return {
        toDark, cx: origin.cx, cy: origin.cy, a0, r0,
        r1: r0 + (reach * lobe(a0) - r0) * Math.pow(Math.random(), 0.62),
        turn: TURN * (0.97 + Math.random() * 0.06),
        birth: toDark ? outburst(a0) * lead : Math.random() * 280,
        life: toDark ? 1380 + Math.random() * 180 : 720 + Math.random() * 200,
        gone: 0.42 + Math.random() * 0.5,
        width: 1 + Math.random() * 1.1,
        alpha: 0.65 + Math.random() * 0.35,
        shade: (Math.random() - 0.5) * 0.16,
      };
    });
  }

  function makeBrush(ctx, inkAt) {
    const paths = new Map();
    return {
      add([x, y], [dx, dy], heat, alpha, width) {
        const fade = Math.ceil(clamp(alpha, 0, 1) * FADES - 0.25);
        if (fade < 1) return;
        const bold = width > 1.5 ? 1 : 0, key = (Math.round(clamp(heat, 0, 1) * SHADES) * (FADES + 1) + fade) * 2 + bold;
        if (!paths.has(key)) paths.set(key, []);
        paths.get(key).push(x, y, x + dx, y + dy);
      },
      paint() {
        for (const [key, points] of paths) {
          const mixed = key >> 1;
          ctx.strokeStyle = `rgba(${inkAt(Math.floor(mixed / (FADES + 1)) / SHADES).join(',')},${mixed % (FADES + 1) / FADES})`;
          ctx.lineWidth = key % 2 ? 2 : 1.3;
          ctx.beginPath();
          for (let i = 0; i < points.length; i += 4) {
            ctx.moveTo(points[i], points[i + 1]);
            ctx.lineTo(points[i + 2], points[i + 3]);
          }
          ctx.stroke();
        }
      },
    };
  }

  function makeStars(width, height, looks) {
    const count = clamp(Math.round(width * height / STAR_AREA), 60, 420);
    const cols = Math.max(1, Math.round(Math.sqrt(count * width / height)));
    const rows = Math.ceil(count / cols);
    const list = Array.from({ length: cols * rows }, (_, i) => {
      const bright = Math.random() < 1 / 6;
      return {
        fx: (i % cols + 0.08 + Math.random() * 0.84) / cols,
        fy: (Math.floor(i / cols) + 0.08 + Math.random() * 0.84) / rows,
        look: looks[Math.floor(Math.random() * 3) + (bright ? 3 : 0)],
        alpha: bright ? 0.85 + Math.random() * 0.15 : 0.35 + Math.random() * 0.35,
        width: 1.5 + Math.random() * 1.1,
        leg: null,
      };
    });
    const slice = list.length / SPARKLES;
    for (let i = 0; i < SPARKLES; i++) {
      Object.assign(list[Math.floor((i + Math.random()) * slice)], { look: looks[6], alpha: 1 });
    }
    return list;
  }

  function restPoint(star) {
    const [width, height] = viewSize();
    return [star.fx * width, star.fy * height];
  }

  function starForm(star, clock) {
    const { leg } = star;
    if (!leg || (leg.fresh && clock < leg.birth) || (!leg.toDark && hasArrived(star, clock))) return null;
    if (hasArrived(star, clock)) return { point: restPoint(star), tail: [0, 0], heat: 1, rest: 1 };
    const t = Math.max(0, (clock - leg.birth) / leg.life), tail = tailOf(leg, t);
    const settled = leg.toDark ? smoothstep(0.62, 0.95, t) : 1 - smoothstep(0, 0.35, t);
    const form = { point: flowPoint(leg, t), tail, heat: leg.toDark ? t * 1.6 : 1.1 - t, rest: Math.max(settled, 1 - Math.hypot(...tail) / DOT_PX) };
    if (!leg.carried) return form;
    const { carried } = leg, blend = smoothstep(0, CARRY_MS, clock - leg.turned);
    return {
      point: form.point,
      tail: form.tail.map((v, i) => lerp(carried.tail[i], v, blend)),
      heat: lerp(carried.heat, form.heat, blend),
      rest: lerp(carried.rest, form.rest, blend),
    };
  }

  function sendStar(star, origin, toDark, clock, lead) {
    const carried = starForm(star, clock), from = carried && carried.point;
    if (!from && !toDark) {
      star.leg = null;
      return;
    }
    const polar = ([x, y]) => [Math.hypot(x - origin.cx, y - origin.cy), Math.atan2(y - origin.cy, x - origin.cx)];
    const [r1, a1] = polar(toDark ? restPoint(star) : from);
    const leg = { toDark, fresh: !from, carried, turned: clock, cx: origin.cx, cy: origin.cy, r0: origin.rim, r1, a0: a1 - TURN, turn: TURN };
    if (!toDark) Object.assign(leg, { birth: clock + Math.random() * 260, life: 700 + Math.random() * 200 });
    else if (from) {
      const [r0, a0] = polar(from), gap = a1 - a0;
      Object.assign(leg, { r0, a0, turn: Math.atan2(Math.sin(gap), Math.cos(gap)), birth: clock, life: 700 + Math.random() * 500 });
    } else Object.assign(leg, { birth: clock + outburst(leg.a0) * lead, life: 1250 + Math.random() * 320 });
    star.leg = leg;
  }

  const hasArrived = ({ leg }, clock) => clock >= leg.birth + leg.life;
  const landing = ({ leg }, clock) => (leg.landed === undefined ? 0 : clamp((clock - leg.landed) / HANDOFF_MS, 0, 1));
  const isFlying = (star, clock) => Boolean(star.leg) && (star.leg.toDark ? landing(star, clock) < 1 : !hasArrived(star, clock));

  function paintStar(ctx, x, y, star, rgb) {
    const paint = (a) => `rgba(${rgb.join(',')},${a})`;
    if (star.bright) {
      const reach = star.size * (star.sparkle ? 6 : 4.5);
      const glow = ctx.createRadialGradient(x, y, 0, x, y, reach);
      glow.addColorStop(0, paint(0.4));
      glow.addColorStop(1, paint(0));
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(x, y, reach, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = paint(1);
    ctx.beginPath();
    ctx.arc(x, y, star.size, 0, Math.PI * 2);
    ctx.fill();
    if (star.sparkle) {
      const arm = star.size * 4, waist = star.size * 0.4;
      ctx.beginPath();
      for (let i = 0; i < 8; i++) {
        const r = i % 2 ? waist : arm, a = i * Math.PI / 4;
        ctx.lineTo(x + r * Math.cos(a), y + r * Math.sin(a));
      }
      ctx.fill();
    }
  }

  function starLook(star, rgb) {
    const half = Math.ceil(star.size * (star.sparkle ? 6 : 4.5)) + 1, canvas = root.document.createElement('canvas');
    canvas.width = canvas.height = half * 4;
    const ctx = canvas.getContext('2d');
    ctx.scale(2, 2);
    paintStar(ctx, half, half, star, rgb);
    return { ...star, canvas, half };
  }

  function drawStar(ctx, x, y, star, alpha) {
    if (alpha < 0.02) return;
    const { canvas, half } = star.look;
    ctx.globalAlpha = alpha;
    ctx.drawImage(canvas, x - half, y - half, half * 2, half * 2);
    ctx.globalAlpha = 1;
  }

  function drawFlyingStar(ctx, brush, star, clock) {
    const form = isFlying(star, clock) ? starForm(star, clock) : null;
    if (!form) return;
    const { point, tail, heat, rest } = form, { leg } = star;
    const swallowed = leg.toDark ? 0 : smoothstep(0.93, 1, (clock - leg.birth) / leg.life);
    const alpha = lerp(0.95, star.alpha, rest) * (1 - swallowed) * (1 - landing(star, clock));
    drawStar(ctx, ...point, star, alpha * rest);
    brush.add(point, tail, heat, alpha * (1 - rest), star.width);
  }

  function drawStreaks(brush, { streaks, toDark }, elapsed, share) {
    for (const leg of streaks) {
      const t = (elapsed - leg.birth) / leg.life;
      if (t < 0 || t >= 1) continue;
      const seen = toDark ? 1 - smoothstep(leg.gone * 0.45, leg.gone, t) : smoothstep(0, 0.35, t) * (1 - smoothstep(0.9, 1, t));
      brush.add(flowPoint(leg, t), tailOf(leg, t), (toDark ? t * 1.75 : 1.1 - t) + leg.shade, leg.alpha * seen * share, leg.width);
    }
  }

  const liveEchoes = (burst) => burst.echoes.filter((echo) => burst.elapsed - echo.since < ECHO_MS);
  const echoesOf = (burst) => [...liveEchoes(burst), { streaks: burst.streaks, toDark: burst.toDark, stopped: burst.elapsed, since: burst.elapsed }]
    .map((echo) => ({ ...echo, since: echo.since - burst.elapsed }));

  function drawBurst(burst, drawStars) {
    const { ctx, origin, toDark, elapsed } = burst;
    ctx.clearRect(0, 0, burst.cssW, burst.cssH);
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, burst.cssW, burst.cssH);
    ctx.arc(origin.cx, origin.cy, (MOON_R + 1.6) * origin.unit, 0, Math.PI * 2, true);
    ctx.clip('evenodd');
    for (const echo of liveEchoes(burst)) {
      const age = elapsed - echo.since, brush = makeBrush(ctx, echo.toDark ? heatAt : dawnAt);
      drawStreaks(brush, echo, echo.stopped - age, 1 - age / ECHO_MS);
      brush.paint();
    }
    const brush = makeBrush(ctx, toDark ? heatAt : dawnAt);
    drawStreaks(brush, burst, elapsed, 1);
    drawStars(ctx, brush);
    brush.paint();
    ctx.restore();
  }

  root.EclipseFlow = { LOOKS, makeStreaks, makeStars, starLook, starForm, sendStar, hasArrived, isFlying, drawStar, drawFlyingStar, drawBurst, echoesOf };
})(window);

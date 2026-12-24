(function (root) {
  'use strict';

  const DARK = '#2B1D1B', INK = `var(--planet-ink, ${DARK})`, LIGHT = '#FFFDF8', MOUTH = '#6A2A2C', TONGUE = '#F28C80';
  const line = (d, width, color = INK) => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width || 2.6}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const part = (x, y, svg, extra) => ({ x, y, svg, ...extra });
  const pair = (x, y, make, extra) => [-1, 1].map((side) => part(side * x, y, make(side), extra));
  const EYE = { eye: true };

  const blush = (color, size) => pair(26.5, -12, () => `<ellipse rx="${5.6 * (size || 1)}" ry="${3.2 * (size || 1)}" fill="${color || 'var(--planet-blush,#EC7565)'}" fill-opacity=".52"/>`);
  const roundEye = (rx, ry) => () => `<ellipse rx="${rx}" ry="${ry}" fill="${INK}"/><circle cx="${-rx * 0.31}" cy="${-ry * 0.38}" r="${rx * 0.37}" fill="${LIGHT}"/><circle cx="${rx * 0.33}" cy="${ry * 0.4}" r="${rx * 0.17}" fill="${LIGHT}" fill-opacity=".55"/>`;
  const wideEye = (pupil) => () => `<circle r="7.4" fill="${INK}"/><circle r="6" fill="${LIGHT}"/><circle r="${pupil}" fill="${DARK}"/><circle cx="-.8" cy="-.9" r="${pupil * 0.3}" fill="${LIGHT}"/>`;
  const lidEye = (slope) => (side) => `<path d="M ${-5.6 * side} ${-2.2 + slope} L ${5.6 * side} ${-2.2 - slope} C ${5.8 * side} 3 ${2.8 * side} 5.6 0 5.2 C ${-3 * side} 5 ${-5.6 * side} 2.6 ${-5.6 * side} ${-2.2 + slope} Z" fill="${INK}"/>${line(`M ${-6.6 * side} ${-2.4 + slope * 1.15} L ${6.6 * side} ${-2.4 - slope * 1.15}`, 2.5)}<circle cx="-1.4" cy=".8" r="1.4" fill="${LIGHT}"/>`;
  const loweredEye = () => `<ellipse rx="4.8" ry="5.6" fill="${INK}"/><circle cx="-1.3" cy="2.3" r="1.9" fill="${LIGHT}"/><circle cx="1.8" cy="-1.9" r=".8" fill="${LIGHT}" fill-opacity=".55"/>`;
  const drop = '<path d="M 0 -6.4 C -1.8 -2.8 -4 -.6 -4 2 C -4 4.4 -2.2 6 0 6 C 2.2 6 4 4.4 4 2 C 4 -.6 1.8 -2.8 0 -6.4 Z" fill="#6FC3F2"/><path d="M 2.6 .4 C 3.2 3 1.6 4.8 -.6 5 C 2.2 6.6 4.6 4 2.6 .4 Z" fill="#3C93CF"/><ellipse cx="-1.5" cy="1.4" rx=".9" ry="1.5" fill="#FFFFFF"/>';
  const heart = 'M 0 -2.6 C -1.8 -6.6 -7 -6 -7 -1.4 C -7 2.6 -3 4.8 0 7 C 3 4.8 7 2.6 7 -1.4 C 7 -6 1.8 -6.6 0 -2.6 Z';
  const star = `M ${Array.from({ length: 10 }, (_, i) => { const a = (i / 5 - 0.5) * Math.PI, r = i % 2 ? 3.3 : 6.8; return `${(Math.cos(a) * r).toFixed(1)} ${(Math.sin(a) * r).toFixed(1)}`; }).join(' L ')} Z`;
  const token = (d, dark, light) => `<path d="${d}" transform="translate(.9 1.2)" fill="${dark}"/><path d="${d}" fill="${light}"/>`;
  const glyph = (d, width, dark, light) => `<path d="${d}" transform="translate(.9 1.2)" fill="none" stroke="${dark}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="${light}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const sup = (text) => `<tspan dy="-5" font-size="9">${text}</tspan>`;
  const formula = (content, size) => `<text text-anchor="middle" dominant-baseline="middle" font-family="Georgia, 'Times New Roman', serif" font-style="italic" font-weight="700" font-size="${size}" fill="var(--planet-formula, #35557F)" stroke="var(--planet-formula-halo, #FCFBF7)" stroke-width="3" stroke-linejoin="round" paint-order="stroke">${content}</text>`;
  const wave = (t, speed, size) => Math.sin(t * speed) * size;
  const fade = (p) => Math.min(1, p * 5, (1 - p) * 3);
  const pop = (t) => (t > 0.5 ? 1 : 1 + Math.sin(t * 18) * Math.exp(-t * 7) * 0.7);
  const shut = () => line('M -6 -1.4 C -4 3.8 4 3.8 6 -1.4', 2.7);
  const arched = () => line('M -6 1.6 C -3.4 -2.4 3.4 -2.4 6 1.6', 2.7);

  const LIST = {
    happy: {
      label: 'Vui', state: 'idle', stateLabel: 'Sẵn sàng', blink: true, track: 1,
      face: [...blush(), ...pair(18, -18.5, roundEye(4.8, 6), EYE), part(0, -15, line('M -7.5 0 C -6.8 4.8 -1.4 5 0 .8 C 1.4 5 6.8 4.8 7.5 0'))],
      motion: () => ({}),
    },
    calm: {
      label: 'Bình thản', state: 'waiting', stateLabel: 'Đang chờ', blink: true, track: 0.75,
      face: [...pair(18, -18.5, roundEye(4.5, 5.2), EYE), part(0, -11.5, line('M -6 0 L 6 0'))],
      motion: (t) => ({ yaw: wave(t, 0.7, 0.32), lean: wave(t, 0.7, 2) }),
    },
    thinking: {
      label: 'Suy nghĩ', state: 'thinking', stateLabel: 'Đang nghĩ', blink: true, track: 0.3,
      face: [
        part(-18, -28, line('M -5 .6 Q 0 -1.4 5 .4', 2.2)), part(18, -31.5, line('M -5.2 1.6 Q 0 -2.8 5.2 .2', 2.2)),
        ...pair(18, -19.5, () => `<ellipse rx="4.7" ry="5.7" fill="${INK}"/><circle cx="1.5" cy="-2.5" r="1.9" fill="${LIGHT}"/><circle cx="-1.6" cy="2.2" r=".75" fill="${LIGHT}" fill-opacity=".55"/>`, EYE),
        part(4, -10, line('M -4.6 1 Q .4 1.8 4.4 -1.6', 2.5)),
      ],
      motion: (t) => ({ yaw: wave(t, 1.3, 0.55), pitch: -0.3 + wave(t, 2.1, 0.16), lean: wave(t, 0.8, 3.5) }),
      badge: {
        compact: 3,
        items: [formula(`E=mc${sup('2')}`, 16), formula('∫ψ dx', 15), formula('F=ma', 15), formula('λ=h/p', 14), formula('Δx·Δp≥ħ/2', 11.5), formula('√π', 16)],
        place: (t, i) => {
          const p = (t / 6 + [0.1, 0.45, 0.75, 0.3, 0.6, 0.9][i]) % 1, [x, y] = [[-70, -66], [72, -62], [4, -80], [-88, -26], [86, -22], [-34, -92]][i];
          return [x + wave(t + i * 2, 0.9, 3), y + 6 - p * 12, 0.88 + p * 0.2, fade(p), wave(t + i, 0.8, 6)];
        },
      },
    },
    smug: {
      label: 'Tự tin', state: 'working', stateLabel: 'Đang làm', blink: true, track: 0.25,
      face: [...pair(18, -17.5, lidEye(-0.7), EYE), part(1, -10, `<path d="M -9 -.8 C -3 .8 4 0 10 -3.8 C 9 2.6 3.6 5.6 -1.8 5.2 C -5.8 4.9 -8.4 2.6 -9 -.8 Z" fill="${LIGHT}" stroke="${INK}" stroke-width="2.3" stroke-linejoin="round"/>`)],
      motion: (t) => ({ yaw: wave(t, 1.7, 0.5), pitch: 0.12, lean: wave(t, 1.7, 3), y: Math.abs(wave(t, 3.4, 1.8)) }),
    },
    focused: {
      label: 'Tập trung', state: 'writing', stateLabel: 'Đang viết', blink: true, track: 0.2,
      face: [
        ...pair(17.5, -28, (side) => line(`M ${-5 * side} 1.2 Q 0 -.6 ${5 * side} -.8`, 2.2)), ...pair(18, -17.5, loweredEye, EYE),
        part(0, -9.5, `<path d="M -.6 .6 H 5 C 5.2 6 -.6 6 -.6 .6 Z" fill="${TONGUE}" stroke="${INK}" stroke-width="1.7" stroke-linejoin="round"/>${line('M -5 -.2 Q 0 1.4 6 .2', 2.4)}`),
      ],
      motion: (t) => ({ yaw: -0.4 + ((t * 0.55) % 1) * 0.8, pitch: 0.4, y: Math.abs(wave(t, 9, 0.5)) }),
      badge: {
        items: ['<path d="M -15 -9 H 15 A 9 9 0 0 1 15 9 H -4 L -12 16 L -11 9 H -15 A 9 9 0 0 1 -15 -9 Z" transform="translate(1 1.6)" fill="#B9AE9F"/><path d="M -15 -9 H 15 A 9 9 0 0 1 15 9 H -4 L -12 16 L -11 9 H -15 A 9 9 0 0 1 -15 -9 Z" fill="#FFFFFF"/>', ...[0, 1, 2].map(() => '<circle r="2.8" fill="#4A6E8C"/>')],
        place: (t, i) => (i ? [66 + (i - 2) * 9, -64 - Math.max(0, wave(t - i * 0.18, 6, 2.6)), 1, 1] : [66, -64, 1, 1]),
      },
    },
    excited: {
      label: 'Phấn khích', state: 'done', stateLabel: 'Hoàn thành', blink: true, track: 0.85, jump: true,
      face: [
        ...blush(null, 1.1), ...pair(18.5, -19.5, roundEye(5.6, 6.9), EYE),
        part(0, -11, `<path d="M -9.6 -3 C -3 -4 3 -4 9.6 -3 C 9.8 4.8 5.4 8 0 8 C -5.4 8 -9.8 4.8 -9.6 -3 Z" fill="${MOUTH}"/><path d="M -5.8 5 C -3.6 1.8 3.6 1.8 5.8 5 C 4 7.2 2 7.8 0 7.8 C -2 7.8 -4 7.2 -5.8 5 Z" fill="${TONGUE}"/><path d="M -9.6 -3 C -3 -4 3 -4 9.6 -3 C 9.8 4.8 5.4 8 0 8 C -5.4 8 -9.8 4.8 -9.6 -3 Z" fill="none" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>`),
      ],
      motion: (t) => ({ y: Math.abs(wave(t, 3.6, 6)) * Math.exp(-Math.max(0, t - 1.2) / 1.6), lean: wave(t, 3.6, 3) * Math.exp(-t / 3) }),
    },
    confused: {
      label: 'Bối rối', state: 'confused', stateLabel: 'Cần làm rõ', blink: true, track: 0.45,
      face: [
        part(-19, -29, line('M -5 1.4 Q -.6 -1.8 5 .8', 2.2)), part(15.5, -26, line('M -4.6 0 Q 0 -1.8 4.6 .8', 2.2)),
        part(-19, -19, roundEye(4.9, 5.7)(), EYE), part(15.5, -18, roundEye(3.5, 4)(), EYE),
        part(0, -10.5, line('M -9.5 .8 C -7.6 -2.6 -5 -2.6 -3.2 .8 S 1.4 4.2 3.2 .8 S 7.6 -2.6 9.5 .8', 2.5)), part(33, -25, drop),
      ],
      motion: (t) => ({ lean: 9 + wave(t, 1.5, 3), yaw: wave(t, 0.9, 0.25), pitch: -0.12 }),
      badge: { items: [glyph('M -5 -7 C -5 -13 5.6 -13 5.6 -6.6 C 5.6 -2.2 0 -2.4 0 2.6 M 0 9.2 L 0 9.3', 5, '#A65C17', '#F5A43A')], place: (t) => [62, -62 + wave(t, 2.2, 2), pop(t), 1, wave(t, 1.5, 9)] },
    },
    alert: {
      label: 'Ngạc nhiên', state: 'mention', stateLabel: 'Được gọi tên', blink: false, track: 1,
      face: [...pair(18, -20, wideEye(2.9), EYE), part(0, -9, `<ellipse rx="4.4" ry="5.2" fill="${INK}"/><ellipse cy=".8" rx="2.6" ry="3" fill="${MOUTH}"/>`)],
      motion: (t) => ({ y: 13 * Math.exp(-t * 2.6) * Math.abs(Math.sin(t * 7)), sy: 1 + 0.05 * Math.exp(-t * 2) }),
      badge: { items: [glyph('M 0 -11 L 0 2 M 0 9.4 L 0 9.5', 6, '#A8321F', '#F2603F')], place: (t) => [62, -62, pop(t) * (1 + wave(t, 5, 0.05)), 1, 8] },
    },
    sleep: {
      label: 'Ngủ', state: 'offline', stateLabel: 'Tạm vắng', blink: false, track: 0,
      face: [...blush(), ...pair(18, -17, shut), part(0, -9.5, line('M -3.6 -.4 Q 0 1.8 3.6 -.4', 2.3))],
      motion: (t) => ({ lean: 8 + wave(t, 1.1, 1.2), pitch: 0.4, sy: 0.97 + wave(t, 1.1, 0.028), y: -3 }),
      badge: {
        items: [0, 1, 2].map(() => glyph('M -5 -5 L 5 -5 L -5 5 L 5 5', 3.6, '#5C6FA8', '#A9BBEC')),
        place: (t, i) => { const p = (t / 3.6 + i / 3) % 1; return [40 + p * 32 + wave(p, 9, 3), -52 - p * 40, 0.5 + p * 0.75, fade(p), -8 + p * 18]; },
      },
    },
    error: {
      label: 'Xỉu ngang', state: 'error', stateLabel: 'Có lỗi', blink: false, track: 0,
      face: [
        ...pair(18, -18.5, () => line('M -4.8 -4.8 L 4.8 4.8 M 4.8 -4.8 L -4.8 4.8', 3.1)),
        part(0, -10, `<path d="M 1 .4 L 9 .4 C 9.4 9.4 .6 9.4 1 .4 Z" fill="${TONGUE}" stroke="${INK}" stroke-width="2"/>${line('M -8.6 1 Q 0 -1.6 9.4 .4')}`),
      ],
      motion: (t) => ({ x: Math.sin(t * 34) * 3.4 * Math.exp(-t * 3.4), lean: -9 + wave(t, 1.9, 4), sy: 0.96, y: -3 }),
      badge: {
        items: [0, 1, 2].map(() => `<path d="${star}" fill="#FFD35C" stroke="#C9851E" stroke-width="2" stroke-linejoin="round" paint-order="stroke"/>`),
        place: (t, i) => { const a = t * 2.4 + i * 2.094; return [-6 + Math.cos(a) * 40, -70 + Math.sin(a) * 8, 0.95 + Math.sin(a) * 0.25, 0.8 + Math.sin(a) * 0.2]; },
      },
    },
    hype: {
      label: 'Hăng say', state: 'group', stateLabel: 'Cả đội họp', blink: false, track: 0.4,
      face: [...blush(null, 1.1), ...pair(18, -18.5, (side) => line(`M ${5 * side} -5 L ${-4.6 * side} 0 L ${5 * side} 5`, 2.9)), part(0, -11, `<path d="M -7.6 -2.4 C -2.6 -3.4 2.6 -3.4 7.6 -2.4 C 7.4 4.6 4 7 0 7 C -4 7 -7.4 4.6 -7.6 -2.4 Z" fill="${MOUTH}" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/><path d="M -4.4 4.4 C -2.6 2 2.6 2 4.4 4.4 C 3 6 1.4 6.3 0 6.3 C -1.4 6.3 -3 6 -4.4 4.4 Z" fill="${TONGUE}"/>`)],
      motion: (t) => ({ y: Math.abs(wave(t, 4.4, 6.5)), lean: wave(t, 4.4, 5.5), sy: 0.97 + Math.abs(wave(t, 4.4, 0.06)) }),
      badge: {
        items: [-1, 1].map((side) => glyph(`M ${-3 * side} -8 L ${3 * side} -13 M ${-1 * side} 0 L ${8 * side} -2 M ${-3 * side} 8 L ${3 * side} 12`, 3.2, '#B5651B', '#F7B245')),
        place: (t, i) => [i ? 68 : -68, -26, 0.8 + Math.abs(wave(t, 4.4, 0.3)), 0.45 + Math.abs(wave(t, 4.4, 0.55))],
      },
    },
    scared: {
      label: 'Run sợ', blink: false, track: 0.5,
      face: [
        ...pair(18, -31, (side) => line(`M ${-5.6 * side} -1.8 Q 0 0 ${5.6 * side} 2.6`, 2.2)), ...pair(18, -19, wideEye(2.1), EYE),
        part(0, -8.5, line('M -9 .6 C -7.4 -2.4 -5 -2.4 -3.2 .6 S .8 3.6 2.8 .6 S 7.2 -2.4 9 .6', 2.5)), part(34, -24, drop), part(-35, -21, `<g transform="scale(.75)">${drop}</g>`),
      ],
      motion: (t) => ({ x: wave(t, 41, 0.9), sy: 0.94, lean: wave(t, 37, 0.7), y: -2 }),
    },
    angry: {
      label: 'Dỗi', blink: true, track: 0.6,
      face: [...blush('#E9503F', 1.35), ...pair(18, -27, (side) => line(`M ${-6.4 * side} 2.8 L ${6.6 * side} -2.4`, 3)), ...pair(18, -17, lidEye(1.6), EYE), part(0, -9.5, line('M -6.8 2 C -5.2 -2.6 -1.4 -2.6 0 .6 C 1.4 -2.6 5.2 -2.6 6.8 2'))],
      motion: (t) => ({ sy: 0.97 + Math.max(0, wave(t, 2.4, 0.05)), lean: wave(t, 2.4, 1.6), pitch: 0.16, x: wave(t, 2.4, 0.8) }),
      badge: { items: [glyph('M -8 -2.6 Q -2.6 -2.6 -2.6 -8 M 8 -2.6 Q 2.6 -2.6 2.6 -8 M -8 2.6 Q -2.6 2.6 -2.6 8 M 8 2.6 Q 2.6 2.6 2.6 8', 3.6, '#98261E', '#EF4F3F')], place: (t) => [57, -58, pop(t) * (1 + Math.max(0, wave(t, 4.8, 0.16))), 1] },
    },
    love: {
      label: 'Yêu thích', blink: false, track: 0.8,
      face: [...blush('#F06A9B', 1.25), ...pair(18, -18.5, () => `<path d="${heart}" transform="translate(.6 .9)" fill="#A82355"/><path d="${heart}" fill="#F0527F"/><ellipse cx="-3" cy="-2" rx="1.6" ry="1.1" transform="rotate(-30 -3 -2)" fill="#FFFFFF" fill-opacity=".9"/>`, EYE), part(0, -13, line('M -8 0 C -6.8 5.4 -1.4 5.4 0 .8 C 1.4 5.4 6.8 5.4 8 0'))],
      motion: (t) => ({ lean: wave(t, 2, 5), y: Math.abs(wave(t, 2, 2.4)), eye: 1 + Math.max(0, wave(t, 5, 0.14)) }),
      badge: {
        items: [0, 1, 2].map(() => token(heart, '#B22D5E', '#F56C95')),
        place: (t, i) => { const p = (t / 2.8 + i / 3) % 1; return [[60, -62, 72][i] + wave(p + i, 7, 4), -28 - p * 56, 0.5 + p * 0.5, fade(p)]; },
      },
    },
    dizzy: {
      label: 'Chóng mặt', blink: false, track: 0,
      face: [
        ...pair(18, -18.5, () => line('M .4 0 C 1.6 -1.8 4 .4 2.4 2.6 C .4 5 -4 3.6 -4.2 0 C -4.4 -4.4 .6 -6.8 4.4 -4.4', 2.3)),
        part(0, -9.5, line('M -8.6 .4 C -6.8 -2.8 -4.6 -2.8 -2.8 .4 S 1.4 3.4 3 .4 S 7 -2.8 8.8 .4', 2.5)),
      ],
      motion: (t) => ({ yaw: Math.sin(t * 4.4) * 0.85, pitch: Math.cos(t * 4.4) * 0.6, lean: wave(t, 4.4, 9), x: wave(t, 2.2, 3) }),
    },
    cold: {
      label: 'Lạnh cóng', blink: false, track: 0.2,
      face: [
        ...blush('#6FA9E0', 1.15), ...pair(18, -29, (side) => line(`M ${-5 * side} -1.6 Q 0 -.6 ${5 * side} 1.8`, 2.2)), ...pair(18, -19, wideEye(2.3), EYE),
        part(0, -8.5, `<rect x="-9.4" y="-4.4" width="18.8" height="8.8" rx="3.4" fill="${LIGHT}" stroke="${INK}" stroke-width="2.2"/>${line('M -4.6 -4 V 4 M 0 -4 V 4 M 4.6 -4 V 4 M -9 0 H 9', 1.3, DARK)}`),
      ],
      motion: (t) => ({ x: wave(t, 47, 1.1), lean: wave(t, 43, 0.9), sy: 0.95, y: -2 }),
    },
    yawn: {
      label: 'Ngáp', blink: false, track: 0,
      face: [
        ...pair(18, -20, arched), part(27, -14, `<g transform="scale(.6)">${drop}</g>`),
        part(0, -5.5, `<ellipse rx="7.4" ry="9.4" fill="${MOUTH}" stroke="${INK}" stroke-width="2"/><path d="M -5.2 4.4 C -3 1.4 3 1.4 5.2 4.4 C 3.6 7.6 1.8 8.4 0 8.4 C -1.8 8.4 -3.6 7.6 -5.2 4.4 Z" fill="${TONGUE}"/>`),
      ],
      motion: (t) => ({ pitch: -0.7 * Math.sin(Math.min(1, t / 1.6) * Math.PI), sy: 1 + 0.09 * Math.sin(Math.min(1, t / 1.6) * Math.PI), lean: -4 }),
    },
  };

  const lash = (side) => line(`M ${5.8 * side} -1.2 L ${9.3 * side} .2`, 2.2);
  const cheeks = (size = 1) => pair(24, -9.5, () => `<ellipse rx="${5.4 * size}" ry="${3.1 * size}" fill="#EC7565" fill-opacity=".5"/>`);
  const doze = [...cheeks(), ...pair(18, -17, shut), ...pair(18, -17, lash, { fine: true })];
  const nod = (t) => { const p = (t / 5) % 1; return p < 0.8 ? (p / 0.8) ** 2 : 1 - (p - 0.8) / 0.2; };
  const MOON = {
    doze: { face: [...doze, part(0, -12, line('M -5.6 0 C -5.2 3.8 -1.1 3.9 0 .8 C 1.1 3.9 5.2 3.8 5.6 0', 2.4))], motion: (t) => ({ pitch: nod(t) * 0.7, lean: nod(t) * 5 }) },
    deep: { face: [...doze, part(0, -7, `<ellipse rx="3.8" ry="4.6" fill="${MOUTH}" stroke="${INK}" stroke-width="1.8"/>`)], motion: (t) => ({ pitch: 0.5, lean: 9 + wave(t, 1.1, 2), sy: 0.98 + wave(t, 1.1, 0.035) }) },
    startle: LIST.alert,
    cheer: { face: [...cheeks(1.1), ...pair(18, -19, arched, EYE), LIST.hype.face.at(-1)], motion: LIST.hype.motion },
    aside: {
      face: [...pair(18, -18, () => `<path d="M -7 -2 H 7 C 7 6.4 -7 6.4 -7 -2 Z" fill="${LIGHT}"/><circle cx="-2.4" cy="1" r="3" fill="${DARK}"/>${line('M -7.6 -2.2 H 7.6', 3)}`, EYE), part(0, -8, line('M -5 .8 L 5 -.8', 2.6))],
      motion: (t) => ({ yaw: -0.35 + wave(t, 1.3, 0.12), lean: -5 }),
    },
  };

  const byState = Object.fromEntries(Object.entries(LIST).filter(([, item]) => item.state).map(([id, item]) => [item.state, id]));
  function resolve(name) {
    const id = Object.hasOwn(LIST, name) ? name : byState[name];
    if (!id) throw new Error(`Unknown expression or state: ${name}`);
    return id;
  }

  root.EXPRESSIONS = { LIST, MOON, resolve };
})(window);

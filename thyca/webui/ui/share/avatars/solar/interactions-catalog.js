(function (root) {
  'use strict';

  const PROJECTILE_SVGS = {
    comet:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 56" width="76" height="44">' +
      '<path fill="#60B6FF" fill-opacity="0.65" stroke="none" d="M 60 28 L 4 12 L 24 24 L 2 30 L 26 34 L 8 46 Z"/>' +
      '<path fill="#BAE6FD" fill-opacity="0.82" stroke="none" d="M 62 28 L 16 18 L 30 27 L 14 34 L 32 36 Z"/>' +
      '<path fill="none" stroke="#2B9DFF" stroke-width="2.0" stroke-linecap="round" d="M 52 21 L 14 14 M 50 35 L 18 42"/>' +
      '<path fill="#F0F4F7" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M 62 17 C 66 15.8, 72 15.8, 75 17 L 79 13.5 L 80 18.5 A 12 12 0 1 1 58 20 L 58 14.5 L 62 17 Z"/>' +
      '<circle cx="74" cy="26" r="1.7" fill="#231F1D" stroke="none"/>' +
      '<circle cx="66" cy="26" r="1.7" fill="#231F1D" stroke="none"/>' +
      '<path fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 68 30 Q 70.5 33, 73 30"/>' +
      '</svg>',
    'solar-wave':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 72 72" width="58" height="58">' +
      '<path fill="none" stroke="#FF9F2E" stroke-opacity="0.52" stroke-width="7.5" stroke-linecap="round" d="M 22 10 Q 56 36, 22 62"/>' +
      '<path fill="none" stroke="#FDE047" stroke-width="3.2" stroke-linecap="round" d="M 28 14 Q 58 36, 28 58"/>' +
      '<path fill="none" stroke="#EA580C" stroke-width="2.2" stroke-linecap="round" d="M 16 20 Q 42 36, 16 52"/>' +
      '</svg>',
    'ice-crystal':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="28" height="28">' +
      '<path fill="#E0F7FF" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 20 4 L 33 17 L 20 36 L 7 17 Z"/>' +
      '<path fill="#7DD3FC" stroke="none" d="M 20 4 L 33 17 L 20 36 Z"/>' +
      '<path fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 20 4 L 33 17 L 20 36 L 7 17 Z"/>' +
      '</svg>',
    'stink-cloud':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 48" width="52" height="39">' +
      '<path fill="#A3D966" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 16 36 C 9 36, 6 29, 10 24 C 8 17, 15 12, 22 15 C 26 9, 37 9, 41 15 C 49 13, 55 20, 52 27 C 56 33, 50 39, 43 37 C 37 42, 26 42, 21 37 Z"/>' +
      '<path fill="none" stroke="#4D7C0F" stroke-width="1.8" stroke-linecap="round" d="M 24 22 C 27 19, 33 20, 32 24 C 31 27, 26 27, 26 24"/>' +
      '<path fill="none" stroke="#3F6212" stroke-width="1.8" stroke-linecap="round" d="M 42 8 Q 44 4, 42 2 M 48 11 Q 50 7, 48 5"/>' +
      '</svg>',
    diamond:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 44" width="32" height="32">' +
      '<path fill="#BAE6FD" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 12 8 L 32 8 L 39 18 L 22 38 L 5 18 Z"/>' +
      '<path fill="#E0FDFF" stroke="none" d="M 12 8 L 32 8 L 28 18 L 16 18 Z"/>' +
      '<path fill="none" stroke="#0284C7" stroke-width="1.4" stroke-linecap="round" d="M 5 18 L 39 18 M 16 18 L 22 38 L 28 18"/>' +
      '<path fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 12 8 L 32 8 L 39 18 L 22 38 L 5 18 Z"/>' +
      '</svg>',
    'wind-gust':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 76 44" width="62" height="36">' +
      '<path fill="none" stroke="#67E8F9" stroke-width="4.2" stroke-linecap="round" d="M 6 14 Q 36 8, 62 14 C 70 16, 68 24, 60 22"/>' +
      '<path fill="none" stroke="#0EA5E9" stroke-width="2.6" stroke-linecap="round" d="M 12 26 Q 42 24, 68 28"/>' +
      '<path fill="none" stroke="#BAE6FD" stroke-width="2.4" stroke-linecap="round" d="M 18 36 Q 40 34, 56 38"/>' +
      '</svg>',
    'heat-wave':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 48" width="50" height="38">' +
      '<path fill="none" stroke="#FB923C" stroke-width="3.6" stroke-linecap="round" d="M 10 14 Q 20 8, 30 14 T 50 14"/>' +
      '<path fill="none" stroke="#FACC15" stroke-width="3.2" stroke-linecap="round" d="M 14 25 Q 24 19, 34 25 T 54 25"/>' +
      '<path fill="none" stroke="#F97316" stroke-width="2.8" stroke-linecap="round" d="M 10 36 Q 20 30, 30 36 T 50 36"/>' +
      '</svg>',
    'dust-gust':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 68 44" width="54" height="36">' +
      '<path fill="none" stroke="#F7A866" stroke-width="4.4" stroke-linecap="round" d="M 8 24 C 22 12, 42 12, 58 20 C 64 23, 60 32, 50 30"/>' +
      '<path fill="none" stroke="#EA580C" stroke-width="2.0" stroke-linecap="round" d="M 14 31 C 28 24, 42 26, 54 34"/>' +
      '<circle cx="24" cy="14" r="2.2" fill="#D97A4A" stroke="#231F1D" stroke-width="1.2"/>' +
      '<circle cx="48" cy="12" r="1.9" fill="#FAD49B" stroke="#231F1D" stroke-width="1.2"/>' +
      '</svg>',
    'speed-bolt':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 84 36" width="68" height="29">' +
      '<path fill="none" stroke="#FF9F2E" stroke-opacity="0.72" stroke-width="5.2" stroke-linecap="round" d="M 6 18 L 66 18"/>' +
      '<path fill="none" stroke="#FFE066" stroke-width="2.6" stroke-linecap="round" d="M 16 11 L 58 11 M 22 25 L 60 25"/>' +
      '<circle cx="70" cy="18" r="6.2" fill="#FFF6C7" stroke="#EA580C" stroke-width="2.2"/>' +
      '</svg>',
    'radio-ping':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 56" width="44" height="44">' +
      '<circle cx="14" cy="28" r="4.2" fill="#38BDF8" stroke="#231F1D" stroke-width="2.0"/>' +
      '<path fill="none" stroke="#0284C7" stroke-width="2.6" stroke-linecap="round" d="M 24 18 A 14 14 0 0 1 24 38"/>' +
      '<path fill="none" stroke="#38BDF8" stroke-width="2.4" stroke-linecap="round" d="M 34 11 A 23 23 0 0 1 34 45"/>' +
      '</svg>',
    'radio-pong':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 56" width="44" height="44">' +
      '<circle cx="14" cy="28" r="4.2" fill="#34D399" stroke="#231F1D" stroke-width="2.0"/>' +
      '<path fill="none" stroke="#059669" stroke-width="2.6" stroke-linecap="round" d="M 24 18 A 14 14 0 0 1 24 38"/>' +
      '<path fill="none" stroke="#34D399" stroke-width="2.4" stroke-linecap="round" d="M 34 11 A 23 23 0 0 1 34 45"/>' +
      '</svg>',
    heart:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 44" width="36" height="33">' +
      '<path fill="#F497B6" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M 24 14 C 19 6, 7 8, 7 18 C 7 27, 17 34, 24 38 C 31 34, 41 27, 41 18 C 41 8, 29 6, 24 14 Z"/>' +
      '<path fill="#FBCFE8" stroke="none" d="M 14 15 C 12 17, 12 20, 14 22 C 15 19, 16 17, 18 15 Z"/>' +
      '</svg>',
    'mini-heart':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 26" width="22" height="20">' +
      '<path fill="#F472B6" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 14 8 C 11 3.5, 4 4.5, 4 10.5 C 4 16, 10 20, 14 22.5 C 18 20, 24 16, 24 10.5 C 24 4.5, 17 3.5, 14 8 Z"/>' +
      '<path fill="#FBCFE8" stroke="none" d="M 8.5 8.8 C 7.5 10, 7.5 11.6, 8.6 12.6 C 9.2 11.1, 9.8 9.9, 10.8 8.8 Z"/>' +
      '</svg>',
    burst:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="84" height="84">' +
      '<path fill="#FDE047" stroke="#231F1D" stroke-width="2.6" stroke-linejoin="round" d="M 48 6 L 57 30 L 82 18 L 68 41 L 92 52 L 66 59 L 76 84 L 51 69 L 38 90 L 35 64 L 10 70 L 27 49 L 8 31 L 34 33 Z"/>' +
      '<path fill="#FB923C" stroke="none" d="M 48 22 L 54 37 L 70 30 L 60 45 L 74 52 L 58 56 L 63 70 L 49 60 L 40 72 L 39 57 L 24 60 L 35 48 L 24 37 L 40 39 Z"/>' +
      '</svg>',
    steam:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 56" width="52" height="46">' +
      '<path fill="none" stroke="#9CA3AF" stroke-opacity="0.78" stroke-width="3.2" stroke-linecap="round" d="M 18 48 C 12 38, 22 30, 16 20 C 12 14, 18 8, 22 6"/>' +
      '<path fill="none" stroke="#D1D5DB" stroke-opacity="0.86" stroke-width="3.6" stroke-linecap="round" d="M 34 50 C 40 38, 28 28, 34 16 C 38 10, 34 5, 30 4"/>' +
      '<path fill="none" stroke="#9CA3AF" stroke-opacity="0.72" stroke-width="2.8" stroke-linecap="round" d="M 48 46 C 44 37, 52 29, 46 19"/>' +
      '</svg>',
    'phobos-crack':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 88 64" width="78" height="56">' +
      '<path fill="#C4B5A5" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 14 34 C 12 22, 22 14, 34 16 L 39 26 L 33 35 L 38 46 C 26 50, 16 44, 14 34 Z"/>' +
      '<path fill="#9E8E7E" stroke="none" d="M 16 36 C 20 43, 28 46, 36 45 L 32 36 C 25 38, 20 38, 16 36 Z"/>' +
      '<circle cx="24" cy="27" r="3.4" fill="#8C7B6B" stroke="none"/>' +
      '<path fill="#B8A898" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 52 15 C 65 14, 75 23, 73 36 C 71 46, 61 50, 50 47 L 55 36 L 49 26 Z"/>' +
      '<path fill="#8F7E6E" stroke="none" d="M 51 45 C 60 48, 69 44, 71 36 C 65 40, 58 42, 51 45 Z"/>' +
      '<circle cx="62" cy="31" r="2.6" fill="#7D6C5C" stroke="none"/>' +
      '<path fill="none" stroke="#F97316" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" d="M 44 10 L 47 22 L 41 32 L 46 42 L 43 54"/>' +
      '<path fill="none" stroke="#FDE047" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M 44 10 L 47 22 L 41 32 L 46 42 L 43 54"/>' +
      '<path fill="#D97A4A" stroke="#231F1D" stroke-width="1.3" stroke-linejoin="round" d="M 39 10 L 42 7 L 44 11 Z"/>' +
      '<path fill="#C4B5A5" stroke="#231F1D" stroke-width="1.3" stroke-linejoin="round" d="M 47 52 L 52 50 L 50 56 Z"/>' +
      '<circle cx="34" cy="54" r="2.1" fill="#D97A4A" stroke="#231F1D" stroke-width="1.2"/>' +
      '<circle cx="56" cy="11" r="1.9" fill="#E39C6B" stroke="#231F1D" stroke-width="1.2"/>' +
      '</svg>',
  };

  const INTERACTION_CATALOG = {
    'sun/solar-flare': {
      id: 'sun/solar-flare',
      source: 'sun',
      targetMode: 'multi',
      weight: 1.2,
      labelVi: 'Bão Mặt Trời (CME)',
      tone: 'sun',
      sourceCallout: 'BÃO MẶT TRỜI!',
      sourceExpr: 'sun/flare',
      projectile: 'solar-wave',
      durationMs: 3600,
    },
    'jupiter/comet-throw': {
      id: 'jupiter/comet-throw',
      source: 'jupiter',
      targetMode: 'other',
      weight: 1.6,
      labelVi: 'Sao Mộc ném Sao Chổi',
      tone: 'hot',
      sourceCallout: 'NÉM NÈ!',
      sourceExpr: 'jupiter/slingshot',
      projectile: 'comet',
      durationMs: 4400,
    },
    'saturn/ice-shower': {
      id: 'saturn/ice-shower',
      source: 'saturn',
      targetMode: 'other',
      weight: 1.0,
      labelVi: 'Sao Thổ tung mưa băng',
      tone: 'cool',
      sourceCallout: 'TUNG BĂNG!',
      sourceExpr: 'saturn/icy-rings',
      projectile: 'ice-crystal',
      projectileCount: 3,
      targetExpr: 'hype',
      targetImpact: 'frozen',
      targetCallout: 'LẠNH QUÁ!',
      durationMs: 3000,
    },
    'uranus/stink-drift': {
      id: 'uranus/stink-drift',
      source: 'uranus',
      targetMode: 'other',
      weight: 1.1,
      labelVi: 'Thiên Vương xì khí H₂S',
      tone: 'stink',
      sourceCallout: 'PFFT...',
      sourceExpr: 'uranus/stink-puff',
      projectile: 'stink-cloud',
      targetExpr: 'angry',
      targetImpact: 'stink',
      targetCallout: 'ÚI MÙI GÌ?!',
      durationMs: 3300,
    },
    'neptune/supersonic-gust': {
      id: 'neptune/supersonic-gust',
      source: 'neptune',
      targetMode: 'other',
      weight: 0.85,
      labelVi: 'Hải Vương thổi gió siêu thanh',
      tone: 'cool',
      sourceCallout: 'VÙÙÙ!',
      sourceExpr: 'neptune/supersonic',
      projectile: 'wind-gust',
      targetExpr: 'hype',
      targetImpact: 'dizzy',
      targetCallout: 'BAY MẤT!!',
      durationMs: 2800,
    },
    'neptune/diamond-gift': {
      id: 'neptune/diamond-gift',
      source: 'neptune',
      targetMode: 'other',
      weight: 0.85,
      labelVi: 'Hải Vương rải mưa kim cương',
      tone: 'cool',
      sourceCallout: 'TẶNG KIM CƯƠNG!',
      sourceExpr: 'neptune/diamond-rain',
      projectile: 'diamond',
      projectileCount: 2,
      targetExpr: 'love',
      targetImpact: 'love',
      targetCallout: 'LẤP LÁNH!',
      durationMs: 3100,
    },
    'venus/sauna-wave': {
      id: 'venus/sauna-wave',
      source: 'venus',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Sao Kim phả sóng nhiệt',
      tone: 'hot',
      sourceCallout: 'HƠI NÓNG!',
      sourceExpr: 'venus/sauna-diva',
      projectile: 'heat-wave',
      targetExpr: 'confused',
      targetImpact: 'warm',
      targetCallout: 'NÓNG BỪNG!',
      durationMs: 3000,
    },
    'mars/dust-gust': {
      id: 'mars/dust-gust',
      source: 'mars',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Sao Hỏa thổi bão bụi',
      tone: 'sun',
      sourceCallout: 'BÃO BỤI!',
      sourceExpr: 'mars/dust-storm',
      projectile: 'dust-gust',
      targetExpr: 'hype',
      targetImpact: 'dizzy',
      targetCallout: 'HẮT XÌ!',
      durationMs: 2900,
    },
    'mars/phobos-ring': {
      id: 'mars/phobos-ring',
      source: 'mars',
      targetMode: 'other',
      weight: 1.15,
      labelVi: 'Sao Hỏa xé Phobos làm nhẫn (Roche)',
      tone: 'sun',
      sourceCallout: 'TA CŨNG MUỐN NHẪN!!',
      sourceExpr: 'alert',
      projectile: 'phobos-crack',
      durationMs: 8200,
    },
    'mercury/speed-flyby': {
      id: 'mercury/speed-flyby',
      source: 'mercury',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Sao Thủy lao vèo siêu tốc',
      tone: 'sun',
      sourceCallout: 'VÈO!!',
      sourceExpr: 'mercury/speed-orbit',
      projectile: 'speed-bolt',
      targetExpr: 'confused',
      targetImpact: 'dizzy',
      targetCallout: 'CHÓNG MẶT!',
      durationMs: 2700,
    },
    'earth/satellite-ping': {
      id: 'earth/satellite-ping',
      source: 'earth',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Trái Đất gửi PING — PONG',
      tone: 'cool',
      sourceCallout: 'PING!',
      sourceExpr: 'earth/satellite-swarm',
      projectile: 'radio-ping',
      targetExpr: 'alert',
      targetExprFollowup: 'happy',
      targetImpact: 'shielded',
      targetCallout: 'PONG!',
      returnProjectile: 'radio-ping',
      sourceReturnExpr: 'excited',
      sourceReturnImpact: 'shielded',
      durationMs: 3000,
    },
    'earth/blood-eclipse': {
      id: 'earth/blood-eclipse',
      source: 'earth',
      targetMode: 'self',
      weight: 0.85,
      labelVi: 'Trái Đất & Trăng Máu Nguyệt Thực',
      tone: 'hot',
      sourceCallout: 'TRĂNG MÁU NGẦU!',
      sourceExpr: 'excited',
      moonMood: 'blood',
      durationMs: 3400,
    },
    'earth/cozy-tide': {
      id: 'earth/cozy-tide',
      source: 'earth',
      targetMode: 'self',
      weight: 0.75,
      labelVi: 'Trái Đất & Trăng Ngủ Thủy Triều',
      tone: 'cool',
      sourceCallout: 'NGỦ NGON...',
      sourceExpr: 'sleep',
      moonMood: 'cozy',
      durationMs: 3600,
    },
    'pluto/heart-pulse': {
      id: 'pluto/heart-pulse',
      source: 'pluto',
      targetMode: 'other',
      weight: 1.0,
      labelVi: 'Diêm Vương bắn trái tim',
      tone: 'love',
      sourceCallout: 'TẶNG TIM ♥',
      sourceExpr: 'pluto/heart-glow',
      projectile: 'heart',
      targetExpr: 'love',
      targetImpact: 'love',
      targetCallout: 'YÊU QUÁ ♥',
      durationMs: 3000,
    },
    'moons/flex-off': {
      id: 'moons/flex-off',
      source: 'jupiter',
      targetMode: 'multi',
      weight: 1.05,
      labelVi: 'Khoe Mặt Trăng vs Bộ Đôi 0 Trăng',
      tone: 'sun',
      sourceCallout: '95 MẶT TRĂNG NÈ! 👑',
      sourceExpr: 'smug',
      durationMs: 5400,
    },
    'sun/total-eclipse': {
      id: 'sun/total-eclipse',
      source: 'sun',
      targetMode: 'multi',
      weight: 0.95,
      labelVi: 'Nhật Thực Toàn Hệ (Diamond Ring)',
      tone: 'sun',
      sourceCallout: 'NHẬT THỰC KIM CƯƠNG! ✨',
      sourceExpr: 'sun/diamond-eclipse',
      durationMs: 5200,
    },
    'idle/yawn-chain': {
      id: 'idle/yawn-chain',
      source: 'uranus',
      targetMode: 'multi',
      weight: 0.9,
      labelVi: 'Ngáp Lây Toàn Hệ',
      tone: 'cool',
      sourceCallout: 'NGÁP... 🥱',
      sourceExpr: 'sleep',
      durationMs: 4800,
    },
  };

  const INTERACTION_IDS = Object.keys(INTERACTION_CATALOG);
  const ICE_PLANETS = ['uranus', 'neptune', 'pluto'];
  const HOT_BODIES = ['sun', 'mercury', 'venus'];
  const MOON_PLANETS = ['earth', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto'];
  const MOONLESS_PLANETS = ['mercury', 'venus'];
  const MOON_FLEX_CALLOUTS = {
    earth: 'TRĂNG TO NHẤT! 🌙',
    mars: '2 TRĂNG ĐÔI NÈ! 🌑',
    jupiter: '95 MẶT TRĂNG NÈ! 👑',
    saturn: 'TA 146 MẶT TRĂNG! ✨',
    uranus: '28 MẶT TRĂNG NÈ! ❄️',
    neptune: '16 MẶT TRĂNG NÈ! 🌊',
    pluto: '5 TRĂNG CÙNG CHARON! ♥',
  };
  root.SolarInteractionsCatalog = {
    PROJECTILE_SVGS: PROJECTILE_SVGS,
    INTERACTION_CATALOG: INTERACTION_CATALOG,
    INTERACTION_IDS: INTERACTION_IDS,
    ICE_PLANETS: ICE_PLANETS,
    HOT_BODIES: HOT_BODIES,
    MOON_PLANETS: MOON_PLANETS,
    MOONLESS_PLANETS: MOONLESS_PLANETS,
    MOON_FLEX_CALLOUTS: MOON_FLEX_CALLOUTS,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

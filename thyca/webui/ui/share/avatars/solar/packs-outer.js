(function (root) {
  'use strict';
  root.SolarPlanetPacks = root.SolarPlanetPacks || {};
  const packs = [
  (function () {
  return {
    planet: 'jupiter',
    primary: 'jupiter/slingshot',
    alt: 'jupiter/bruised',
    expressions: {
      'jupiter/slingshot': {
        id: 'jupiter/slingshot',
        planet: 'jupiter',
        label: 'Asteroid Slingshot',
        labelVi: 'Ná Trọng Lực Ném Đá',
        astronomyNote: 'Sao Mộc nặng hơn 2 lần toàn bộ hành tinh khác cộng lại, thường hút hoặc hất văng tiểu hành tinh đi khắp hệ',
        backMarkup: '',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.0" cy="5.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.46" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.0" cy="5.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.46" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.5 -9.0 Q -18.5 -9.8, -12.0 -6.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 12.2 -9.6 Q 18.6 -14.4, 24.8 -10.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M -24.0 -4.2 L -12.0 -1.8 C -12.2 2.8, -15.0 5.0, -18.2 4.8 C -21.6 4.6, -24.0 1.6, -24.0 -4.2 Z"/>' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M -19.2 -3.2 L -12.6 -1.9 C -12.8 2.0, -14.4 4.0, -16.4 3.9 C -18.4 3.8, -19.4 1.2, -19.2 -3.2 Z"/>' +
          '<circle class="face-highlight" cx="-16.4" cy="-0.3" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -24.0 -4.2 C -24.0 1.6, -21.6 4.6, -18.2 4.8 C -15.0 5.0, -12.2 2.8, -12.0 -1.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M -25.0 -4.4 L -11.2 -1.7"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 12.0 -2.2 L 24.0 -4.8 C 24.2 1.4, 21.6 4.8, 18.2 5.0 C 14.8 5.2, 12.0 2.6, 12.0 -2.2 Z"/>' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M 16.4 -3.2 L 23.0 -4.6 C 23.2 0.4, 21.8 3.4, 19.6 3.6 C 17.6 3.8, 16.2 1.2, 16.4 -3.2 Z"/>' +
          '<circle class="face-highlight" cx="19.8" cy="-1.2" r="1.3" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 12.0 -2.2 C 12.0 2.6, 14.8 5.2, 18.2 5.0 C 21.6 4.8, 24.2 1.4, 24.0 -4.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M 11.2 -2.0 L 25.0 -5.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.5">' +
          '<path class="face-teeth" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -8.6 6.2 C -2.2 7.4, 4.4 6.4, 11.0 2.0 C 9.8 8.6, 4.2 11.4, -1.6 11.0 C -5.8 10.7, -8.2 8.6, -8.6 6.2 Z"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.5" stroke-linecap="round" d="M 1.6 6.2 L 2.4 10.6"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 11.6 0.8 C 12.8 1.4, 13.0 2.6, 12.2 3.6"/>' +
          '</g>',
        overlayMarkup: '',
        orbits: [
          {
            id: 'asteroid',
            radius: 82,
            inclinationDeg: 58,
            tiltDeg: -42,
            eccentricity: 0.22,
            speed: 1.25,
            phaseDeg: 28,
            depthScale: 0.25,
            alignTangent: true,
            trackEye: true,
            markup:
              '<path class="jupiter-sling-trail" fill="none" stroke="#F59E0B" stroke-opacity="0.72" stroke-width="2.6" stroke-linecap="round" d="M -9.5 -3.4 Q -17.0 -4.8, -24.5 -2.2"/>' +
              '<path class="jupiter-sling-trail" fill="none" stroke="#FBBF24" stroke-opacity="0.64" stroke-width="2.0" stroke-linecap="round" d="M -9.2 3.2 Q -15.8 4.6, -21.8 2.4"/>' +
              '<path class="jupiter-sling-whoosh char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-opacity="0.72" stroke-width="1.6" stroke-linecap="round" d="M -11.5 -7.0 Q -18.5 -8.8, -25.0 -6.4"/>' +
              '<circle class="jupiter-pebble char-micro" cx="-16.5" cy="0.2" r="1.5" fill="#C7BCB2" stroke="#231F1D" stroke-width="1.2"/>' +
              '<circle class="jupiter-pebble char-micro" cx="-22.8" cy="-4.5" r="1.15" fill="#FBBF24" stroke="none"/>' +
              '<path class="jupiter-asteroid-base" fill="#B6A89C" stroke="none" d="M 0.00 -10.30 C 3.38 -9.89, 6.56 -8.70, 8.60 -6.50 C 10.51 -4.45, 10.88 -1.16, 10.40 2.00 C 9.89 5.36, 6.17 8.50, 3.30 10.50 C 0.67 12.33, -4.05 9.95, -7.00 8.70 C -9.76 7.53, -9.76 2.44, -10.40 -0.70 C -11.08 -4.03, -9.05 -6.52, -6.80 -8.50 C -4.40 -10.61, -3.48 -10.72, 0.00 -10.30 Z"/>' +
              '<path class="jupiter-asteroid-shade" fill="#8A7C72" stroke="none" d="M 10.20 1.30 C 9.60 5.30, 6.10 8.40, 3.20 10.20 C 0.80 11.70, -2.80 10.30, -5.40 8.90 C 0.20 7.90, 5.80 5.10, 10.20 1.30 Z"/>' +
              '<path class="jupiter-asteroid-hi" fill="#DCD2C8" fill-opacity="0.86" stroke="none" d="M -7.80 -6.50 C -5.20 -8.90, -2.00 -9.70, 2.20 -9.00 C -1.80 -7.60, -5.00 -6.40, -7.80 -6.50 Z"/>' +
              '<ellipse class="jupiter-asteroid-crater" cx="0.0" cy="-3.7" rx="3.2" ry="2.2" transform="rotate(-14 0 -3.7)" fill="#8A7C72" stroke="#5E544C" stroke-width="1.2"/>' +
              '<circle class="jupiter-asteroid-crater" cx="6.2" cy="1.9" r="2.1" fill="#8A7C72" stroke="#5E544C" stroke-width="1.1"/>' +
              '<circle class="jupiter-asteroid-crater char-micro" cx="-5.2" cy="-0.3" r="1.4" fill="#8A7C72" stroke="none"/>' +
              '<path class="jupiter-asteroid-outline" fill="none" stroke="#231F1D" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" d="M 0.00 -10.30 C 3.38 -9.89, 6.56 -8.70, 8.60 -6.50 C 10.51 -4.45, 10.88 -1.16, 10.40 2.00 C 9.89 5.36, 6.17 8.50, 3.30 10.50 C 0.67 12.33, -4.05 9.95, -7.00 8.70 C -9.76 7.53, -9.76 2.44, -10.40 -0.70 C -11.08 -4.03, -9.05 -6.52, -6.80 -8.50 C -4.40 -10.61, -3.48 -10.72, 0.00 -10.30 Z"/>',
          },
        ],
        badgeMarkup: '',
      },
      'jupiter/bruised': {
        id: 'jupiter/bruised',
        planet: 'jupiter',
        label: 'Comet Impact Scar',
        labelVi: 'Sẹo Sao Chổi Shoemaker-Levy 9',
        astronomyNote: 'Năm 1994 sao chổi Shoemaker-Levy 9 đâm thẳng vào Sao Mộc để lại chuỗi vết sẹo khổng lồ — tấm khiên hứng đạn cho Trái Đất',
        backMarkup: '',
        surfaceMarkup:
          '<g class="jupiter-bruise-group">' +
          '<path class="jupiter-bruise-halo" fill="#A78BFA" fill-opacity="0.28" stroke="none" d="M 93.96 88.50 C 94.27 91.37, 93.18 94.58, 90.97 96.44 C 88.24 98.74, 84.47 99.86, 80.92 99.47 C 77.57 99.11, 74.51 97.06, 72.41 94.45 C 70.44 92.00, 68.86 88.61, 69.74 85.59 C 70.68 82.39, 73.76 79.91, 76.95 78.91 C 80.90 77.66, 85.52 77.44, 89.14 79.48 C 92.17 81.18, 93.58 85.04, 93.96 88.50 Z"/>' +
          '<path class="jupiter-bruise-core" fill="#7E5AA6" fill-opacity="0.52" stroke="none" d="M 90.84 90.18 C 90.59 92.74, 87.97 94.69, 85.57 95.59 C 82.76 96.64, 79.31 97.01, 76.75 95.44 C 74.42 94.02, 73.12 90.85, 73.41 88.13 C 73.70 85.39, 75.65 82.63, 78.21 81.59 C 80.95 80.47, 84.40 81.00, 86.85 82.67 C 89.24 84.29, 91.12 87.30, 90.84 90.18 Z"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="25.8" cy="4.8" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.42" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.6 -10.2 Q -18.5 -8.2, -12.8 -10.6"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.5" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round" d="M -23.5 -6.2 L -13.5 -1.8 L -23.5 2.6"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -22.6 5.8 Q -18.0 7.6, -13.6 5.6"/>' +
          '</g>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 12.2 -9.4 Q 18.4 -12.4, 24.4 -9.0"/>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="0.5" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 11.8 -3.0 L 24.4 -3.8 C 24.4 1.8, 21.8 4.8, 18.0 4.8 C 14.4 4.8, 11.8 2.0, 11.8 -3.0 Z"/>' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M 16.6 -3.3 L 23.2 -3.7 C 23.2 0.8, 21.6 3.5, 19.6 3.5 C 17.6 3.5, 16.4 0.8, 16.6 -3.3 Z"/>' +
          '<circle class="face-highlight" cx="19.8" cy="-0.8" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 11.8 -3.0 C 11.8 2.0, 14.4 4.8, 18.0 4.8 C 21.8 4.8, 24.4 1.8, 24.4 -3.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M 11.0 -2.9 L 25.2 -3.9"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 6.0 C -1.8 7.0, 4.6 5.6, 11.0 1.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 10.2 -0.2 C 11.8 0.4, 12.2 1.8, 11.4 3.0"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.5" stroke-linecap="round" d="M -2.2 10.2 Q 0.4 10.8, 2.8 10.0"/>' +
          '</g>',
        overlayMarkup:
          '<g class="jupiter-bandaid-group">' +
          '<path class="jupiter-bandaid-back" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 118.58 62.48 L 133.22 70.93 C 135.04 71.98, 135.66 74.31, 134.61 76.12 C 133.56 77.94, 131.24 78.57, 129.42 77.52 L 114.78 69.07 C 112.96 68.02, 112.34 65.69, 113.39 63.88 C 114.44 62.06, 116.76 61.43, 118.58 62.48 Z"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="116.4" cy="65.6" r="0.7" fill="#C8BDAE"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="131.6" cy="74.4" r="0.7" fill="#C8BDAE"/>' +
          '<path class="jupiter-bandaid-front" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 114.31 70.85 L 130.12 62.44 C 131.97 61.46, 134.27 62.16, 135.26 64.01 C 136.24 65.87, 135.54 68.17, 133.69 69.15 L 117.88 77.56 C 116.03 78.54, 113.73 77.84, 112.74 75.99 C 111.76 74.13, 112.46 71.83, 114.31 70.85 Z"/>' +
          '<path class="jupiter-bandaid-pad" fill="#E2D6C3" stroke="none" d="M 121.84 67.64 L 123.25 66.89 C 124.76 66.08, 126.64 66.66, 127.44 68.17 C 128.25 69.68, 127.67 71.56, 126.16 72.36 L 124.75 73.11 C 123.24 73.92, 121.36 73.34, 120.56 71.83 C 119.75 70.32, 120.33 68.44, 121.84 67.64 Z"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="115.6" cy="74.4" r="0.7" fill="#C8BDAE"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="132.4" cy="65.6" r="0.7" fill="#C8BDAE"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="123.2" cy="68.8" r="0.6" fill="#A69986"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="125.4" cy="69.8" r="0.6" fill="#A69986"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="122.6" cy="70.8" r="0.6" fill="#A69986"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="124.8" cy="71.6" r="0.6" fill="#A69986"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'saturn',
    primary: 'saturn/icy-rings',
    alt: 'saturn/hexagon',
    expressions: {
      'saturn/icy-rings': {
        id: 'saturn/icy-rings',
        planet: 'saturn',
        label: 'Icy Crystal Rings & Moons',
        labelVi: 'Vành Đai Băng & Mặt Trăng',
        astronomyNote: 'Vành đai Sao Thổ cấu tạo từ hàng tỷ mảnh băng tinh thể lấp lánh, cùng mặt trăng Titan vàng cam và Enceladus băng xanh xoay quanh',
        backMarkup:
          '<g class="saturn-ring-glimmer">' +
          '<path class="saturn-ring-aura-back" fill="none" stroke="#93E5FF" stroke-width="10.0" stroke-opacity="0.30" stroke-linecap="round" stroke-linejoin="round" d="M 28.42 140.50 A 79 19.38 -26.7 0 1 169.58 69.50"/>' +
          '<path class="saturn-ring-gold-back" fill="none" stroke="#FDE68A" stroke-width="4.5" stroke-opacity="0.40" stroke-linecap="round" stroke-linejoin="round" d="M 28.42 140.50 A 79 19.38 -26.7 0 1 169.58 69.50"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="saturn-ring-shine char-micro" fill="#E0F7FF" fill-opacity="0.22" stroke="none" d="M 42.0 101.0 C 68.0 99.5, 102.0 102.5, 134.0 100.0 C 146.0 99.0, 153.0 100.0, 158.0 101.5 L 158.0 110.5 C 134.0 108.5, 102.0 111.0, 72.0 109.5 C 56.0 108.5, 46.0 109.5, 42.0 110.5 Z"/>' +
          '<path class="saturn-ring-shine char-micro" fill="#E0F7FF" fill-opacity="0.22" stroke="none" d="M 44.0 131.0 C 70.0 129.5, 104.0 132.5, 136.0 130.0 C 146.0 129.2, 153.0 130.2, 158.0 131.2 L 158.0 138.5 C 134.0 137.0, 102.0 139.2, 72.0 137.8 C 58.0 137.0, 48.0 137.8, 44.0 138.5 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="4.2" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.54" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="4.2" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.54" stroke="none"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.4" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -24.0 0.2 C -21.4 -6.0, -15.4 -6.0, -12.8 0.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -24.6 1.6 Q -26.8 0.8, -28.0 -0.8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.4" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 12.8 0.2 C 15.4 -6.0, 21.4 -6.0, 24.0 0.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 24.6 1.6 Q 26.8 0.8, 28.0 -0.8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.5">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 2.2 C -6.6 7.0, -1.3 7.0, 0 3.0 C 1.3 7.0, 6.6 7.0, 7.6 2.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="saturn-ring-glimmer">' +
          '<path class="saturn-ring-aura-front" fill="none" stroke="#93E5FF" stroke-width="8.5" stroke-opacity="0.26" stroke-linecap="round" stroke-linejoin="round" d="M 169.58 69.50 A 79 19.38 -26.7 0 1 28.42 140.50"/>' +
          '<path class="saturn-ring-sheen" fill="none" stroke="#FFFDF8" stroke-width="1.8" stroke-opacity="0.90" stroke-linecap="round" d="M 174.96 70.02 A 84.4 20.71 -26.7 0 1 171.67 77.88"/>' +
          '<path class="saturn-ring-sheen" fill="none" stroke="#FFFDF8" stroke-width="1.8" stroke-opacity="0.90" stroke-linecap="round" d="M 148.88 99.13 A 84.4 20.71 -26.7 0 1 97.72 128.60"/>' +
          '<path class="saturn-ring-sheen" fill="none" stroke="#FFFDF8" stroke-width="1.8" stroke-opacity="0.90" stroke-linecap="round" d="M 39.99 146.96 A 84.4 20.71 -26.7 0 1 25.63 145.13"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 173.30 71.13 L 179.10 72.69"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 175.42 69.01 L 176.98 74.81"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 178.32 69.79 L 174.08 74.03"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 24.20 146.67 L 29.62 148.13"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 26.18 144.69 L 27.64 150.11"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 28.89 145.42 L 24.93 149.38"/>' +
          '</g>' +
          '<circle class="saturn-ice-bead" cx="173.27" cy="76.43" r="2.3" fill="#93E5FF" stroke="#231F1D" stroke-width="1.7"/>' +
          '<circle class="saturn-ice-glint char-micro" cx="172.57" cy="75.71" r="0.7" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="saturn-ice-bead" cx="26.33" cy="146.43" r="2.2" fill="#E8FBFF" stroke="#231F1D" stroke-width="1.7"/>',
        orbits: [
          {
            id: 'ring-ice-a',
            cx: 99,
            cy: 105,
            radius: 73.5,
            ry: 18.03,
            tiltDeg: -26.7,
            speed: 1.52,
            phaseDeg: 18,
            depthScale: 0.18,
            selfSpinDeg: 45,
            markup:
              '<path class="saturn-ice-chip" fill="#E8FBFF" stroke="none" d="M -2.37 3.45 L -2.42 -1.66 L 2.33 -3.51 L 2.38 1.60 Z"/>' +
              '<path class="saturn-ice-facet char-micro" fill="#93E5FF" stroke="none" d="M -2.37 3.45 L 2.38 1.60 L 2.33 -3.51 Z"/>' +
              '<path class="saturn-ice-outline" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="M -2.37 3.45 L -2.42 -1.66 L 2.33 -3.51 L 2.38 1.60 Z"/>',
          },
          {
            id: 'ring-ice-b',
            cx: 99,
            cy: 105,
            radius: 84.0,
            ry: 20.61,
            tiltDeg: -26.7,
            speed: 1.12,
            phaseDeg: 130,
            depthScale: 0.18,
            selfSpinDeg: -35,
            markup:
              '<path class="saturn-ice-chip" fill="#E8FBFF" stroke="none" d="M -3.91 1.40 L -0.95 -2.77 L 3.99 -1.48 L 1.03 2.69 Z"/>' +
              '<path class="saturn-ice-facet char-micro" fill="#93E5FF" stroke="none" d="M -3.91 1.40 L 1.03 2.69 L 3.99 -1.48 Z"/>' +
              '<path class="saturn-ice-outline" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="M -3.91 1.40 L -0.95 -2.77 L 3.99 -1.48 L 1.03 2.69 Z"/>',
          },
        ],
        badgeMarkup: '',
      },
      'saturn/hexagon': {
        id: 'saturn/hexagon',
        planet: 'saturn',
        label: 'North Pole Hexagon',
        labelVi: 'Bão Lục Giác Cực Bắc',
        astronomyNote: 'Cực Bắc Sao Thổ có dòng tia khí quyển kỳ lạ tạo xoáy bão hình lục giác đều khổng lồ',
        backMarkup: '',
        surfaceMarkup:
          '<path class="saturn-pole-tint char-micro" fill="#BAE6FD" fill-opacity="0.28" stroke="none" d="M 68.0 49.0 L 132.0 49.0 L 132.0 60.0 C 118.0 58.6, 109.0 61.2, 100.0 60.4 C 91.0 59.6, 82.0 61.2, 68.0 59.8 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.44" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.44" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.2 -8.8 Q -18.2 -11.4, -12.4 -8.4"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 12.4 -9.0 Q 18.2 -12.4, 24.2 -9.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M -24.6 -4.0 L -11.8 -2.5 C -12.2 4.8, -24.2 4.8, -24.6 -4.0 Z"/>' +
          '<circle class="face-ink" cx="-17.6" cy="-0.4" r="3.6" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="-18.8" cy="-1.6" r="1.3" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -24.5 -3.8 C -24.0 4.6, -12.4 4.6, -12.0 -2.5"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M -25.6 -4.2 L -11.0 -2.4"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 11.8 -2.5 L 24.6 -4.0 C 24.2 4.8, 12.2 4.8, 11.8 -2.5 Z"/>' +
          '<circle class="face-ink" cx="17.6" cy="-0.4" r="3.6" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="16.4" cy="-1.6" r="1.3" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 12.0 -2.5 C 12.4 4.6, 24.0 4.6, 24.5 -3.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M 11.0 -2.4 L 25.6 -4.2"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 3.4 C -6.2 7.4, -1.3 7.4, 0 3.6 C 1.3 7.6, 6.8 7.6, 9.2 2.4"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M 8.4 1.2 Q 10.0 1.9, 10.4 3.5"/>' +
          '</g>',
        overlayMarkup:
          '<g class="saturn-hex-crown">' +
          '<path class="saturn-hex-facet-left" fill="#BAE6FD" stroke="none" d="M 80.8 35.2 L 90.4 43.6 L 91.4 49.4 L 83.0 42.2 Z"/>' +
          '<path class="saturn-hex-facet-center" fill="#FDE68A" stroke="none" d="M 90.4 43.6 L 109.6 43.6 L 108.6 49.4 Q 100.0 48.8, 91.4 49.4 Z"/>' +
          '<path class="saturn-hex-facet-right" fill="#BAE6FD" stroke="none" d="M 109.6 43.6 L 119.2 35.2 L 117.0 42.2 L 108.6 49.4 Z"/>' +
          '<path class="saturn-hex-top-gold" fill="#FDE68A" stroke="none" d="M 90.4 26.8 L 109.6 26.8 L 119.2 35.2 L 109.6 43.6 L 90.4 43.6 L 80.8 35.2 Z"/>' +
          '<path class="saturn-hex-top-ice" fill="#BAE6FD" stroke="none" d="M 92.8 29.2 L 107.2 29.2 L 114.6 35.2 L 107.2 41.2 L 92.8 41.2 L 85.4 35.2 Z"/>' +
          '<path class="saturn-hex-top-ring char-micro" fill="none" stroke="#FDE68A" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" d="M 95.0 31.2 L 105.0 31.2 L 110.2 35.2 L 105.0 39.2 L 95.0 39.2 L 89.8 35.2 Z"/>' +
          '<path class="saturn-hex-swirl char-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 100.40 35.77 C 100.37 36.04, 99.56 36.35, 98.71 36.13 C 97.86 35.91, 97.25 35.11, 97.99 34.43 C 98.73 33.74, 100.84 33.35, 102.57 33.90 C 104.29 34.45, 105.21 35.95, 103.96 37.15 C 102.72 38.35, 99.34 39.00, 96.60 38.23 C 93.86 37.47, 92.30 35.31, 93.82 33.53"/>' +
          '<path class="saturn-hex-outline" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 90.4 26.8 L 109.6 26.8 L 119.2 35.2 L 109.6 43.6 L 90.4 43.6 L 80.8 35.2 Z"/>' +
          '<path class="saturn-hex-base-outline" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 80.8 35.2 L 83.0 42.2 L 91.4 49.4 Q 100.0 48.8, 108.6 49.4 L 117.0 42.2 L 119.2 35.2"/>' +
          '<path class="saturn-hex-rib char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 90.4 43.6 L 91.4 49.4"/>' +
          '<path class="saturn-hex-rib char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 109.6 43.6 L 108.6 49.4"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 79.4 29.8 Q 76.2 31.8, 76.8 35.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 120.6 29.8 Q 123.8 31.8, 123.2 35.2"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'uranus',
    primary: 'uranus/frozen-roll',
    alt: 'uranus/stink-puff',
    expressions: {
      'uranus/frozen-roll': {
        id: 'uranus/frozen-roll',
        planet: 'uranus',
        label: 'Frozen Roll (-224°C)',
        labelVi: 'Lạnh Cóng Nằm Ngang',
        astronomyNote: 'Thiên Vương Tinh nghiêng trục 98° nằm lăn ngang và giữ kỷ lục lạnh nhất hệ Mặt Trời tới −224°C',
        backMarkup: '',
        surfaceMarkup:
          '<path class="uranus-frost-wash" fill="#E8F8FF" fill-opacity="0.45" stroke="none" d="M 42 40 L 158 40 L 158 160 L 42 160 Z"/>' +
          '<path class="uranus-frost-rim" fill="#99E2FA" fill-opacity="0.30" stroke="none" d="M 118 44 C 138 62, 142 96, 132 126 S 104 154, 72 154 L 72 162 L 158 162 L 158 44 Z"/>' +
          '<g class="uranus-frost-aura">' +
          '<g class="uranus-frost-glint char-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.92" stroke-width="1.7" stroke-linecap="round">' +
          '<path d="M 126.0 64.2 L 126.0 71.8"/>' +
          '<path d="M 122.7 66.1 L 129.3 69.9"/>' +
          '<path d="M 122.7 69.9 L 129.3 66.1"/>' +
          '</g>' +
          '<circle class="uranus-frost-glint char-micro" cx="136.5" cy="87.5" r="1.8" fill="#FFFDF8" fill-opacity="0.90" stroke="none"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.0" cy="5.2" rx="4.4" ry="2.5" fill="#67C9F5" fill-opacity="0.72" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.0" cy="5.2" rx="4.4" ry="2.5" fill="#67C9F5" fill-opacity="0.72" stroke="none"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -23.0 -9.8 Q -18.2 -8.2, -13.6 -9.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 13.6 -9.8 Q 18.2 -8.2, 23.0 -9.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.3" data-eye-cy="-2.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -23.4 -6.4 L -13.2 -2.2 L -23.4 2.0"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.3" data-eye-cy="-2.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 23.4 -6.4 L 13.2 -2.2 L 23.4 2.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -9.0 6.2 C -7.0 3.0, -5.0 3.0, -3.0 6.2 S 1.0 9.4, 3.0 6.2 S 7.0 3.0, 9.0 6.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="uranus-pillow-group">' +
          '<path class="uranus-pillow-fill" fill="#F0FAFF" stroke="none" d="M 34.0 149.0 C 31.0 142.0, 37.0 135.0, 45.0 138.0 C 50.0 132.0, 58.0 132.0, 62.0 137.0 C 68.0 134.0, 75.0 137.0, 77.0 143.0 C 82.0 145.0, 82.0 154.0, 76.0 156.0 C 71.0 163.0, 63.0 163.0, 58.0 160.0 C 52.0 164.0, 43.0 163.0, 38.0 158.0 C 32.0 156.0, 31.0 152.0, 34.0 149.0 Z"/>' +
          '<path class="uranus-pillow-shade" fill="#CBEBFB" stroke="none" d="M 36.0 154.0 C 42.0 157.5, 50.0 158.0, 57.0 155.8 C 64.0 157.8, 72.0 156.5, 77.0 151.5 C 78.5 153.8, 77.5 155.2, 76.0 156.0 C 71.0 163.0, 63.0 163.0, 58.0 160.0 C 52.0 164.0, 43.0 163.0, 38.0 158.0 C 35.5 157.0, 34.8 155.6, 36.0 154.0 Z"/>' +
          '<path class="uranus-pillow-crease char-micro" fill="none" stroke="#99D3EE" stroke-width="1.8" stroke-linecap="round" d="M 41.0 148.5 C 44.0 151.0, 48.0 151.0, 50.8 148.8"/>' +
          '<path class="uranus-pillow-outline" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 34.0 149.0 C 31.0 142.0, 37.0 135.0, 45.0 138.0 C 50.0 132.0, 58.0 132.0, 62.0 137.0 C 68.0 134.0, 75.0 137.0, 77.0 143.0 C 82.0 145.0, 82.0 154.0, 76.0 156.0 C 71.0 163.0, 63.0 163.0, 58.0 160.0 C 52.0 164.0, 43.0 163.0, 38.0 158.0 C 32.0 156.0, 31.0 152.0, 34.0 149.0 Z"/>' +
          '</g>' +
          '<g class="uranus-breath-group">' +
          '<path class="uranus-breath-puff" fill="#E0F7FF" stroke="none" d="M 19.0 101.2 C 15.2 97.4, 21.6 89.8, 27.2 93.4 C 30.8 89.6, 37.2 93.0, 36.0 98.4 C 38.8 102.6, 34.8 108.4, 29.6 106.2 C 25.0 109.8, 19.6 108.4, 19.0 101.2 Z"/>' +
          '<path class="uranus-breath-shade" fill="#BCEBFF" stroke="none" d="M 20.4 103.6 C 23.6 106.0, 27.2 105.8, 29.6 104.0 C 32.0 105.2, 34.6 104.2, 35.8 102.0 C 35.6 105.6, 32.8 107.6, 29.6 106.2 C 25.2 109.6, 20.8 108.4, 20.4 103.6 Z"/>' +
          '<path class="uranus-breath-puff-outline" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 19.0 101.2 C 15.2 97.4, 21.6 89.8, 27.2 93.4 C 30.8 89.6, 37.2 93.0, 36.0 98.4 C 38.8 102.6, 34.8 108.4, 29.6 106.2 C 25.0 109.8, 19.6 108.4, 19.0 101.2 Z"/>' +
          '<path class="uranus-breath-curl char-micro" fill="none" stroke="#7CCDF0" stroke-width="1.8" stroke-linecap="round" d="M 24.4 98.4 C 26.8 96.4, 30.4 97.4, 30.2 100.2 C 30.0 102.4, 27.0 103.0, 26.0 101.4"/>' +
          '<circle class="uranus-breath-dot" cx="41.6" cy="99.6" r="3.0" fill="#E0F7FF" stroke="#231F1D" stroke-width="2.0"/>' +
          '<circle class="uranus-breath-dot-micro char-micro" cx="46.2" cy="99.8" r="1.4" fill="#E0F7FF" stroke="#231F1D" stroke-width="1.5"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 23.6 86.2 C 27.0 84.4, 31.0 84.4, 34.4 86.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 24.0 113.4 C 27.2 115.2, 31.2 115.2, 34.6 113.4"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'uranus/stink-puff': {
        id: 'uranus/stink-puff',
        planet: 'uranus',
        label: 'H2S Stink Cloud',
        labelVi: 'Xì Khí Trứng Thối H₂S',
        astronomyNote: 'Mây tầng trên của Thiên Vương Tinh chứa khí Hydro Sulfua (H₂S) có mùi trứng thối đặc trưng',
        backMarkup: '',
        surfaceMarkup:
          '<ellipse class="uranus-shy-halo" cx="72" cy="79" rx="11" ry="9" fill="#F29CC8" fill-opacity="0.22" stroke="none"/>' +
          '<ellipse class="uranus-shy-halo" cx="72" cy="121" rx="11" ry="9" fill="#F29CC8" fill-opacity="0.22" stroke="none"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-24.8" cy="5.0" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="24.8" cy="5.0" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -27.0 3.6 L -24.8 6.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -23.6 3.6 L -21.4 6.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 23.6 3.6 L 21.4 6.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 27.0 3.6 L 24.8 6.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -22.2 -10.2 Q -17.6 -12.0, -13.2 -9.4"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 13.2 -9.0 Q 17.8 -11.4, 22.4 -9.4"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-17.8" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-ink" cx="-17.8" cy="-2.2" r="3.9" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="-19.2" cy="-3.4" r="1.25" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="17.8" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-ink" cx="17.8" cy="-2.2" r="3.9" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="16.4" cy="-3.4" r="1.25" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M 27.6 -13.4 C 26.2 -10.6, 24.8 -8.6, 24.8 -6.8 C 24.8 -5.1, 26.0 -3.9, 27.6 -3.9 C 29.2 -3.9, 30.4 -5.1, 30.4 -6.8 C 30.4 -8.6, 29.0 -10.6, 27.6 -13.4 Z"/>' +
          '<circle class="face-highlight face-micro" cx="26.6" cy="-7.0" r="0.85" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.4">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 4.4 C -5.0 2.0, -2.6 2.0, 0 4.4 S 5.0 6.8, 7.6 4.4"/>' +
          '</g>',
        overlayMarkup:
          '<g class="uranus-stink-group">' +
          '<ellipse class="uranus-stink-mini" cx="153.5" cy="101.2" rx="3.8" ry="2.9" transform="rotate(-14, 153.5, 101.2)" fill="#B7D67C" stroke="#231F1D" stroke-width="2.1"/>' +
          '<path class="uranus-stink-cloud" fill="#B7D67C" stroke="none" d="M 159.0 100.8 C 159.6 94.0, 161.2 88.2, 165.4 88.8 C 165.8 81.2, 174.6 77.6, 179.6 83.6 C 185.8 83.4, 188.6 92.2, 184.0 97.4 C 185.6 103.6, 179.4 108.6, 173.4 106.0 C 168.4 109.2, 163.8 106.5, 159.0 100.8 Z"/>' +
          '<path class="uranus-stink-shade" fill="#98B85B" stroke="none" d="M 161.0 100.8 C 165.2 103.6, 170.2 103.6, 173.8 101.8 C 177.2 103.8, 181.6 102.6, 183.6 99.6 C 184.0 104.2, 178.6 107.8, 173.4 106.0 C 168.4 109.2, 163.8 106.5, 161.0 100.8 Z"/>' +
          '<path class="uranus-stink-curl" fill="none" stroke="#98B85B" stroke-width="2.6" stroke-linecap="round" d="M 164.0 98.2 C 166.8 92.4, 173.4 89.2, 177.8 91.6 C 181.2 93.4, 180.6 98.4, 176.8 98.8 C 174.0 99.0, 173.2 96.4, 175.0 95.0"/>' +
          '<path class="uranus-stink-outline" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M 159.0 100.8 C 159.6 94.0, 161.2 88.2, 165.4 88.8 C 165.8 81.2, 174.6 77.6, 179.6 83.6 C 185.8 83.4, 188.6 92.2, 184.0 97.4 C 185.6 103.6, 179.4 108.6, 173.4 106.0 C 168.4 109.2, 163.8 106.5, 159.0 100.8 Z"/>' +
          '</g>' +
          '<g class="uranus-stink-wisps">' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 169.4 76.0 C 167.4 71.8, 171.8 68.4, 169.8 64.0"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 178.2 75.8 C 176.6 71.8, 180.8 68.6, 179.0 64.4"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'neptune',
    primary: 'neptune/diamond-rain',
    alt: 'neptune/supersonic',
    expressions: {
      'neptune/diamond-rain': {
        id: 'neptune/diamond-rain',
        planet: 'neptune',
        label: 'Diamond Rain',
        labelVi: 'Đại Gia Mưa Kim Cương',
        astronomyNote: 'Áp suất cực đại sâu trong Hải Vương Tinh ép cacbon thành mưa kim cương rắn rơi lấp lánh',
        backMarkup: '',
        surfaceMarkup:
          '<path class="neptune-gem-sheen char-micro" fill="#99F6FF" fill-opacity="0.22" stroke="none" d="M 48.0 88.0 C 51.0 74.0, 60.0 60.0, 72.0 53.0 C 66.0 62.0, 58.0 74.0, 54.0 88.0 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.4" rx="4.4" ry="2.4" fill="#FF9E94" fill-opacity="0.58" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.4" rx="4.4" ry="2.4" fill="#FF9E94" fill-opacity="0.58" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -23.8 -8.8 Q -17.6 -11.6, -11.8 -8.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 11.6 -9.4 Q 17.8 -13.4, 24.0 -9.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-17.7" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -23.6 -3.2 C -21.4 2.8, -14.0 2.8, -11.8 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.2 -2.4 Q -26.0 -3.2, -27.8 -5.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -22.2 -0.2 Q -24.8 -0.4, -26.6 -1.6"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="17.7" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 11.8 -3.2 C 14.0 2.8, 21.4 2.8, 23.6 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 23.2 -2.4 Q 26.0 -3.2, 27.8 -5.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 22.2 -0.2 Q 24.8 -0.4, 26.6 -1.6"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.5">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -8.4 2.8 C -6.8 7.6, -1.4 7.6, 0 3.2 C 1.4 7.6, 7.0 7.6, 9.2 1.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M 8.6 0.6 Q 10.2 1.4, 10.6 3.0"/>' +
          '</g>',
        overlayMarkup:
          '<g class="neptune-diamond-a">' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 58.31 97.67 L 65.59 96.38 L 69.29 100.69 L 64.28 110.29 L 56.29 102.98 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 58.31 97.67 L 60.39 97.30 L 60.32 102.27 L 56.29 102.98 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 60.39 97.30 L 63.51 96.75 L 65.26 101.40 L 60.32 102.27 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 63.51 96.75 L 65.59 96.38 L 69.29 100.69 L 65.26 101.40 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 65.26 101.40 L 69.29 100.69 L 64.28 110.29 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 56.29 102.98 L 69.29 100.69"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 60.39 97.30 L 60.32 102.27 L 64.28 110.29"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 63.51 96.75 L 65.26 101.40 L 64.28 110.29"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 58.31 97.67 L 65.59 96.38 L 69.29 100.69 L 64.28 110.29 L 56.29 102.98 Z"/>' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 27.44 66.58 L 36.42 64.67 L 41.21 69.86 L 35.41 82.00 L 25.17 73.27 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 27.44 66.58 L 30.01 66.03 L 30.15 72.21 L 25.17 73.27 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 30.01 66.03 L 33.86 65.21 L 36.24 70.91 L 30.15 72.21 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 33.86 65.21 L 36.42 64.67 L 41.21 69.86 L 36.24 70.91 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 36.24 70.91 L 41.21 69.86 L 35.41 82.00 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 25.17 73.27 L 41.21 69.86"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 30.01 66.03 L 30.15 72.21 L 35.41 82.00"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 33.86 65.21 L 36.24 70.91 L 35.41 82.00"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 27.44 66.58 L 36.42 64.67 L 41.21 69.86 L 35.41 82.00 L 25.17 73.27 Z"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 30.2 55.6 L 30.6 60.6"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 35.8 57.0 L 36.2 60.4"/>' +
          '<circle class="neptune-gem-glint char-micro" cx="25.0" cy="63.0" r="1.4" fill="#E0FDFF" stroke="#231F1D" stroke-width="1.2"/>' +
          '</g>' +
          '<g class="neptune-diamond-b">' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 165.51 86.94 L 173.98 89.06 L 175.91 95.52 L 165.87 103.54 L 160.77 91.75 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 165.51 86.94 L 167.93 87.55 L 165.46 92.92 L 160.77 91.75 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 167.93 87.55 L 171.56 88.45 L 171.22 94.35 L 165.46 92.92 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 171.56 88.45 L 173.98 89.06 L 175.91 95.52 L 171.22 94.35 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 171.22 94.35 L 175.91 95.52 L 165.87 103.54 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 160.77 91.75 L 175.91 95.52"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 167.93 87.55 L 165.46 92.92 L 165.87 103.54"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 171.56 88.45 L 171.22 94.35 L 165.87 103.54"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 165.51 86.94 L 173.98 89.06 L 175.91 95.52 L 165.87 103.54 L 160.77 91.75 Z"/>' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 152.06 137.29 L 160.29 135.09 L 164.98 139.70 L 160.23 151.31 L 150.30 143.64 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 152.06 137.29 L 154.41 136.66 L 154.85 142.42 L 150.30 143.64 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 154.41 136.66 L 157.94 135.72 L 160.43 140.92 L 154.85 142.42 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 157.94 135.72 L 160.29 135.09 L 164.98 139.70 L 160.43 140.92 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 160.43 140.92 L 164.98 139.70 L 160.23 151.31 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 150.30 143.64 L 164.98 139.70"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 154.41 136.66 L 154.85 142.42 L 160.23 151.31"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 157.94 135.72 L 160.43 140.92 L 160.23 151.31"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 152.06 137.29 L 160.29 135.09 L 164.98 139.70 L 160.23 151.31 L 150.30 143.64 Z"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 169.4 77.4 L 169.0 82.6"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 174.6 79.4 L 174.2 83.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 155.4 126.8 L 155.8 131.6"/>' +
          '<circle class="neptune-gem-glint char-micro" cx="178.4" cy="86.8" r="1.35" fill="#E0FDFF" stroke="#231F1D" stroke-width="1.2"/>' +
          '<circle class="neptune-gem-glint char-micro" cx="167.2" cy="148.6" r="1.4" fill="#E0FDFF" stroke="#231F1D" stroke-width="1.2"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'neptune/supersonic': {
        id: 'neptune/supersonic',
        planet: 'neptune',
        label: '2,400 km/h Supersonic Wind',
        labelVi: 'Gió Siêu Thanh 2.400 km/h',
        astronomyNote: 'Hải Vương Tinh sở hữu những cơn gió mạnh nhất hệ Mặt Trời đạt tốc độ siêu thanh hơn 2.400 km/h',
        backMarkup:
          '<g class="neptune-wind-back-group">' +
          '<path class="neptune-wind-back" fill="#BAE6FD" fill-opacity="0.72" stroke="none" d="M 142.0 62.0 C 158.0 60.0, 174.0 58.8, 185.0 61.2 C 176.0 65.2, 160.0 66.8, 144.0 68.0 Z"/>' +
          '<path class="neptune-wind-back" fill="#99F6FF" fill-opacity="0.62" stroke="none" d="M 148.0 82.0 C 164.0 80.4, 178.0 80.2, 187.0 83.4 C 177.0 86.8, 163.0 87.6, 150.0 88.4 Z"/>' +
          '<path class="neptune-wind-back" fill="#BAE6FD" fill-opacity="0.68" stroke="none" d="M 136.0 132.0 C 154.0 130.0, 172.0 128.0, 184.0 131.6 C 174.0 135.8, 156.0 137.4, 134.0 138.4 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 14.0 74.0 C 26.0 72.2, 38.0 71.8, 49.0 72.8"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 18.0 91.5 C 28.0 90.2, 37.0 90.0, 45.0 90.8"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 152.0 60.2 C 165.0 58.8, 176.0 58.8, 186.0 61.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 156.0 81.2 C 168.0 80.0, 178.0 80.4, 187.0 83.2"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="neptune-wind-sheen char-micro" fill="#99F6FF" fill-opacity="0.22" stroke="none" d="M 44.0 74.0 C 68.0 72.0, 94.0 73.0, 124.0 71.0 L 130.0 74.8 C 96.0 76.8, 68.0 75.8, 44.0 77.8 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-21.5" cy="4.4" rx="4.0" ry="2.2" fill="#FF9E94" fill-opacity="0.54" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="27.5" cy="4.2" rx="4.2" ry="2.4" fill="#FF9E94" fill-opacity="0.58" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -21.0 -9.6 Q -15.5 -9.0, -10.5 -6.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 26.2 -9.4 Q 20.8 -8.8, 15.8 -6.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-15.2" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" stroke-linejoin="round" d="M -20.5 -6.0 L -10.0 -1.4 L -20.5 3.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -21.8 5.2 Q -17.0 6.6, -12.8 4.8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="21.0" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" stroke-linejoin="round" d="M 26.0 -5.8 L 16.0 -1.4 L 26.0 3.0"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 18.0 5.0 Q 22.0 6.4, 26.4 5.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.8">' +
          '<path class="face-mouth-interior" fill="#3A1F1D" stroke="none" d="M -0.5 3.6 C 2.0 1.4, 8.8 1.2, 11.4 3.4 C 13.6 5.2, 12.6 8.8, 9.2 9.6 C 5.8 10.4, 0.2 9.4, -1.2 7.2 C -2.0 5.8, -1.6 4.5, -0.5 3.6 Z"/>' +
          '<path class="face-tongue" fill="#F27B72" stroke="none" d="M 3.2 8.2 C 5.4 6.2, 9.4 6.2, 10.8 8.0 C 9.0 9.6, 5.2 9.8, 3.2 8.2 Z"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -0.5 3.6 C 2.0 1.4, 8.8 1.2, 11.4 3.4 C 13.6 5.2, 12.6 8.8, 9.2 9.6 C 5.8 10.4, 0.2 9.4, -1.2 7.2 C -2.0 5.8, -1.6 4.5, -0.5 3.6 Z"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M 14.0 4.6 Q 16.0 5.4, 15.2 7.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="neptune-wind-front-group">' +
          '<path class="neptune-wind-ribbon-top" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 15.0 58.6 C 52.0 52.0, 106.0 52.0, 148.0 57.6 C 162.0 59.4, 174.0 61.6, 185.0 64.8 C 172.0 65.2, 157.0 64.0, 143.0 62.2 C 103.0 57.0, 52.0 56.8, 15.0 58.6 Z"/>' +
          '<path class="neptune-wind-ribbon-core char-micro" fill="#67E8F9" fill-opacity="0.58" stroke="none" d="M 32.0 56.8 C 68.0 53.6, 112.0 53.8, 152.0 59.0 C 164.0 60.6, 173.0 62.4, 181.0 64.2 C 169.0 63.8, 157.0 62.4, 145.0 60.8 C 107.0 56.0, 66.0 56.0, 32.0 56.8 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 16.0 55.6 C 34.0 52.8, 52.0 51.8, 68.0 52.2"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 142.0 57.2 C 158.0 58.8, 173.0 61.0, 185.0 64.8 C 188.0 65.8, 187.4 69.2, 183.0 69.4"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 22.0 48.2 C 34.0 46.2, 46.0 46.4, 54.0 49.0 C 57.5 50.2, 56.8 53.6, 53.0 53.6"/>' +
          '<path class="neptune-wind-ribbon-bot" fill="#99F6FF" fill-opacity="0.64" stroke="none" d="M 18.0 133.8 C 56.0 137.0, 108.0 136.4, 154.0 131.6 C 168.0 130.2, 179.0 128.0, 186.0 124.2 C 180.0 131.2, 168.0 135.4, 152.0 137.4 C 106.0 142.8, 54.0 141.4, 18.0 133.8 Z"/>' +
          '<path class="neptune-wind-ribbon-bot-core char-micro" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 38.0 135.8 C 74.0 138.6, 114.0 138.4, 154.0 134.0 C 166.0 132.6, 175.0 130.2, 182.0 127.0 C 174.0 132.2, 163.0 135.0, 150.0 136.6 C 112.0 141.0, 72.0 140.4, 38.0 135.8 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 19.0 134.6 C 32.0 136.8, 46.0 138.4, 60.0 139.2"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 140.0 138.2 C 157.0 136.8, 174.0 132.8, 184.0 126.2 C 187.4 123.8, 185.6 119.6, 181.4 121.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 164.0 95.8 C 173.0 95.6, 180.5 93.4, 184.2 89.2 C 186.6 86.4, 184.0 83.0, 180.8 84.8"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 152.0 145.4 C 163.0 144.4, 172.0 141.8, 177.5 137.4"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 19.0 82.6 L 36.0 81.8"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 22.0 124.8 L 38.0 125.6"/>' +
          '</g>',
        orbits: [
          {
            id: 'ice-jet-north',
            cx: 100,
            cy: 88,
            radius: 74,
            inclinationDeg: 77,
            tiltDeg: -8,
            speed: 2.35,
            phaseDeg: 16,
            depthScale: 0.2,
            markup:
              '<circle class="neptune-ice-grain" cx="0" cy="0" r="2.1" fill="#E0FDFF" stroke="#0E7490" stroke-width="1.3"/>',
          },
          {
            id: 'ice-jet-south',
            cx: 100,
            cy: 116,
            radius: 84,
            inclinationDeg: 74,
            tiltDeg: 9,
            speed: 1.68,
            phaseDeg: 194,
            depthScale: 0.18,
            markup:
              '<circle class="neptune-ice-grain" cx="0" cy="0" r="2.1" fill="#E0FDFF" stroke="#0E7490" stroke-width="1.3"/>',
          },
        ],
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'pluto',
    primary: 'pluto/heart-glow',
    alt: 'pluto/pout-heart',
    expressions: {
      'pluto/heart-glow': {
        id: 'pluto/heart-glow',
        planet: 'pluto',
        label: 'Sputnik Heart Glow',
        labelVi: 'Trái Tim Băng Nitơ',
        astronomyNote: 'Dù là hành tinh lùn xa xôi, Sao Diêm Vương vẫn luôn vui tươi tỏa sáng với sông băng nitơ hình trái tim Sputnik Planitia',
        backMarkup: '',
        surfaceMarkup:
          '<g class="pluto-heart-pulse">' +
          '<path class="pluto-heart-glow" fill="#F7B6C8" fill-opacity="0.32" stroke="none" d="M 122 106.5 C 114 99.5, 99 102.5, 99 113.5 C 99 123, 111.5 133, 122 133 C 132.5 133, 145 123, 145 113.5 C 145 102.5, 130 99.5, 122 106.5 Z"/>' +
          '<path class="pluto-heart-blush" fill="#F7B6C8" fill-opacity="0.58" stroke="none" d="M 122 109 C 115 103, 102 105, 102 114 C 102 122, 113 130, 122 130 C 131 130, 142 122, 142 114 C 142 105, 129 103, 122 109 Z"/>' +
          '<ellipse class="pluto-heart-glint char-micro" cx="113.0" cy="111.5" rx="4.4" ry="2.5" transform="rotate(-22 113.0 111.5)" fill="#FFEAF0" fill-opacity="0.62" stroke="none"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.4" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.4" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M -22.4 -11.0 Q -18.0 -13.4, -13.6 -10.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 13.6 -10.8 Q 18.0 -13.4, 22.4 -11.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="-18.0" cy="-2.2" rx="4.7" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="-19.5" cy="-4.5" r="1.95" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="-16.0" cy="0.5" r="0.95" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="18.0" cy="-2.2" rx="4.7" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="16.5" cy="-4.5" r="1.95" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="20.0" cy="0.5" r="0.95" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -8.0 1.5 C -6.8 6.8, -1.4 6.8, 0 2.0 C 1.4 6.8, 6.8 6.8, 8.0 1.5"/>' +
          '</g>',
        overlayMarkup: '',
        badgeMarkup: '',
      },
      'pluto/pout-heart': {
        id: 'pluto/pout-heart',
        planet: 'pluto',
        label: 'Pouting Dwarf Planet',
        labelVi: 'Dỗi Hành Tinh Lùn',
        astronomyNote: 'Sông băng nitơ hình trái tim (Sputnik Planitia) luôn co giãn nhẹ theo chu kỳ lạnh sâu −230°C ở rìa vành đai Kuiper',
        backMarkup: '',
        surfaceMarkup:
          '<g class="pluto-frost-group">' +
          '<path class="pluto-frost-cap" fill="#CFFAFE" fill-opacity="0.28" stroke="none" d="M 36 42 L 164 42 L 164 68 C 142 56, 118 56, 100 56 C 82 56, 58 56, 36 68 Z"/>' +
          '<path class="pluto-frost-shimmer char-micro" fill="#E0F2FE" fill-opacity="0.52" stroke="none" d="M 53.0 74.0 C 55.6 66.8, 60.4 61.2, 66.2 57.6 C 61.8 63.0, 57.6 68.4, 53.0 74.0 Z"/>' +
          '<path class="pluto-frost-shimmer char-micro" fill="#E0F2FE" fill-opacity="0.52" stroke="none" d="M 147.0 74.0 C 144.4 66.8, 139.6 61.2, 133.8 57.6 C 138.2 63.0, 142.4 68.4, 147.0 74.0 Z"/>' +
          '</g>' +
          '<g class="pluto-heart-pulse">' +
          '<path class="pluto-heart-glow" fill="#F497B6" fill-opacity="0.34" stroke="none" d="M 122 106.5 C 114 99.5, 99 102.5, 99 113.5 C 99 123, 111.5 133, 122 133 C 132.5 133, 145 123, 145 113.5 C 145 102.5, 130 99.5, 122 106.5 Z"/>' +
          '<path class="pluto-heart-vivid" fill="#F497B6" fill-opacity="0.72" stroke="none" d="M 122 109 C 115 103, 102 105, 102 114 C 102 122, 113 130, 122 130 C 131 130, 142 122, 142 114 C 142 105, 129 103, 122 109 Z"/>' +
          '<path class="pluto-heart-core" fill="#F7B6CC" fill-opacity="0.46" stroke="none" d="M 122 111.5 C 117 107, 106.5 108.5, 106.5 114.8 C 106.5 120.5, 115 126.5, 122 126.5 C 129 126.5, 137.5 120.5, 137.5 114.8 C 137.5 108.5, 127 107, 122 111.5 Z"/>' +
          '<ellipse class="pluto-heart-glint char-micro" cx="113.0" cy="111.8" rx="4.2" ry="2.4" transform="rotate(-22 113.0 111.8)" fill="#FFEAF2" fill-opacity="0.68" stroke="none"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-24.4" cy="4.8" rx="4.8" ry="2.8" fill="#F28B7D" fill-opacity="0.62" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="24.4" cy="4.8" rx="4.8" ry="2.8" fill="#F28B7D" fill-opacity="0.62" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.0 -12.8 Q -18.0 -12.6, -13.6 -10.8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 23.0 -12.8 Q 18.0 -12.6, 13.6 -10.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-2.8" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="face-ink" cx="-18.0" cy="-2.8" rx="5.0" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="-19.4" cy="-5.2" r="2.05" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="-16.0" cy="-0.2" r="1.05" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-2.8" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="face-ink" cx="18.0" cy="-2.8" rx="5.0" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="16.6" cy="-5.2" r="2.05" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="20.0" cy="-0.2" r="1.05" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M -25.8 3.6 C -28.8 5.2, -28.4 8.4, -24.2 9.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 25.8 3.6 C 28.8 5.2, 28.4 8.4, 24.2 9.2"/>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -5.0 5.6 C -3.8 2.4, -1.0 2.4, 0 4.8 C 1.0 2.4, 3.8 2.4, 5.0 5.6"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.5" stroke-linecap="round" d="M -1.6 9.4 Q 0 10.2, 1.6 9.4"/>' +
          '</g>',
        overlayMarkup:
          '<g class="pluto-puff-group">' +
          '<path class="pluto-icy-puff char-micro" fill="#BAE6FD" fill-opacity="0.86" stroke="none" d="M 42.0 91.8 C 38.0 87.5, 31.0 85.2, 27.8 87.6 C 25.0 89.8, 26.8 94.2, 31.2 94.6 C 34.8 95.0, 38.6 93.8, 42.0 91.8 Z"/>' +
          '<circle class="pluto-icy-puff char-micro" cx="24.6" cy="83.8" r="1.5" fill="#BAE6FD" fill-opacity="0.88" stroke="none"/>' +
          '<circle class="pluto-icy-puff char-micro" cx="21.6" cy="88.0" r="1.05" fill="#BAE6FD" fill-opacity="0.82" stroke="none"/>' +
          '<path class="pluto-puff-rim char-micro" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="1.8" stroke-linecap="round" d="M 41.2 91.6 C 37.2 87.6, 31.0 85.8, 27.6 88.0 C 25.4 89.4, 25.8 92.8, 28.6 93.6"/>' +
          '<path class="pluto-puff-rim char-micro" fill="none" stroke="#38BDF8" stroke-opacity="0.82" stroke-width="1.6" stroke-linecap="round" d="M 38.2 95.6 C 34.4 97.4, 30.2 97.2, 27.8 95.4"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
  })()
  ];
  packs.forEach(function (pack) {
    if (pack && pack.planet) root.SolarPlanetPacks[pack.planet] = pack;
  });
  const PLANET_ORDER = [
    'sun', 'mercury', 'venus', 'earth', 'mars',
    'jupiter', 'saturn', 'uranus', 'neptune', 'pluto',
  ];
  const byPlanet = {};
  const SIGNATURE_BY_ID = {};
  const PRIMARY_SIGNATURE_BY_PLANET = {};
  const ALL_SIGNATURE_IDS = [];
  PLANET_ORDER.forEach(function (planet) {
    const pack = root.SolarPlanetPacks[planet];
    if (!pack || !pack.expressions) return;
    byPlanet[planet] = pack;
    PRIMARY_SIGNATURE_BY_PLANET[planet] = pack.primary;
    const keys = Object.keys(pack.expressions);
    const ordered = pack.primary
      ? [pack.primary].concat(keys.filter(function (k) { return k !== pack.primary; }))
      : keys;
    ordered.forEach(function (exprId) {
      SIGNATURE_BY_ID[exprId] = pack.expressions[exprId];
      ALL_SIGNATURE_IDS.push(exprId);
    });
  });
  root.SolarCharacterExpressions = {
    PLANET_ORDER: PLANET_ORDER,
    CHARACTER_EXPRESSIONS: byPlanet,
    SIGNATURE_BY_ID: SIGNATURE_BY_ID,
    PRIMARY_SIGNATURE_BY_PLANET: PRIMARY_SIGNATURE_BY_PLANET,
    ALL_SIGNATURE_IDS: ALL_SIGNATURE_IDS,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

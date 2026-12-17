(function (root) {
  'use strict';
  root.SolarPlanetPacks = root.SolarPlanetPacks || {};
  const packs = [
  (function () {
  return {
    planet: 'sun',
    primary: 'sun/flare',
    alt: 'sun/diamond-eclipse',
    expressions: {
      'sun/flare': {
        id: 'sun/flare',
        planet: 'sun',
        label: 'Halo CME Solar Storm',
        labelVi: 'Bão Mặt Trời Halo CME',
        astronomyNote: 'Bão nhật hoa toàn vòng (Halo CME) phóng sóng xung kích plasma nóng rực mở rộng 360° ra khắp Hệ Mặt Trời',
        backMarkup:
          '<g class="sun-corona-glow">' +
          '<path class="sun-cme-halo-outer" fill="none" stroke="#FF9F1C" stroke-width="14" stroke-opacity="0.44" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '<path class="sun-cme-halo-inner" fill="none" stroke="#FFE066" stroke-width="7.5" stroke-opacity="0.78" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '</g>' +
          '<g class="sun-flare-ribbon">' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 117.98 15.39 A 86.5 86.5 0 0 1 164.28 42.12"/>' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 184.61 117.98 A 86.5 86.5 0 0 1 157.88 164.28"/>' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 82.02 184.61 A 86.5 86.5 0 0 1 35.72 157.88"/>' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 15.39 82.02 A 86.5 86.5 0 0 1 42.12 35.72"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 125.50 11.08 A 92.5 92.5 0 0 1 165.41 34.59"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 188.92 125.50 A 92.5 92.5 0 0 1 165.41 165.41"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 74.50 188.92 A 92.5 92.5 0 0 1 34.59 165.41"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 11.08 74.50 A 92.5 92.5 0 0 1 34.59 34.59"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 134.40 10.38 A 96 96 0 0 1 160.41 25.39"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 189.62 134.40 A 96 96 0 0 1 174.61 160.41"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 65.60 189.62 A 96 96 0 0 1 39.59 174.61"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 10.38 65.60 A 96 96 0 0 1 25.39 39.59"/>' +
          '<circle class="sun-cme-spark" cx="174.5" cy="30.5" r="2.3" fill="#FF6B2B" stroke="none"/>' +
          '<circle class="sun-cme-spark char-micro" cx="180.5" cy="39.5" r="1.6" fill="#FFD166" stroke="none"/>' +
          '<circle class="sun-cme-spark" cx="25.5" cy="169.5" r="2.3" fill="#FF6B2B" stroke="none"/>' +
          '<circle class="sun-cme-spark char-micro" cx="19.5" cy="160.5" r="1.6" fill="#FFD166" stroke="none"/>' +
          '<circle class="sun-cme-spark" cx="62.0" cy="15.5" r="1.9" fill="#FFD166" stroke="none"/>' +
          '<circle class="sun-cme-spark" cx="138.0" cy="184.5" r="2.0" fill="#FF6B2B" stroke="none"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="sun-cme-rim" fill="none" stroke="#FF6B2B" stroke-width="11" stroke-opacity="0.26" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '<ellipse class="sun-cme-core" cx="100" cy="90" rx="28" ry="16" fill="#FFF3B8" fill-opacity="0.34" stroke="none"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.6 -9.0 Q -18.2 -10.2, -11.8 -5.8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 11.8 -5.8 Q 18.2 -10.2, 24.6 -9.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-0.5" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M -23.4 -4.6 C -19.2 -2.6, -15.2 -1.8, -12.2 -2.2 C -12.4 2.6, -15.6 4.8, -18.8 4.4 C -22.0 4.0, -23.6 0.6, -23.4 -4.6 Z"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -24.6 -5.0 C -20.2 -3.0, -15.6 -2.0, -11.4 -2.4"/>' +
          '<circle class="face-highlight" cx="-19.4" cy="-0.3" r="1.65" fill="#FFFDF8"/>' +
          '<circle class="face-highlight face-micro" cx="-16.0" cy="1.8" r="0.85" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 22.8 -5.6 L 13.4 -1.0 L 22.8 3.6"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.5">' +
          '<path class="face-mouth-interior" fill="#3A1F1D" stroke="none" d="M -9.2 2.2 C -6.6 5.0, -2.4 4.8, 0 2.0 C 2.4 4.8, 6.6 5.0, 9.2 2.2 C 8.6 9.2, 4.6 11.8, 0 11.8 C -4.6 11.8, -8.6 9.2, -9.2 2.2 Z"/>' +
          '<path class="face-tongue" fill="#F27B72" stroke="none" d="M -5.4 8.2 C -3.4 5.8, 3.4 5.8, 5.4 8.2 C 3.8 10.2, 1.8 10.8, 0 10.8 C -1.8 10.8, -3.8 10.2, -5.4 8.2 Z"/>' +
          '<path class="face-teeth face-micro" fill="#FFFDF8" stroke="none" d="M -6.2 3.8 L -4.3 6.6 L -2.5 3.8 Z"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 2.2 C -6.6 5.0, -2.4 4.8, 0 2.0 C 2.4 4.8, 6.6 5.0, 9.2 2.2 C 8.6 9.2, 4.6 11.8, 0 11.8 C -4.6 11.8, -8.6 9.2, -9.2 2.2 Z"/>' +
          '</g>',
        overlayMarkup: '',
        badgeMarkup: '',
      },
      'sun/diamond-eclipse': {
        id: 'sun/diamond-eclipse',
        planet: 'sun',
        label: 'Diamond Ring Eclipse',
        labelVi: 'Nhật Thực Nhẫn Kim Cương',
        astronomyNote: 'Khoảnh khắc nhật thực toàn phần khi Mặt Trăng che tối đĩa Mặt Trời, để lộ vành nhật hoa sáng rực cùng điểm lóe Nhẫn Kim Cương',
        backMarkup:
          '<g class="sun-corona-glow">' +
          '<path class="sun-eclipse-corona-mid" fill="none" stroke="#FFD166" stroke-width="14.5" stroke-opacity="0.56" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '<path class="sun-eclipse-corona-ring" fill="none" stroke="#FFFDF5" stroke-width="8.5" stroke-opacity="0.98" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="sun-eclipse-disk" fill="#2B2433" fill-opacity="0.96" stroke="none" d="M 46 50 L 154 50 L 154 152 L 46 152 Z"/>' +
          '<path class="sun-eclipse-umbra" fill="#1D1824" fill-opacity="0.58" stroke="none" d="M 50 74 C 60 112, 86 132, 134 134 L 154 152 L 46 152 Z"/>' +
          '<path class="sun-eclipse-bleed" fill="#FFE89E" fill-opacity="0.34" stroke="none" d="M 118 54 L 152 54 L 152 108 C 145 90, 135 74, 118 62 Z"/>',
        coreMarkup:
          '<ellipse class="sun-eclipse-blush face-micro" cx="-25.5" cy="5.2" rx="4.6" ry="2.6" fill="#F7B14A" fill-opacity="0.40" stroke="none"/>' +
          '<ellipse class="sun-eclipse-blush face-micro" cx="25.5" cy="5.2" rx="4.6" ry="2.6" fill="#F7B14A" fill-opacity="0.40" stroke="none"/>' +
          '<path class="sun-eclipse-brow face-micro" fill="none" stroke="#FDE68A" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.82" d="M -23.4 -11.4 Q -18.0 -14.6, -12.6 -11.4"/>' +
          '<path class="sun-eclipse-brow face-micro" fill="none" stroke="#FDE68A" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.82" d="M 12.6 -11.4 Q 18.0 -14.6, 23.4 -11.4"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="sun-eclipse-eye" cx="-18.0" cy="-1.6" rx="7.6" ry="8.2" fill="#FDE68A" fill-opacity="0.32" stroke="none"/>' +
          '<ellipse class="sun-eclipse-eye" cx="-18.0" cy="-1.6" rx="5.1" ry="5.8" fill="#FFFDF5" stroke="none"/>' +
          '<path class="sun-eclipse-eye face-micro" fill="#FDE68A" fill-opacity="0.58" stroke="none" d="M -22.0 0.5 C -20.3 4.0, -15.7 4.0, -14.0 0.5 C -15.7 2.5, -20.3 2.5, -22.0 0.5 Z"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="sun-eclipse-eye" cx="18.0" cy="-1.6" rx="7.6" ry="8.2" fill="#FDE68A" fill-opacity="0.32" stroke="none"/>' +
          '<ellipse class="sun-eclipse-eye" cx="18.0" cy="-1.6" rx="5.1" ry="5.8" fill="#FFFDF5" stroke="none"/>' +
          '<path class="sun-eclipse-eye face-micro" fill="#FDE68A" fill-opacity="0.58" stroke="none" d="M 14.0 0.5 C 15.7 4.0, 20.3 4.0, 22.0 0.5 C 20.3 2.5, 15.7 2.5, 14.0 0.5 Z"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="sun-eclipse-mouth" fill="none" stroke="#FDE68A" stroke-width="4.8" stroke-opacity="0.28" stroke-linecap="round" stroke-linejoin="round" d="M -7.8 3.0 C -6.8 7.9, -1.3 7.9, 0 3.6 C 1.3 7.9, 6.8 7.9, 7.8 3.0"/>' +
          '<path class="sun-eclipse-mouth" fill="none" stroke="#FFF6CC" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round" d="M -7.8 3.0 C -6.8 7.9, -1.3 7.9, 0 3.6 C 1.3 7.9, 6.8 7.9, 7.8 3.0"/>' +
          '</g>',
        overlayMarkup:
          '<path class="sun-diamond-rim-accent" fill="none" stroke="#F59E0B" stroke-width="4.0" stroke-opacity="0.62" stroke-linecap="round" d="M 128.94 57.23 C 135.17 63.48, 143.83 74.91, 146.49 91.47"/>' +
          '<path class="sun-diamond-rim" fill="none" stroke="#FFFDF5" stroke-width="2.2" stroke-linecap="round" d="M 128.94 57.23 C 135.17 63.48, 143.83 74.91, 146.49 91.47"/>' +
          '<g class="sun-spot-pulse">' +
          '<circle class="sun-diamond-aura" cx="138.7" cy="69.8" r="12.5" fill="#FDE68A" fill-opacity="0.45" stroke="none"/>' +
          '<path class="sun-diamond-ray-halo" fill="none" stroke="#E5890A" stroke-width="3.8" stroke-opacity="0.78" stroke-linecap="round" d="M 129.05 77.75 L 152.59 58.35"/>' +
          '<path class="sun-diamond-ray-halo" fill="none" stroke="#E5890A" stroke-width="2.9" stroke-opacity="0.72" stroke-linecap="round" d="M 128.21 65.88 L 149.19 73.72"/>' +
          '<path class="sun-diamond-ray-halo" fill="none" stroke="#E5890A" stroke-width="2.9" stroke-opacity="0.72" stroke-linecap="round" d="M 136.85 58.75 L 140.55 80.85"/>' +
          '<path class="sun-diamond-ray-core" fill="none" stroke="#FFFDF8" stroke-width="2.0" stroke-linecap="round" d="M 129.05 77.75 L 152.59 58.35"/>' +
          '<path class="sun-diamond-ray-core" fill="none" stroke="#FFFDF8" stroke-width="1.5" stroke-linecap="round" d="M 128.21 65.88 L 149.19 73.72"/>' +
          '<path class="sun-diamond-ray-core" fill="none" stroke="#FFFDF8" stroke-width="1.5" stroke-linecap="round" d="M 136.85 58.75 L 140.55 80.85"/>' +
          '<circle class="sun-diamond-core" cx="138.7" cy="69.8" r="5.2" fill="#FFFDF8" stroke="#E5890A" stroke-width="2.1"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'mercury',
    primary: 'mercury/baked-freeze',
    alt: 'mercury/speed-orbit',
    expressions: {
      'mercury/baked-freeze': {
        id: 'mercury/baked-freeze',
        planet: 'mercury',
        label: 'Baked & Frozen',
        labelVi: 'Nửa Nướng Nửa Băng',
        astronomyNote: 'Ngày +430°C nướng cháy cạnh Mặt Trời, đêm −180°C đóng băng vì không có khí quyển giữ nhiệt',
        backMarkup: '',
        surfaceMarkup:
          '<path class="mercury-day-heat" fill="#FF6437" fill-opacity="0.46" stroke="none" d="M 102 40 C 102 54, 96 66, 96 80 S 103 106, 103 120 S 98 146, 98 160 L 36 160 L 36 40 Z"/>' +
          '<path class="mercury-day-scorch" fill="#FF471A" fill-opacity="0.20" stroke="none" d="M 65 44 C 57 62, 54 84, 55 104 C 56 124, 63 142, 74 156 L 36 156 L 36 44 Z"/>' +
          '<path class="mercury-night-cool-under" fill="#58B8FF" fill-opacity="0.34" stroke="none" d="M 102 40 C 102 54, 96 66, 96 80 S 103 106, 103 120 S 98 146, 98 160 L 164 160 L 164 40 Z"/>' +
          '<path class="mercury-night-frost" fill="#8FD8FA" fill-opacity="0.54" stroke="none" d="M 102 40 C 102 54, 96 66, 96 80 S 103 106, 103 120 S 98 146, 98 160 L 164 160 L 164 40 Z"/>' +
          '<path class="mercury-frost-sheen" fill="#E6F8FF" fill-opacity="0.36" stroke="none" d="M 102 40 C 122 44, 140 54, 152 72 L 162 72 L 162 40 Z"/>' +
          '<g class="mercury-frost-accents char-micro" fill="none" stroke="#F4FBFF" stroke-opacity="0.92" stroke-width="1.8" stroke-linecap="round">' +
          '<path d="M 132 64 L 132 71"/>' +
          '<path d="M 129.0 65.8 L 135.0 69.2"/>' +
          '<path d="M 129.0 69.2 L 135.0 65.8"/>' +
          '</g>' +
          '<circle class="mercury-frost-glint char-micro" cx="122" cy="76" r="1.5" fill="#FFFDF8" fill-opacity="0.90" stroke="none"/>' +
          '<circle class="mercury-frost-glint char-micro" cx="143" cy="95" r="1.6" fill="#FFFDF8" fill-opacity="0.88" stroke="none"/>' +
          '<circle class="mercury-frost-glint char-micro" cx="136" cy="109" r="1.35" fill="#FFFDF8" fill-opacity="0.84" stroke="none"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.6" rx="4.2" ry="2.4" fill="#FF4824" fill-opacity="0.36"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.6" rx="4.2" ry="2.4" fill="#E8F9FF" fill-opacity="0.62"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.5 -9.8 Q -18.0 -9.4, -13.2 -6.6"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -23.0 -5.4 L -13.2 -1.4 L -23.0 2.6"/>' +
          '</g>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -28.6 -15.4 C -30.2 -12.2, -31.8 -10.0, -31.8 -8.0 C -31.8 -6.0, -30.4 -4.6, -28.6 -4.6 C -26.8 -4.6, -25.4 -6.0, -25.4 -8.0 C -25.4 -10.0, -27.0 -12.2, -28.6 -15.4 Z"/>' +
          '<circle class="face-highlight face-micro" cx="-29.7" cy="-8.2" r="0.95" fill="#FFFDF8"/>' +
          '</g>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 12.2 -10.8 Q 18.0 -13.4, 23.8 -10.4"/>' +
          '<circle class="face-sclera" cx="18.0" cy="-1.8" r="6.3" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.5"/>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="2.0">' +
          '<circle class="face-ink" cx="18.0" cy="-1.8" r="2.2" fill="#231F1D"/>' +
          '<circle class="face-highlight face-micro" cx="16.9" cy="-2.8" r="0.85" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="7.0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -11.4 7.0 C -9.0 3.6, -6.4 3.6, -4.0 7.0 S 1.0 10.4, 3.4 7.0 S 8.4 3.6, 10.8 7.0"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mercury-heat-shimmer">' +
          '<path class="mercury-heat-wave char-micro" fill="none" stroke="#F26430" stroke-width="2.1" stroke-linecap="round" d="M 32.8 84.0 C 29.8 80.2, 35.8 76.2, 32.8 72.4 C 29.8 68.6, 35.8 64.6, 32.8 60.8"/>' +
          '<path class="mercury-heat-wave char-micro" fill="none" stroke="#F26430" stroke-width="2.1" stroke-linecap="round" d="M 40.4 79.0 C 37.8 75.6, 43.0 72.0, 40.4 68.6 C 37.8 65.2, 43.0 61.8, 40.4 58.4"/>' +
          '<circle class="mercury-heat-spark char-micro" cx="36.2" cy="54.5" r="1.5" fill="#FF8C42" stroke="none"/>' +
          '</g>' +
          '<g class="mercury-frost-aura">' +
          '<g class="mercury-snowflake-charm">' +
          '<circle cx="168.0" cy="96.0" r="7.4" fill="#CBEBFF" fill-opacity="0.30" stroke="none"/>' +
          '<path fill="none" stroke="#3BA6F2" stroke-width="2.1" stroke-linecap="round" d="M 168.00 103.00 L 168.00 89.00"/>' +
          '<path fill="none" stroke="#3BA6F2" stroke-width="2.1" stroke-linecap="round" d="M 161.94 99.50 L 174.06 92.50"/>' +
          '<path fill="none" stroke="#3BA6F2" stroke-width="2.1" stroke-linecap="round" d="M 161.94 92.50 L 174.06 99.50"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 166.19 90.28 L 168.00 91.70 L 169.81 90.28"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 172.04 91.57 L 171.72 93.85 L 173.86 94.71"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 173.86 97.29 L 171.72 98.15 L 172.04 100.43"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 169.81 101.72 L 168.00 100.30 L 166.19 101.72"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 163.96 100.43 L 164.28 98.15 L 162.14 97.29"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 162.14 94.71 L 164.28 93.85 L 163.96 91.57"/>' +
          '<circle cx="168.0" cy="96.0" r="1.9" fill="#E8F7FF" stroke="#3BA6F2" stroke-width="1.5"/>' +
          '</g>' +
          '<g class="mercury-frost-glint char-micro" fill="none" stroke="#5BC0FF" stroke-width="1.6" stroke-linecap="round">' +
          '<path d="M 164.00 122.80 L 164.00 115.20"/>' +
          '<path d="M 160.71 120.90 L 167.29 117.10"/>' +
          '<path d="M 160.71 117.10 L 167.29 120.90"/>' +
          '</g>' +
          '<circle class="mercury-frost-fleck char-micro" cx="174.0" cy="111.0" r="1.5" fill="#7BD4FF" stroke="none"/>' +
          '<circle class="mercury-frost-fleck char-micro" cx="158.0" cy="126.0" r="1.3" fill="#7BD4FF" stroke="none"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 159.4 74.2 C 161.8 76.8, 162.8 79.8, 162.4 82.8"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 160.8 129.0 C 160.2 131.6, 159.2 133.8, 157.8 135.8"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'mercury/speed-orbit': {
        id: 'mercury/speed-orbit',
        planet: 'mercury',
        label: '88-Day Speed Orbit',
        labelVi: 'Quỹ Đạo Siêu Tốc 88 Ngày',
        astronomyNote: 'Sao Thủy lao nhanh nhất hệ (47,4 km/s) chỉ mất 88 ngày hết một vòng quỹ đạo tiến động quanh Mặt Trời',
        backMarkup:
          '<g class="mercury-speed-lines">' +
          '<path class="mercury-rosette-arc char-micro" fill="none" stroke="#FFA62B" stroke-opacity="0.72" stroke-width="1.8" stroke-linecap="round" d="M 55.78 53.35 A 83 26 33 0 0 34.37 76.72"/>' +
          '<path class="mercury-rosette-arc char-micro" fill="none" stroke="#FFA62B" stroke-opacity="0.72" stroke-width="1.8" stroke-linecap="round" d="M 170.58 138.25 A 83 26 33 0 1 153.20 152.05"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="21.5" cy="65.5" r="1.7" fill="#FFB636" stroke="none"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="19.0" cy="79.0" r="1.4" fill="#FFE066" stroke="none"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="26.5" cy="86.5" r="1.6" fill="#FFB636" stroke="none"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="34.5" cy="60.0" r="1.3" fill="#FFE066" stroke="none"/>' +
          '</g>',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.6" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.6" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -22.5 -5.4 Q -17.8 -3.4, -13.5 -1.5 Q -17.8 0.4, -22.5 2.4"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M 22.5 -5.4 Q 17.8 -3.4, 13.5 -1.5 Q 17.8 0.4, 22.5 2.4"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.4">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 2.2 C -6.6 6.4, -1.4 6.6, 0 2.6 C 1.4 6.6, 6.6 6.4, 7.4 2.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mercury-speed-lines">' +
          '<path class="mercury-rosette-arc char-micro" fill="none" stroke="#FFE066" stroke-width="1.6" stroke-linecap="round" d="M 115.98 145.46 A 83 37 22 0 0 147.92 148.06"/>' +
          '<g class="mercury-orbit-glint char-micro" fill="none" stroke="#F58216" stroke-width="1.7" stroke-linecap="round">' +
          '<path d="M 35.00 56.00 L 35.00 48.00"/>' +
          '<path d="M 31.54 54.00 L 38.46 50.00"/>' +
          '<path d="M 31.54 50.00 L 38.46 54.00"/>' +
          '</g>' +
          '</g>',
        orbits: [
          {
            id: 'spark',
            radius: 78,
            inclinationDeg: 66,
            tiltDeg: 22,
            eccentricity: 0.21,
            speed: 1.55,
            phaseDeg: 14,
            depthScale: 0.18,
            alignTangent: true,
            trackEye: true,
            markup:
              '<path class="mercury-orbit-spark-tail" fill="none" stroke="#FF9F2E" stroke-opacity="0.58" stroke-width="3.2" stroke-linecap="round" d="M 0 0 Q -5.0 -1.2, -10.0 -0.4"/>' +
              '<path class="mercury-orbit-spark-tail-hi char-micro" fill="none" stroke="#FFE066" stroke-opacity="0.82" stroke-width="1.4" stroke-linecap="round" d="M 0 0 Q -4.2 -0.9, -7.8 -0.3"/>' +
              '<circle class="mercury-orbit-spark-halo" cx="0" cy="0" r="5.2" fill="#FF9F2E" fill-opacity="0.36" stroke="none"/>' +
              '<circle class="mercury-orbit-spark-core" cx="0" cy="0" r="2.4" fill="#FFF6C7" stroke="#F58216" stroke-width="1.4"/>',
          },
        ],
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'venus',
    primary: 'venus/sauna-diva',
    alt: 'venus/retrograde',
    expressions: {
      'venus/sauna-diva': {
        id: 'venus/sauna-diva',
        planet: 'venus',
        label: 'Sauna Diva',
        labelVi: 'Xông Hơi Chanh Sả',
        astronomyNote: 'Nhiệt độ nhà kính 465°C nóng nhất hệ cùng mây axit sunfuric nhưng Sao Kim vẫn bình thản tận hưởng',
        backMarkup:
          '<path class="venus-sauna-aura" fill="#FFD670" fill-opacity="0.26" stroke="none" d="M 78.0 48.5 C 91.0 44.5, 109.0 44.5, 122.0 48.5 C 126.5 44.2, 131.0 41.8, 135.0 43.2 C 145.0 52.0, 160.8 72.0, 160.8 102.0 C 160.8 131.5, 133.5 156.5, 100.0 156.5 C 66.5 156.5, 39.2 131.5, 39.2 102.0 C 39.2 72.0, 55.0 52.0, 65.0 43.2 C 69.0 41.8, 73.5 44.2, 78.0 48.5 Z"/>',
        surfaceMarkup:
          '<path class="venus-sauna-flush" fill="#FF9F87" fill-opacity="0.16" stroke="none" d="M 38 78 C 52 90, 74 96, 100 96 C 126 96, 148 90, 162 78 L 162 158 L 38 158 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.5" cy="4.8" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.60" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.5" cy="4.8" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.60" stroke="none"/>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat face-micro" fill="#B5E8FF" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" d="M -27.5 -16.8 C -28.9 -14.2, -30.1 -12.4, -30.1 -10.9 C -30.1 -9.4, -29.0 -8.3, -27.5 -8.3 C -26.0 -8.3, -24.9 -9.4, -24.9 -10.9 C -24.9 -12.4, -26.1 -14.2, -27.5 -16.8 Z"/>' +
          '<circle class="face-highlight face-micro" cx="-28.3" cy="-11.0" r="0.7" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -24.2 -3.2 C -21.8 2.6, -14.2 2.6, -11.8 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M -23.8 -2.6 Q -26.4 -3.4, -28.0 -5.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -22.5 -0.4 Q -25.2 -0.6, -27.0 -1.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M -20.5 0.9 Q -22.8 1.8, -24.6 1.5"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 11.8 -3.2 C 14.2 2.6, 21.8 2.6, 24.2 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 23.8 -2.6 Q 26.4 -3.4, 28.0 -5.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 22.5 -0.4 Q 25.2 -0.6, 27.0 -1.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 20.5 0.9 Q 22.8 1.8, 24.6 1.5"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="face-tongue" fill="#F27B72" stroke="none" d="M -3.2 4.9 L 0 3.3 L 3.2 4.9 C 3.6 11.4, -3.6 11.4, -3.2 4.9 Z"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -3.2 4.9 C -3.6 11.4, 3.6 11.4, 3.2 4.9"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 2.6 C -6.6 7.0, -1.3 7.0, 0 3.3 C 1.3 7.0, 6.6 7.0, 7.4 2.6"/>' +
          '</g>',
        overlayMarkup:
          '<g class="venus-towel-group">' +
          '<path class="venus-towel-shadow" fill="#C99B42" fill-opacity="0.34" stroke="none" d="M 81.0 54.0 C 92.0 51.6, 108.0 51.6, 119.0 54.0 C 110.0 56.6, 90.0 56.6, 81.0 54.0 Z"/>' +
          '<path class="venus-towel-body" fill="#FFFDF6" stroke="none" d="M 83.2 40.2 C 91.2 38.6, 108.8 38.6, 116.8 40.2 C 120.8 41.0, 121.2 44.2, 121.2 47.8 C 121.2 51.4, 119.8 55.0, 115.8 54.4 C 107.8 53.2, 92.2 53.2, 84.2 54.4 C 80.2 55.0, 78.8 51.4, 78.8 47.8 C 78.8 44.2, 79.2 41.0, 83.2 40.2 Z"/>' +
          '<path class="venus-towel-under" fill="#EFE4CE" stroke="none" d="M 78.8 47.8 C 90.0 46.2, 110.0 46.2, 121.2 47.8 C 121.2 51.4, 119.8 55.0, 115.8 54.4 C 107.8 53.2, 92.2 53.2, 84.2 54.4 C 80.2 55.0, 78.8 51.4, 78.8 47.8 Z"/>' +
          '<path class="venus-towel-trim" fill="#F28B7D" fill-opacity="0.82" stroke="none" d="M 79.6 47.6 C 90.5 45.8, 109.5 45.8, 119.6 47.6 L 119.2 50.6 C 109.2 48.9, 90.8 48.9, 80.0 50.6 Z"/>' +
          '<path class="venus-towel-end-shade" fill="#E5D5B8" fill-opacity="0.55" stroke="none" d="M 115.2 42.4 C 118.4 43.2, 119.6 45.6, 119.4 48.2 C 119.2 50.8, 117.6 52.6, 114.6 53.0 C 116.8 51.4, 117.4 49.4, 117.4 47.6 C 117.4 45.6, 116.8 43.8, 115.2 42.4 Z"/>' +
          '<path class="venus-towel-outline" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M 83.2 40.2 C 91.2 38.6, 108.8 38.6, 116.8 40.2 C 120.8 41.0, 121.2 44.2, 121.2 47.8 C 121.2 51.4, 119.8 55.0, 115.8 54.4 C 107.8 53.2, 92.2 53.2, 84.2 54.4 C 80.2 55.0, 78.8 51.4, 78.8 47.8 C 78.8 44.2, 79.2 41.0, 83.2 40.2 Z"/>' +
          '<path class="venus-towel-fold char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 82.6 47.0 C 92.0 45.5, 108.0 45.5, 115.4 46.8"/>' +
          '<path class="venus-towel-fold char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 115.8 42.6 C 118.2 44.0, 118.8 46.2, 118.4 48.6 C 118.0 50.6, 116.8 52.0, 114.8 52.6"/>' +
          '</g>' +
          '<g class="venus-steam-group">' +
          '<path class="venus-towel-steam char-micro" fill="none" stroke="#E8A23A" stroke-width="1.9" stroke-linecap="round" d="M 92.0 34.8 C 89.6 31.4, 94.6 28.0, 92.2 23.6"/>' +
          '<path class="venus-towel-steam char-micro" fill="none" stroke="#E8A23A" stroke-width="1.9" stroke-linecap="round" d="M 108.0 34.8 C 110.4 31.4, 105.4 28.0, 107.8 23.6"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'venus/retrograde': {
        id: 'venus/retrograde',
        planet: 'venus',
        label: 'Retrograde Spin',
        labelVi: 'Quay Ngược Chiều',
        astronomyNote: 'Sao Kim tự quay ngược chiều so với hầu hết hành tinh khác (cùng chiều kim đồng hồ nhìn từ cực Bắc) — Mặt Trời mọc đằng Tây',
        backMarkup:
          '<path class="venus-retro-back" fill="none" stroke="#E89A2C" stroke-opacity="0.62" stroke-width="2.0" stroke-linecap="round" d="M 70.0 29.2 C 85.0 21.0, 113.0 21.0, 129.0 28.8"/>',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="5.2" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.38" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="5.2" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.38" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" d="M -24.6 -10.0 Q -18.5 -13.6, -12.4 -9.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 12.2 -8.2 Q 17.8 -9.4, 23.6 -7.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.4" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="1.6">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M -25.2 -4.8 L -11.6 -5.2 C -12.0 2.8, -24.8 2.8, -25.2 -4.8 Z"/>' +
          '<circle class="face-ink" cx="-21.0" cy="-1.6" r="3.4" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="-22.1" cy="-2.8" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M -25.0 -4.8 C -24.6 2.8, -12.2 2.8, -11.8 -5.2"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -26.2 -4.8 L -11.2 -5.3"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.1" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="1.6">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 11.4 -5.2 L 24.8 -4.8 C 24.4 2.8, 11.8 2.8, 11.4 -5.2 Z"/>' +
          '<circle class="face-ink" cx="14.8" cy="-1.6" r="3.4" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="13.7" cy="-2.8" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 11.6 -5.2 C 12.0 2.8, 24.2 2.8, 24.6 -4.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 10.8 -5.3 L 25.8 -4.8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.8">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 6.6 C -1.6 8.4, 4.4 7.4, 9.0 3.3"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="M 8.0 2.1 Q 9.6 2.9, 10.0 4.5"/>' +
          '</g>',
        overlayMarkup:
          '<g class="venus-retro-swirl">' +
          '<path class="venus-retro-glow" fill="none" stroke="#E86A17" stroke-opacity="0.34" stroke-width="5.0" stroke-linecap="round" d="M 133.0 33.2 C 118.5 23.6, 83.5 24.0, 66.0 35.0"/>' +
          '<path class="venus-retro-glow" fill="none" stroke="#E86A17" stroke-opacity="0.34" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round" d="M 69.40 27.32 L 66.00 35.00 L 74.40 35.27"/>' +
          '<path class="venus-retro-arc" fill="none" stroke="#F5A028" stroke-width="2.6" stroke-linecap="round" d="M 133.0 33.2 C 118.5 23.6, 83.5 24.0, 66.0 35.0"/>' +
          '<path class="venus-retro-head" fill="none" stroke="#F5A028" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 69.40 27.32 L 66.00 35.00 L 74.40 35.27"/>' +
          '<path class="venus-retro-core" fill="none" stroke="#FFF2B8" stroke-width="1.2" stroke-linecap="round" d="M 133.0 33.2 C 118.5 23.6, 83.5 24.0, 66.0 35.0"/>' +
          '<path class="venus-retro-core" fill="none" stroke="#FFF2B8" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round" d="M 69.40 27.32 L 66.00 35.00 L 74.40 35.27"/>' +
          '<path class="venus-retro-wisp char-micro" fill="none" stroke="#FFD166" stroke-opacity="0.82" stroke-width="1.6" stroke-linecap="round" d="M 122.0 37.0 C 109.0 32.0, 91.0 32.2, 78.5 37.8"/>' +
          '<g class="venus-retro-glint" fill="none" stroke="#F59B23" stroke-width="1.7" stroke-linecap="round">' +
          '<path d="M 134.00 27.80 L 134.00 20.20"/>' +
          '<path d="M 130.71 25.90 L 137.29 22.10"/>' +
          '<path d="M 130.71 22.10 L 137.29 25.90"/>' +
          '</g>' +
          '<circle class="venus-retro-dot char-micro" cx="60.0" cy="29.0" r="1.4" fill="#FFD866" stroke="none"/>' +
          '<circle class="venus-retro-dot char-micro" cx="124.0" cy="20.0" r="1.4" fill="#FFD866" stroke="none"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'earth',
    primary: 'earth/shield-aurora',
    alt: 'earth/satellite-swarm',
    expressions: {
      'earth/shield-aurora': {
        id: 'earth/shield-aurora',
        planet: 'earth',
        label: 'Magnetosphere & Aurora',
        labelVi: 'Khiên Từ Trường & Cực Quang',
        astronomyNote: 'Từ trường & tầng ozon Trái Đất chặn gió Mặt Trời/UV và tạo dải cực quang xanh-tím ở hai cực',
        backMarkup:
          '<path class="earth-shield-halo" fill="#67E8F9" fill-opacity="0.24" stroke="#22D3EE" stroke-width="2.2" stroke-opacity="0.90" stroke-linecap="round" stroke-linejoin="round" d="M 100.0 39.0 C 110.0 34.0, 122.8 33.7, 134.0 38.5 C 151.5 46.0, 169.5 69.0, 169.5 99.0 C 169.5 129.0, 151.5 152.0, 134.0 159.5 C 122.8 164.3, 110.0 164.0, 100.0 159.0 C 90.0 164.0, 77.2 164.3, 66.0 159.5 C 48.5 152.0, 30.5 129.0, 30.5 99.0 C 30.5 69.0, 48.5 46.0, 66.0 38.5 C 77.2 33.7, 90.0 34.0, 100.0 39.0 Z"/>' +
          '<path class="earth-dipole-line" fill="none" stroke="#22D3EE" stroke-width="1.8" stroke-opacity="0.78" stroke-linecap="round" d="M 92.0 48.5 C 67.5 39.5, 39.5 63.0, 39.5 99.0 C 39.5 135.0, 67.5 158.5, 92.0 149.5"/>' +
          '<path class="earth-dipole-line" fill="none" stroke="#22D3EE" stroke-width="1.8" stroke-opacity="0.78" stroke-linecap="round" d="M 108.0 48.5 C 132.5 39.5, 160.5 63.0, 160.5 99.0 C 160.5 135.0, 132.5 158.5, 108.0 149.5"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 29.5 77.0 C 25.2 90.5, 25.2 107.5, 29.5 121.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 170.5 77.0 C 174.8 90.5, 174.8 107.5, 170.5 121.0"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 24.0 87.5 C 21.8 94.8, 21.8 103.2, 24.0 110.5"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 176.0 87.5 C 178.2 94.8, 178.2 103.2, 176.0 110.5"/>',
        surfaceMarkup:
          '<g class="earth-aurora-arc">' +
          '<path class="earth-aurora-violet" fill="#A78BFA" fill-opacity="0.68" stroke="none" d="M 48.0 60.5 C 58.0 54.0, 72.0 52.0, 88.0 54.5 C 103.0 57.0, 118.0 53.0, 134.0 51.5 C 144.0 50.5, 151.0 53.0, 155.0 57.0 L 154.0 64.5 C 144.0 60.5, 132.0 59.5, 119.0 62.5 C 106.0 65.5, 92.0 64.5, 78.0 61.5 C 66.0 59.0, 56.0 61.0, 48.0 65.5 Z"/>' +
          '<path class="earth-aurora-emerald" fill="#34D399" fill-opacity="0.88" stroke="none" d="M 46.0 63.5 C 57.0 57.0, 71.0 56.5, 84.0 60.5 C 96.0 64.2, 108.0 63.5, 120.0 59.0 C 132.0 54.5, 144.0 55.0, 155.0 60.5 L 155.0 69.5 C 144.0 64.5, 132.0 64.5, 120.0 68.5 C 108.0 72.5, 95.0 73.0, 82.0 69.0 C 69.0 65.0, 57.0 65.5, 46.0 70.5 Z"/>' +
          '<path class="earth-aurora-glow char-micro" fill="none" stroke="#A7F3D0" stroke-opacity="0.84" stroke-width="2.0" stroke-linecap="round" d="M 52.0 66.0 C 62.0 61.5, 73.0 62.0, 84.0 65.2 C 95.0 68.4, 107.0 68.0, 119.0 64.0 C 130.0 60.2, 141.0 60.5, 151.0 64.8"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#DDD6FE" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 65.5 64.5 Q 63.0 59.0, 64.2 53.5"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#A7F3D0" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 81.2 66.8 Q 79.4 60.5, 81.0 54.5"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#DDD6FE" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 99.2 68.2 Q 100.8 62.0, 99.4 55.8"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#A7F3D0" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 118.0 65.2 Q 120.2 59.2, 118.6 53.2"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#DDD6FE" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 135.8 63.2 Q 138.2 57.6, 136.8 52.0"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="7.2" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.45" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="7.2" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.45" stroke="none"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-16.5" data-eye-cy="-3.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-shades-lens" fill="#1E2532" stroke="none" d="M -16.5 -10.4 C -9.2 -10.4, -6.1 -7.8, -6.4 -3.7 C -6.7 0.4, -10.2 4.0, -16.2 4.0 C -22.5 4.0, -26.6 -0.2, -27.0 -4.2 C -27.4 -8.2, -24.2 -10.4, -16.5 -10.4 Z"/>' +
          '<path class="face-shades-sheen face-micro" fill="#38BDF8" fill-opacity="0.22" stroke="none" d="M -16.5 -9.2 C -11.2 -9.2, -8.4 -7.6, -8.2 -5.0 C -13.5 -4.0, -19.8 -4.0, -25.2 -5.0 C -24.8 -7.8, -22.2 -9.2, -16.5 -9.2 Z"/>' +
          '<path class="face-shades-glint" fill="none" stroke="#FFFDF8" stroke-opacity="0.90" stroke-width="2.1" stroke-linecap="round" d="M -20.5 -7.6 L -23.6 -1.0"/>' +
          '<path class="face-shades-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.72" stroke-width="1.4" stroke-linecap="round" d="M -16.8 -7.6 L -19.2 -2.4"/>' +
          '<path class="face-shades-frame" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -16.5 -10.4 C -9.2 -10.4, -6.1 -7.8, -6.4 -3.7 C -6.7 0.4, -10.2 4.0, -16.2 4.0 C -22.5 4.0, -26.6 -0.2, -27.0 -4.2 C -27.4 -8.2, -24.2 -10.4, -16.5 -10.4 Z"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="16.5" data-eye-cy="-3.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-shades-lens" fill="#1E2532" stroke="none" d="M 16.5 -10.4 C 24.2 -10.4, 27.4 -8.2, 27.0 -4.2 C 26.6 -0.2, 22.5 4.0, 16.2 4.0 C 10.2 4.0, 6.7 0.4, 6.4 -3.7 C 6.1 -7.8, 9.2 -10.4, 16.5 -10.4 Z"/>' +
          '<path class="face-shades-sheen face-micro" fill="#38BDF8" fill-opacity="0.22" stroke="none" d="M 16.5 -9.2 C 22.2 -9.2, 24.8 -7.8, 25.2 -5.0 C 19.8 -4.0, 13.5 -4.0, 8.2 -5.0 C 8.4 -7.6, 11.2 -9.2, 16.5 -9.2 Z"/>' +
          '<path class="face-shades-glint" fill="none" stroke="#FFFDF8" stroke-opacity="0.90" stroke-width="2.1" stroke-linecap="round" d="M 12.5 -7.6 L 9.4 -1.0"/>' +
          '<path class="face-shades-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.72" stroke-width="1.4" stroke-linecap="round" d="M 16.2 -7.6 L 13.8 -2.4"/>' +
          '<path class="face-shades-frame" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 16.5 -10.4 C 24.2 -10.4, 27.4 -8.2, 27.0 -4.2 C 26.6 -0.2, 22.5 4.0, 16.2 4.0 C 10.2 4.0, 6.7 0.4, 6.4 -3.7 C 6.1 -7.8, 9.2 -10.4, 16.5 -10.4 Z"/>' +
          '</g>' +
          '<path class="face-shades-bridge" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" d="M -6.6 -7.4 Q 0 -9.6, 6.6 -7.4"/>' +
          '<path class="face-shades-arm" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M -26.8 -7.4 L -30.2 -8.4"/>' +
          '<path class="face-shades-arm" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M 26.8 -7.4 L 30.2 -8.4"/>' +
          '<g class="mouth-group" data-mouth-cy="10.4">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 9.2 C -6.2 13.2, -1.4 13.2, 0 9.5 C 1.4 13.4, 7.2 13.2, 9.8 8.0"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 9.8 6.4 C 11.4 7.0, 12.0 8.4, 11.4 9.8"/>' +
          '</g>',
        overlayMarkup: '',
        badgeMarkup: '',
      },
      'earth/satellite-swarm': {
        id: 'earth/satellite-swarm',
        planet: 'earth',
        label: 'Satellite Swarm',
        labelVi: 'Bầy Vệ Tinh Vo Ve',
        astronomyNote: 'Trái Đất là hành tinh duy nhất có hàng nghìn vệ tinh nhân tạo và trạm không gian quay vo ve quanh quỹ đạo gần (LEO)',
        backMarkup: '',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="5.0" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="5.0" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.5 -10.8 Q -18.0 -13.0, -12.5 -10.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 12.2 -9.4 Q 18.0 -10.8, 23.6 -8.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-15.8" data-eye-cy="-3.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="-15.8" cy="-3.2" rx="4.2" ry="4.9" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="-14.2" cy="-5.0" r="1.55" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="20.2" data-eye-cy="-3.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="20.2" cy="-3.2" rx="4.2" ry="4.9" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="21.8" cy="-5.0" r="1.55" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.4">' +
          '<ellipse class="face-mouth-o" cx="1.0" cy="5.4" rx="2.9" ry="3.4" fill="#3A1F1D" stroke="#231F1D" stroke-width="2.2"/>' +
          '</g>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat face-micro" fill="#8AD4FA" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" d="M -28.0 -16.4 C -29.4 -13.8, -30.6 -12.0, -30.6 -10.4 C -30.6 -8.9, -29.5 -7.8, -28.0 -7.8 C -26.5 -7.8, -25.4 -8.9, -25.4 -10.4 C -25.4 -12.0, -26.6 -13.8, -28.0 -16.4 Z"/>' +
          '<circle class="face-highlight face-micro" cx="-28.8" cy="-10.5" r="0.7" fill="#FFFDF8" stroke="none"/>' +
          '</g>',
        overlayMarkup:
          '<g class="earth-starlink">' +
          '<circle class="earth-starlink-dot char-micro" cx="82.0" cy="33.0" r="1.7" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.0"/>' +
          '<circle class="earth-starlink-dot char-micro" cx="98.0" cy="29.5" r="1.7" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.0"/>' +
          '<circle class="earth-starlink-dot char-micro" cx="114.0" cy="30.5" r="1.7" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.0"/>' +
          '</g>',
        orbits: [
          {
            id: 'iss',
            radius: 75,
            inclinationDeg: 68,
            tiltDeg: -34,
            eccentricity: 0,
            speed: 1.12,
            phaseDeg: 12,
            depthScale: 0.22,
            trackEye: true,
            markup:
              '<path class="earth-sat-strut char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M -6.00 3.19 L -4.06 2.16"/>' +
              '<path class="earth-sat-strut char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 4.06 -2.16 L 6.00 -3.19"/>' +
              '<path class="earth-sat-wing" fill="#3B82F6" stroke="none" d="M -17.59 4.82 L -7.88 -0.34 L -4.13 6.72 L -13.84 11.89 Z"/>' +
              '<path class="earth-sat-wing-hi" fill="#60A5FA" stroke="none" d="M -17.05 4.99 L -8.05 0.20 L -6.50 3.12 L -15.50 7.90 Z"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M -12.55 2.60 L -9.17 8.95"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M -15.36 8.17 L -6.36 3.38"/>' +
              '<path class="earth-sat-wing-outline" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M -17.59 4.82 L -7.88 -0.34 L -4.13 6.72 L -13.84 11.89 Z"/>' +
              '<path class="earth-sat-wing" fill="#3B82F6" stroke="none" d="M 4.13 -6.72 L 13.84 -11.89 L 17.59 -4.82 L 7.88 0.34 Z"/>' +
              '<path class="earth-sat-wing-hi" fill="#60A5FA" stroke="none" d="M 4.67 -6.56 L 13.67 -11.35 L 15.22 -8.43 L 6.22 -3.65 Z"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M 9.17 -8.95 L 12.55 -2.60"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M 6.36 -3.38 L 15.36 -8.17"/>' +
              '<path class="earth-sat-wing-outline" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M 4.13 -6.72 L 13.84 -11.89 L 17.59 -4.82 L 7.88 0.34 Z"/>' +
              '<path class="earth-sat-bus" fill="#E2E8F0" stroke="none" d="M -6.32 -2.08 L 1.81 -6.40 L 6.32 2.08 L -1.81 6.40 Z"/>' +
              '<path class="earth-sat-bus-hi" fill="#F8FAFC" stroke="none" d="M -5.77 -1.91 L 1.64 -5.86 L 3.47 -2.41 L -3.94 1.53 Z"/>' +
              '<path class="earth-sat-bus-outline" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -6.32 -2.08 L 1.81 -6.40 L 6.32 2.08 L -1.81 6.40 Z"/>' +
              '<circle class="earth-sat-beacon" cx="-0.47" cy="-0.88" r="1.5" fill="#F43F5E" stroke="none"/>' +
              '<path class="earth-sat-dish char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 1.90 4.43 L 3.21 6.90"/>' +
              '<path class="earth-sat-dish char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 0.19 7.60 Q 3.97 8.31, 5.49 4.78"/>' +
              '<path class="earth-sat-ping char-micro" fill="none" stroke="#38BDF8" stroke-width="1.8" stroke-linecap="round" d="M 3.33 13.77 A 6 6 0 0 1 -1.55 10.72"/>' +
              '<path class="earth-sat-ping char-micro" fill="none" stroke="#38BDF8" stroke-width="1.8" stroke-linecap="round" d="M 3.09 17.96 A 10.2 10.2 0 0 1 -5.21 12.78"/>',
          },
          {
            id: 'sputnik',
            radius: 82,
            inclinationDeg: 62,
            tiltDeg: 40,
            eccentricity: 0.14,
            speed: 0.78,
            phaseDeg: 125,
            depthScale: 0.2,
            markup:
              '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M -5.2 1.6 L -16.4 5.4"/>' +
              '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M -4.4 3.6 L -14.2 11.2"/>' +
              '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M -2.6 5.0 L -8.4 15.8"/>' +
              '<circle class="earth-sputnik-body" cx="0" cy="0" r="5.6" fill="#E2E8F0" stroke="#231F1D" stroke-width="2.0"/>' +
              '<circle class="earth-sputnik-glint" cx="-1.8" cy="-2.0" r="1.7" fill="#FFFFFF" stroke="none"/>',
          },
        ],
        badgeMarkup: '',
      },
    },
  };
  })(),
  (function () {
  return {
    planet: 'mars',
    primary: 'mars/dust-storm',
    alt: 'mars/hold-air',
    expressions: {
      'mars/dust-storm': {
        id: 'mars/dust-storm',
        planet: 'mars',
        label: 'Global Dust Storm',
        labelVi: 'Bão Bụi Toàn Cầu',
        astronomyNote: 'Bão bụi khổng lồ trên Sao Hỏa có thể bao trùm toàn hành tinh suốt nhiều tuần liền',
        backMarkup:
          '<g class="mars-dust-swirl">' +
          '<path class="mars-dust-vortex-back" fill="#F7A866" fill-opacity="0.82" stroke="none" d="M 48.0 125.0 C 35.0 123.0, 24.5 115.0, 24.5 104.5 C 24.5 95.5, 33.5 91.0, 42.0 95.0 C 36.5 97.5, 34.5 102.0, 36.5 107.0 C 38.5 112.0, 44.0 115.0, 50.0 115.5 Z"/>' +
          '<path class="mars-dust-vortex-back" fill="#F7A866" fill-opacity="0.78" stroke="none" d="M 146.0 129.0 C 161.0 123.0, 173.0 109.5, 175.0 93.0 C 176.8 79.5, 170.8 70.0, 161.5 67.5 C 168.0 74.0, 169.0 83.0, 165.0 92.5 C 161.0 102.0, 153.5 110.5, 145.0 116.5 Z"/>' +
          '<path class="mars-dust-vortex-hi char-micro" fill="#FAD49B" fill-opacity="0.68" stroke="none" d="M 151.0 122.0 C 162.5 115.0, 170.0 103.5, 171.0 91.0 C 168.0 102.0, 160.5 111.5, 150.0 118.0 Z"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="mars-dust-haze" fill="#F7A866" fill-opacity="0.46" stroke="none" d="M 36.0 114.0 C 66.0 106.0, 116.0 86.0, 164.0 63.0 L 164.0 80.0 C 122.0 102.0, 74.0 122.0, 36.0 132.0 Z"/>' +
          '<path class="mars-dust-haze" fill="#F7A866" fill-opacity="0.46" stroke="none" d="M 36.0 135.0 C 76.0 132.0, 118.0 118.0, 164.0 96.0 L 164.0 112.0 C 122.0 128.0, 80.0 138.0, 36.0 139.0 Z"/>' +
          '<path class="mars-dust-sheen" fill="#FAD49B" fill-opacity="0.34" stroke="none" d="M 36.0 123.0 C 74.0 114.0, 120.0 96.0, 164.0 70.0 L 164.0 78.0 C 122.0 102.0, 78.0 119.0, 36.0 128.0 Z"/>' +
          '<path class="mars-dust-sheen" fill="#FAD49B" fill-opacity="0.34" stroke="none" d="M 42.0 94.0 C 72.0 86.0, 114.0 73.0, 156.0 62.0 L 156.0 68.0 C 116.0 79.0, 74.0 91.0, 42.0 99.0 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="4.4" rx="4.2" ry="2.4" fill="#FF9E8A" fill-opacity="0.58"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="4.4" rx="4.2" ry="2.4" fill="#FF9E8A" fill-opacity="0.58"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.6 -10.2 Q -18.8 -9.2, -13.4 -6.0"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 24.6 -10.2 Q 18.8 -9.2, 13.4 -6.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.5" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -23.6 -5.8 L -13.4 -1.4 L -23.6 3.0"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.5" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 23.6 -5.8 L 13.4 -1.4 L 23.6 3.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -8.6 6.2 C -6.6 3.6, -4.6 3.6, -2.8 6.2 S 1.0 8.8, 2.8 6.2 S 6.8 3.6, 8.6 6.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mars-dust-ribbon">' +
          '<path class="mars-dust-ribbon-front" fill="#FAD49B" fill-opacity="0.78" stroke="none" d="M 32.0 116.5 C 54.0 132.0, 88.0 136.5, 124.0 132.0 C 147.0 129.0, 165.0 121.0, 174.5 106.0 C 179.0 98.5, 180.0 91.0, 177.5 85.0 C 178.5 92.0, 176.5 98.5, 171.5 104.5 C 161.0 118.0, 143.0 126.0, 118.0 129.0 C 84.0 133.0, 52.0 128.5, 32.0 116.5 Z"/>' +
          '<path class="mars-dust-ribbon-streak char-micro" fill="#F7A866" fill-opacity="0.62" stroke="none" d="M 48.0 126.5 C 76.0 134.5, 112.0 135.0, 140.0 129.0 C 156.0 125.5, 168.0 117.5, 174.5 105.5 C 167.5 119.5, 152.5 129.0, 132.0 133.0 C 103.0 138.0, 72.0 136.5, 48.0 126.5 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 22.5 104.5 C 21.5 96.5, 28.0 89.5, 36.5 90.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 27.5 117.5 C 32.0 122.5, 38.0 126.0, 45.0 128.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 164.0 70.5 C 173.5 70.5, 181.5 78.5, 181.5 89.5"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 181.0 98.5 C 178.5 111.5, 169.5 122.5, 156.5 129.0"/>' +
          '<circle class="mars-dust-mote char-micro" cx="27.5" cy="88.5" r="1.6" fill="#F7A866" stroke="#231F1D" stroke-width="1.3"/>' +
          '<circle class="mars-dust-mote char-micro" cx="183.0" cy="79.5" r="1.7" fill="#FAD49B" stroke="#231F1D" stroke-width="1.3"/>' +
          '<circle class="mars-dust-mote char-micro" cx="174.5" cy="127.0" r="1.5" fill="#F7A866" stroke="#231F1D" stroke-width="1.3"/>' +
          '</g>',
        orbits: [
          {
            id: 'dust-inner',
            radius: 69,
            inclinationDeg: 74,
            tiltDeg: -22,
            eccentricity: 0.08,
            speed: 1.75,
            phaseDeg: 16,
            depthScale: 0.22,
            markup:
              '<circle class="mars-dust-pebble" cx="0" cy="0" r="2.8" fill="#D97A4A" stroke="#231F1D" stroke-width="1.6"/>' +
              '<circle class="mars-dust-pebble-hi char-micro" cx="-0.96" cy="-0.94" r="0.8" fill="#FAD49B" stroke="none"/>',
          },
          {
            id: 'dust-outer',
            radius: 83,
            inclinationDeg: 66,
            tiltDeg: 14,
            eccentricity: 0.12,
            speed: 1.05,
            phaseDeg: 195,
            depthScale: 0.18,
            markup:
              '<circle class="mars-dust-pebble" cx="0" cy="0" r="2.2" fill="#F0A56B" stroke="#231F1D" stroke-width="1.5"/>',
          },
        ],
        badgeMarkup: '',
      },
      'mars/hold-air': {
        id: 'mars/hold-air',
        planet: 'mars',
        label: 'Hold My Atmosphere',
        labelVi: 'Giữ Khí Quyển Mong Manh',
        astronomyNote: 'Do mất từ trường từ hàng tỷ năm trước, khí quyển mỏng của Sao Hỏa liên tục bị gió Mặt Trời thổi bay',
        backMarkup:
          '<g class="mars-aura-shatter">' +
          '<g class="mars-aura-shard mars-shard-n">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 74.8 42.63 A 64.5 64.5 0 0 1 124.16 42.2 L 119.05 46.69 A 58.5 58.5 0 0 0 79.99 47.03 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 74.8 42.63 A 64.5 64.5 0 0 1 124.16 42.2"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-ne">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 139.12 50.09 A 65 65 0 0 1 163.81 89.6 L 156.51 86.86 A 58.5 58.5 0 0 0 137.6 57.19 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 139.12 50.09 A 65 65 0 0 1 163.81 89.6"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-se">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 164.15 108.74 A 64.5 64.5 0 0 1 142.32 150.68 L 140.64 144.08 A 58.5 58.5 0 0 0 157.61 112.16 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 164.15 108.74 A 64.5 64.5 0 0 1 142.32 150.68"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-s">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 126.23 160.92 A 64.5 64.5 0 0 1 73.77 160.92 L 79.04 156.61 A 58.5 58.5 0 0 0 120.96 156.61 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 126.23 160.92 A 64.5 64.5 0 0 1 73.77 160.92"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-sw">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 57.68 150.68 A 64.5 64.5 0 0 1 35.98 109.86 L 42.57 113.16 A 58.5 58.5 0 0 0 59.36 144.08 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 57.68 150.68 A 64.5 64.5 0 0 1 35.98 109.86"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-nw">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 35.8 91.83 A 65 65 0 0 1 59.09 51.49 L 60.52 58.15 A 59 59 0 0 0 42.51 88.73 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 35.8 91.83 A 65 65 0 0 1 59.09 51.49"/>' +
          '</g>' +
          '</g>',
        surfaceMarkup:
          '<path class="mars-thin-air-glaze" fill="#BAE6FD" fill-opacity="0.24" stroke="none" d="M 129.0 51.0 C 145.0 68.0, 152.0 96.0, 145.5 124.5 L 158.0 124.5 L 158.0 50.0 Z"/>' +
          '<path class="mars-thin-air-glaze" fill="#BAE6FD" fill-opacity="0.20" stroke="none" d="M 71.0 51.0 C 55.0 68.0, 48.0 96.0, 54.5 124.5 L 42.0 124.5 L 42.0 50.0 Z"/>',
        coreMarkup:
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M -24.8 -9.8 Q -19.0 -11.4, -13.2 -12.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 13.2 -12.6 Q 19.0 -11.4, 24.8 -9.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.2" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-sclera" cx="-18.2" cy="-1.6" r="6.8" fill="#FFFDF8" stroke="none"/>' +
          '<path class="face-tear-pool" fill="#7DD3FC" stroke="none" d="M -24.2 1.2 C -21.6 5.2, -14.8 5.2, -12.2 1.2 C -15.0 3.0, -21.4 3.0, -24.2 1.2 Z"/>' +
          '<circle class="face-ink" cx="-16.2" cy="-2.7" r="2.1" fill="#231F1D"/>' +
          '<circle class="face-highlight face-micro" cx="-16.9" cy="-3.4" r="0.8" fill="#FFFDF8"/>' +
          '<circle class="face-highlight" cx="-21.4" cy="2.6" r="1.2" fill="#FFFDF8"/>' +
          '<circle class="face-highlight face-micro" cx="-19.0" cy="3.5" r="0.7" fill="#FFFDF8"/>' +
          '<circle class="face-stroke" cx="-18.2" cy="-1.6" r="6.8" fill="none" stroke="#231F1D" stroke-width="2.5"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.2" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-sclera" cx="18.2" cy="-1.6" r="6.8" fill="#FFFDF8" stroke="none"/>' +
          '<path class="face-tear-pool" fill="#7DD3FC" stroke="none" d="M 12.2 1.2 C 14.8 5.2, 21.6 5.2, 24.2 1.2 C 21.4 3.0, 15.0 3.0, 12.2 1.2 Z"/>' +
          '<circle class="face-ink" cx="20.2" cy="-2.7" r="2.1" fill="#231F1D"/>' +
          '<circle class="face-highlight face-micro" cx="19.5" cy="-3.4" r="0.8" fill="#FFFDF8"/>' +
          '<circle class="face-highlight" cx="15.0" cy="2.6" r="1.2" fill="#FFFDF8"/>' +
          '<circle class="face-highlight face-micro" cx="17.4" cy="3.5" r="0.7" fill="#FFFDF8"/>' +
          '<circle class="face-stroke" cx="18.2" cy="-1.6" r="6.8" fill="none" stroke="#231F1D" stroke-width="2.5"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="7.8">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -9.6 7.8 C -7.4 4.6, -5.0 4.6, -3.0 7.8 S 1.4 11.0, 3.4 7.8 S 7.6 4.6, 9.6 7.8"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mars-aura-burst">' +
          '<g class="mars-aura-shard mars-shard-n">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 105.39 25.01 L 107.39 29.84 L 104.81 33.27 L 102.73 29.52 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 133.5 43.98 L 137 37.91"/>' +
          '<circle class="mars-air-puff" cx="84.2" cy="27.66" r="2.4" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="122.8" cy="27.41" r="1.7" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-ne">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 172.73 72.62 L 169.08 76.76 L 164.63 75.89 L 167.22 72.18 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 166.96 99.66 L 174.95 99.38"/>' +
          '<circle class="mars-air-puff" cx="176.3" cy="85.78" r="2.3" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="161.35" cy="60.62" r="1.6" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-se">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 169.03 138.71 L 163.80 138.58 L 161.72 134.82 L 166.00 134.44 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 135.5 158.82 L 139.21 164.76"/>' +
          '<circle class="mars-air-puff" cx="174.98" cy="123.5" r="2.4" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="157.22" cy="153.52" r="1.7" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-s">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 97.28 179.90 L 94.98 174.87 L 97.58 171.16 L 99.92 175.05 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 64.5 158.82 L 60.79 164.76"/>' +
          '<circle class="mars-air-puff" cx="116.01" cy="177.32" r="2.3" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="78.5" cy="176.98" r="1.7" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-sw">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 26.07 127.45 L 29.74 123.72 L 33.90 124.76 L 31.26 128.14 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 33.01 100.83 L 25.01 100.69"/>' +
          '<circle class="mars-air-puff" cx="22.96" cy="114.2" r="2.3" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="36.4" cy="141.74" r="1.6" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-nw">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 25.29 77.72 L 30.32 76.97 L 32.95 80.21 L 28.92 81.29 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 65.49 44.57 L 61.89 38.57"/>' +
          '<circle class="mars-air-puff" cx="59.2" cy="36.7" r="2.2" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="31.58" cy="62.5" r="1.6" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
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
})(typeof globalThis !== 'undefined' ? globalThis : window);

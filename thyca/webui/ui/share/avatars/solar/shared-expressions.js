(function (root) {
  'use strict';

  const EXPRESSION_ORDER = [
    'happy',
    'thinking',
    'calm',
    'confused',
    'smug',
    'excited',
    'alert',
    'sleep',
    'error',
    'hype',
    'scared',
    'angry',
    'love',
    'focused',
  ];

  const THYCA_STATE_MAP = {
    idle: 'happy',
    waiting: 'calm',
    thinking: 'thinking',
    working: 'smug',
    writing: 'focused',
    done: 'excited',
    confused: 'confused',
    error: 'error',
    mention: 'alert',
    offline: 'sleep',
    group: 'hype',
  };

  const SHARED_EXPRESSIONS = {
    happy: {
      id: 'happy',
      label: 'Happy',
      labelVi: 'Mặc định / Vui',
      thycaStates: ['idle'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.2" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.2" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.5" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="-18" cy="-1.5" rx="4.4" ry="5.5" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-19.4" cy="-3.4" r="1.5" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.5" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="18" cy="-1.5" rx="4.4" ry="5.5" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="16.6" cy="-3.4" r="1.5" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.5 1.8 C -6.8 6.4, -1.4 6.6, 0 2.5 C 1.4 6.6, 6.8 6.4, 7.5 1.8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    thinking: {
      id: 'thinking',
      label: 'Thinking',
      labelVi: 'Thông minh / Phân tích',
      thycaStates: ['thinking'],
      coreMarkup:
        '<path class="face-glasses-lens" fill="#FFFDF8" fill-opacity="0.34" stroke="none" d="M -24.2 -10.5 L -10.8 -10.5 C -8.7 -10.5, -7.0 -8.8, -7.0 -6.7 L -7.0 2.7 C -7.0 4.8, -8.7 6.5, -10.8 6.5 L -24.2 6.5 C -26.3 6.5, -28.0 4.8, -28.0 2.7 L -28.0 -6.7 C -28.0 -8.8, -26.3 -10.5, -24.2 -10.5 Z"/>' +
        '<path class="face-glasses-lens" fill="#FFFDF8" fill-opacity="0.34" stroke="none" d="M 10.8 -10.5 L 24.2 -10.5 C 26.3 -10.5, 28.0 -8.8, 28.0 -6.7 L 28.0 2.7 C 28.0 4.8, 26.3 6.5, 24.2 6.5 L 10.8 6.5 C 8.7 6.5, 7.0 4.8, 7.0 2.7 L 7.0 -6.7 C 7.0 -8.8, 8.7 -10.5, 10.8 -10.5 Z"/>' +
        '<path class="face-glasses-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.78" stroke-width="1.8" stroke-linecap="round" d="M -24.2 -7.2 L -19.8 -2.6"/>' +
        '<path class="face-glasses-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.78" stroke-width="1.8" stroke-linecap="round" d="M 10.8 -7.2 L 15.2 -2.6"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-16.2" data-eye-cy="-2.4" data-blinkable="true" data-gaze-range="2.4">' +
        '<circle class="face-ink" cx="-16.2" cy="-2.4" r="3.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-17.3" cy="-3.6" r="1.15" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.8" data-eye-cy="-2.4" data-blinkable="true" data-gaze-range="2.4">' +
        '<circle class="face-ink" cx="18.8" cy="-2.4" r="3.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="17.7" cy="-3.6" r="1.15" fill="#FFFDF8"/>' +
        '</g>' +
        '<path class="face-glasses-outline" fill="none" stroke="#231F1D" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" d="M -24.2 -10.5 L -10.8 -10.5 C -8.7 -10.5, -7.0 -8.8, -7.0 -6.7 L -7.0 2.7 C -7.0 4.8, -8.7 6.5, -10.8 6.5 L -24.2 6.5 C -26.3 6.5, -28.0 4.8, -28.0 2.7 L -28.0 -6.7 C -28.0 -8.8, -26.3 -10.5, -24.2 -10.5 Z"/>' +
        '<path class="face-glasses-outline" fill="none" stroke="#231F1D" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" d="M 10.8 -10.5 L 24.2 -10.5 C 26.3 -10.5, 28.0 -8.8, 28.0 -6.7 L 28.0 2.7 C 28.0 4.8, 26.3 6.5, 24.2 6.5 L 10.8 6.5 C 8.7 6.5, 7.0 4.8, 7.0 2.7 L 7.0 -6.7 C 7.0 -8.8, 8.7 -10.5, 10.8 -10.5 Z"/>' +
        '<path class="face-glasses-outline" fill="none" stroke="#231F1D" stroke-width="4.2" stroke-linecap="round" d="M -7.0 -2.6 Q 0 -4.8, 7.0 -2.6"/>' +
        '<path class="face-glasses-gold" fill="none" stroke="#F4B93B" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M -24.2 -10.5 L -10.8 -10.5 C -8.7 -10.5, -7.0 -8.8, -7.0 -6.7 L -7.0 2.7 C -7.0 4.8, -8.7 6.5, -10.8 6.5 L -24.2 6.5 C -26.3 6.5, -28.0 4.8, -28.0 2.7 L -28.0 -6.7 C -28.0 -8.8, -26.3 -10.5, -24.2 -10.5 Z"/>' +
        '<path class="face-glasses-gold" fill="none" stroke="#F4B93B" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 10.8 -10.5 L 24.2 -10.5 C 26.3 -10.5, 28.0 -8.8, 28.0 -6.7 L 28.0 2.7 C 28.0 4.8, 26.3 6.5, 24.2 6.5 L 10.8 6.5 C 8.7 6.5, 7.0 4.8, 7.0 2.7 L 7.0 -6.7 C 7.0 -8.8, 8.7 -10.5, 10.8 -10.5 Z"/>' +
        '<path class="face-glasses-gold" fill="none" stroke="#F4B93B" stroke-width="2.0" stroke-linecap="round" d="M -7.0 -2.6 Q 0 -4.8, 7.0 -2.6"/>' +
        '<g class="mouth-group" data-mouth-cy="9.5">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" d="M -3.5 10.2 Q 2.2 11.0, 7.4 8.0"/>' +
        '</g>',
      badgeMarkup: '',
    },
    calm: {
      id: 'calm',
      label: 'Calm',
      labelVi: 'Bình tĩnh / Đơ',
      thycaStates: ['waiting'],
      coreMarkup:
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.8" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="-18" cy="-1.8" rx="4.3" ry="5.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-18" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.8" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="18" cy="-1.8" rx="4.3" ry="5.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="18" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.8">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -7.8 5.2 C -2.2 5.4, 3.2 5.4, 8.6 3.0"/>' +
        '</g>',
      badgeMarkup: '',
    },
    confused: {
      id: 'confused',
      label: 'Confused',
      labelVi: 'Bối rối',
      thycaStates: ['confused'],
      coreMarkup:
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -24.2 -9.4 Q -19.5 -11.4, -14.8 -8.8"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 9.4 -7.4 Q 14.0 -9.4, 18.6 -7.6"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-19.5" data-eye-cy="-2.8" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="-19.5" cy="-2.8" rx="4.0" ry="4.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-20.7" cy="-4.0" r="1.15" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="13.8" data-eye-cy="-1.4" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="13.8" cy="-1.4" rx="3.2" ry="3.6" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="12.7" cy="-2.5" r="1.0" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="5.4">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -10.5 5.4 C -8.5 2.0, -5.5 2.0, -3.5 5.4 S 1.5 8.8, 3.5 5.4 S 8.5 2.0, 10.5 5.4"/>' +
        '</g>' +
        '<g class="face-sweat-group">' +
        '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 28.0 -12.6 C 26.4 -9.4, 24.6 -7.2, 24.6 -5.2 C 24.6 -3.2, 26.1 -1.8, 28.0 -1.8 C 29.9 -1.8, 31.4 -3.2, 31.4 -5.2 C 31.4 -7.2, 29.6 -9.4, 28.0 -12.6 Z"/>' +
        '<circle class="face-highlight face-micro" cx="26.8" cy="-5.4" r="0.95" fill="#FFFDF8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    smug: {
      id: 'smug',
      label: 'Smug',
      labelVi: 'Tinh nghịch / Tự tin',
      thycaStates: ['working'],
      coreMarkup:
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-0.5" data-blinkable="true" data-gaze-range="2.4">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M -23.0 -3.6 L -12.4 -1.6 C -12.6 2.8, -15.2 5.0, -18.2 4.6 C -21.2 4.2, -23.2 1.2, -23.0 -3.6 Z"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" d="M -24.5 -3.9 L -11.4 -1.4"/>' +
        '<circle class="face-highlight" cx="-19.2" cy="0.2" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-0.5" data-blinkable="true" data-gaze-range="2.4">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M 12.4 -1.6 L 23.0 -3.6 C 23.2 1.2, 21.2 4.2, 18.2 4.6 C 15.2 5.0, 12.6 2.8, 12.4 -1.6 Z"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" d="M 11.4 -1.4 L 24.5 -3.9"/>' +
        '<circle class="face-highlight" cx="16.4" cy="0.2" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.2">' +
        '<path class="face-teeth" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -8.8 5.2 C -2.8 6.4, 3.8 5.6, 10.6 1.8 C 9.4 7.8, 3.8 10.6, -1.8 10.2 C -5.8 9.9, -8.2 7.8, -8.8 5.2 Z"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 1.5 5.4 L 2.2 9.8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    excited: {
      id: 'excited',
      label: 'Excited',
      labelVi: 'Phấn khích / Xong việc',
      thycaStates: ['done'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.2" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<ellipse class="face-blush face-micro" cx="25.2" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.5" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="-18.5" cy="-2.2" rx="4.8" ry="6.0" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-20.0" cy="-4.4" r="2.0" fill="#FFFDF8"/>' +
        '<circle class="face-highlight" cx="-16.4" cy="0.6" r="1.05" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.5" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="18.5" cy="-2.2" rx="4.8" ry="6.0" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="17.0" cy="-4.4" r="2.0" fill="#FFFDF8"/>' +
        '<circle class="face-highlight" cx="20.6" cy="0.6" r="1.05" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.0">' +
        '<path class="face-mouth-interior" fill="#3A1F1D" stroke="none" d="M -9.2 1.6 C -3.0 0.9, 3.0 0.9, 9.2 1.6 C 9.2 8.4, 5.2 11.4, 0 11.4 C -5.2 11.4, -9.2 8.4, -9.2 1.6 Z"/>' +
        '<path class="face-tongue" fill="#F27B72" stroke="none" d="M -5.4 8.2 C -3.4 5.8, 3.4 5.8, 5.4 8.2 C 3.8 10.0, 2.0 10.6, 0 10.6 C -2.0 10.6, -3.8 10.0, -5.4 8.2 Z"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 1.6 C -3.0 0.9, 3.0 0.9, 9.2 1.6 C 9.2 8.4, 5.2 11.4, 0 11.4 C -5.2 11.4, -9.2 8.4, -9.2 1.6 Z"/>' +
        '</g>' +
        '<g class="face-sparks">' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -25.5 -8.2 L -30.2 -12.2"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -28.2 -4.0 L -32.6 -5.2"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 25.5 -8.2 L 30.2 -12.2"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 28.2 -4.0 L 32.6 -5.2"/>' +
        '</g>',
      badgeMarkup: '',
    },
    alert: {
      id: 'alert',
      label: 'Alert',
      labelVi: 'Ngạc nhiên / Cảnh báo',
      thycaStates: ['mention'],
      coreMarkup:
        '<circle class="face-sclera" cx="-18.0" cy="-2.0" r="6.4" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="2.8">' +
        '<circle class="face-ink" cx="-18.0" cy="-2.0" r="2.2" fill="#231F1D"/>' +
        '</g>' +
        '<circle class="face-sclera" cx="18.0" cy="-2.0" r="6.4" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="2.8">' +
        '<circle class="face-ink" cx="18.0" cy="-2.0" r="2.2" fill="#231F1D"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="5.8">' +
        '<ellipse class="face-mouth-o" cx="0" cy="5.8" rx="3.8" ry="4.5" fill="#3A1F1D" stroke="#231F1D" stroke-width="2.4"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion">' +
        '<path class="face-badge-stroke" fill="none" stroke="#231F1D" stroke-width="4.3" stroke-linecap="round" d="M 1.2 -10.5 Q 0.4 -5.0, -0.4 0.6"/>' +
        '<circle class="face-badge-fill" cx="-1.0" cy="6.6" r="2.6" fill="#231F1D"/>' +
        '</g>',
    },
    sleep: {
      id: 'sleep',
      label: 'Sleep',
      labelVi: 'Ngủ / Nghỉ ngơi',
      thycaStates: ['offline'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.45"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.45"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -23.5 -2.4 C -21.6 2.8, -14.4 2.8, -12.5 -2.4"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M 12.5 -2.4 C 14.4 2.8, 21.6 2.8, 23.5 -2.4"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M -4.2 5.4 Q 0 7.4, 4.2 5.4"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion">' +
        '<path class="face-badge-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 3.2 L -4.4 3.2 L -9.0 8.2 L -4.0 8.2"/>' +
        '<path class="face-badge-stroke" fill="none" stroke="#231F1D" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" d="M -3.0 -4.8 L 3.8 -4.8 L -2.8 2.4 L 4.0 2.4"/>' +
        '<path class="face-badge-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 5.6 -10.8 L 10.2 -10.8 L 5.8 -6.0 L 10.4 -6.0"/>' +
        '</g>',
    },
    error: {
      id: 'error',
      label: 'Error',
      labelVi: 'Báo lỗi / Xỉu ngang',
      thycaStates: ['error'],
      coreMarkup:
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M -22.2 -6.2 L -13.8 2.2"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M -13.8 -6.2 L -22.2 2.2"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M 13.8 -6.2 L 22.2 2.2"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M 22.2 -6.2 L 13.8 2.2"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.2">' +
        '<path class="face-tongue" fill="#F27B72" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 1.0 4.6 C 1.0 10.8, 8.2 10.8, 8.2 4.6"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.4" stroke-linecap="round" d="M 4.6 5.2 L 4.6 8.0"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -8.2 5.6 Q 0 3.2, 8.8 5.2"/>' +
        '</g>',
      badgeMarkup: '',
    },
    hype: {
      id: 'hype',
      label: 'Hype',
      labelVi: 'Hăng say / Họp nhóm',
      thycaStates: ['group'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.2" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="2.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -22.8 -6.6 L -13.6 -1.8 L -22.8 3.0"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.2" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="2.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 22.8 -6.6 L 13.6 -1.8 L 22.8 3.0"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.4">' +
        '<path class="face-tongue" fill="#F27B72" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -6.2 4.8 L 0 -0.4 L 6.2 4.8 C 3.8 8.8, -3.8 8.8, -6.2 4.8 Z"/>' +
        '</g>',
      badgeMarkup: '',
    },
    scared: {
      id: 'scared',
      label: 'Scared',
      labelVi: 'Run sợ / Tái mặt',
      thycaStates: [],
      coreMarkup:
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.4 -9.6 Q -18.8 -10.8, -13.2 -12.6"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 13.2 -12.6 Q 18.8 -10.8, 24.4 -9.6"/>' +
        '<circle class="face-sclera" cx="-18.2" cy="-2.0" r="6.2" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.2" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="2.0">' +
        '<circle class="face-ink" cx="-18.2" cy="-2.0" r="1.9" fill="#231F1D"/>' +
        '<circle class="face-highlight face-micro" cx="-18.9" cy="-2.7" r="0.65" fill="#FFFDF8"/>' +
        '</g>' +
        '<circle class="face-sclera" cx="18.2" cy="-2.0" r="6.2" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-right" data-eye-cx="18.2" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="2.0">' +
        '<circle class="face-ink" cx="18.2" cy="-2.0" r="1.9" fill="#231F1D"/>' +
        '<circle class="face-highlight face-micro" cx="17.5" cy="-2.7" r="0.65" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="face-sweat-group face-micro">' +
        '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 28.4 -12.2 C 27.0 -9.6, 25.6 -7.6, 25.6 -6.0 C 25.6 -4.4, 26.8 -3.2, 28.4 -3.2 C 30.0 -3.2, 31.2 -4.4, 31.2 -6.0 C 31.2 -7.6, 29.8 -9.6, 28.4 -12.2 Z"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="7.2">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 7.2 C -7.4 4.2, -5.2 4.2, -3.4 7.2 S 0.8 10.2, 2.8 7.2 S 7.2 4.2, 9.2 7.2"/>' +
        '</g>',
      badgeMarkup: '',
    },
    angry: {
      id: 'angry',
      label: 'Angry',
      labelVi: 'Bực / Phồng má dỗi',
      thycaStates: [],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.6" rx="4.6" ry="2.6" fill="#F26B5E" fill-opacity="0.62"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.6" rx="4.6" ry="2.6" fill="#F26B5E" fill-opacity="0.62"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -26.4 3.4 C -29.2 4.8, -28.8 8.0, -24.8 8.8"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 26.4 3.4 C 29.2 4.8, 28.8 8.0, 24.8 8.8"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -24.6 -9.6 L -12.4 -5.4"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M 24.6 -9.6 L 12.4 -5.4"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-0.4" data-blinkable="true" data-gaze-range="1.8">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M -22.8 -5.0 L -13.0 -2.4 C -13.2 2.4, -15.6 4.4, -18.2 4.2 C -21.0 4.0, -23.0 1.4, -22.8 -5.0 Z"/>' +
        '<circle class="face-highlight" cx="-19.2" cy="-0.4" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-0.4" data-blinkable="true" data-gaze-range="1.8">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M 13.0 -2.4 L 22.8 -5.0 C 23.0 1.4, 21.0 4.0, 18.2 4.2 C 15.6 4.4, 13.2 2.4, 13.0 -2.4 Z"/>' +
        '<circle class="face-highlight" cx="16.8" cy="-0.4" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.2">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -6.8 7.4 C -5.2 3.2, -1.4 3.2, 0 6.0 C 1.4 3.2, 5.2 3.2, 6.8 7.4"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion">' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -6.5 -2.2 Q -2.2 -2.2, -2.2 -6.5"/>' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M 6.5 -2.2 Q 2.2 -2.2, 2.2 -6.5"/>' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -6.5 2.2 Q -2.2 2.2, -2.2 6.5"/>' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M 6.5 2.2 Q 2.2 2.2, 2.2 6.5"/>' +
        '</g>',
    },
    love: {
      id: 'love',
      label: 'Love',
      labelVi: 'Yêu thích / Mắt tim',
      thycaStates: [],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.8" cy="4.8" rx="4.8" ry="2.6" fill="#F472B6" fill-opacity="0.62"/>' +
        '<ellipse class="face-blush face-micro" cx="25.8" cy="4.8" rx="4.8" ry="2.6" fill="#F472B6" fill-opacity="0.62"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-2.0" data-blinkable="true" data-gaze-range="2.2">' +
        '<path class="face-heart-eye" fill="#F472B6" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -18.0 -5.2 C -19.6 -8.0, -23.8 -7.4, -23.8 -3.4 C -23.8 0.0, -20.6 2.2, -18.0 3.8 C -15.4 2.2, -12.2 0.0, -12.2 -3.4 C -12.2 -7.4, -16.4 -8.0, -18.0 -5.2 Z"/>' +
        '<circle class="face-highlight" cx="-20.4" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-2.0" data-blinkable="true" data-gaze-range="2.2">' +
        '<path class="face-heart-eye" fill="#F472B6" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 18.0 -5.2 C 16.4 -8.0, 12.2 -7.4, 12.2 -3.4 C 12.2 0.0, 15.4 2.2, 18.0 3.8 C 20.6 2.2, 23.8 0.0, 23.8 -3.4 C 23.8 -7.4, 19.6 -8.0, 18.0 -5.2 Z"/>' +
        '<circle class="face-highlight" cx="15.6" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.4">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -8.4 1.8 C -7.0 7.2, -1.4 7.2, 0 2.6 C 1.4 7.2, 7.0 7.2, 8.4 1.8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    focused: {
      id: 'focused',
      label: 'Focused',
      labelVi: 'Tập trung / Đang viết',
      thycaStates: ['writing'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.2" cy="4.6" rx="3.8" ry="2.0" fill="#F28B7D" fill-opacity="0.34"/>' +
        '<ellipse class="face-blush face-micro" cx="25.2" cy="4.6" rx="3.8" ry="2.0" fill="#F28B7D" fill-opacity="0.34"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M -23.8 -8.2 Q -18.0 -8.8, -12.4 -7.4"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 12.4 -7.4 Q 18.0 -8.8, 23.8 -8.2"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-1.4" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="-18.0" cy="-1.2" rx="4.3" ry="4.4" fill="#231F1D"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M -23.2 -4.8 L -12.8 -4.4"/>' +
        '<circle class="face-highlight" cx="-19.2" cy="-2.4" r="1.35" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-1.4" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="18.0" cy="-1.2" rx="4.3" ry="4.4" fill="#231F1D"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M 12.8 -4.4 L 23.2 -4.8"/>' +
        '<circle class="face-highlight" cx="16.8" cy="-2.4" r="1.35" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" d="M -5.4 6.0 Q 0 7.0, 5.8 5.0"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion face-typing-dots">' +
        '<circle class="face-badge-fill" cx="-6.8" cy="1.2" r="2.2" fill="#231F1D"/>' +
        '<circle class="face-badge-fill" cx="0" cy="1.2" r="2.2" fill="#231F1D"/>' +
        '<circle class="face-badge-fill" cx="6.8" cy="1.2" r="2.2" fill="#231F1D"/>' +
        '</g>',
    },
  };
  root.SolarSharedExpressions = {
    EXPRESSION_ORDER: EXPRESSION_ORDER,
    THYCA_STATE_MAP: THYCA_STATE_MAP,
    SHARED_EXPRESSIONS: SHARED_EXPRESSIONS,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

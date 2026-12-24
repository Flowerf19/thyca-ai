(function (root) {
  'use strict';

  const PAPER = [0.0024, 0.0118];
  const FULL = 0.12, FAINT = 0.42, STEP = 0.004;
  const RECIPES = {
    light: {
      sky: { light: 0.93, paper: 0.5, tint: 0.033 },
      sheet: { light: 0.984, paper: 0.55, tint: 0.004 },
      raised: { light: 0.996, paper: 0.25, tint: 0.001 },
      bubble: { light: 0.93, paper: 0.25, tint: 0.042 },
      chip: { light: 0.958, paper: 0.4, tint: 0.018 },
      line: { light: 0.888, paper: 0.5, tint: 0.026 },
      ink: { light: 0.25, paper: 0.4, tint: 0.008 },
      muted: { light: 0.5, paper: 0.7, tint: 0.022, on: ['sky', 'bubble', 'sheet'], ratio: 4.6 },
      name: { light: 0.46, tint: 0.115, on: ['sky', 'bubble', 'sheet', 'chip'], ratio: 4.6 },
      edge: { light: 0.66, tint: 0.085, on: ['raised', 'sheet', 'sky'], ratio: 3.05 },
      fill: { light: 0.52, tint: 0.125, on: ['label'], ratio: 5 },
      press: { light: 0.45, tint: 0.115, on: ['label'], ratio: 5 },
      label: { light: 0.995, tint: 0.004 },
    },
    dark: {
      sky: { light: 0.192, paper: 0.4, tint: 0.024 },
      sheet: { light: 0.238, paper: 0.45, tint: 0.01 },
      raised: { light: 0.278, paper: 0.4, tint: 0.013 },
      bubble: { light: 0.35, paper: 0.2, tint: 0.046 },
      chip: { light: 0.312, paper: 0.3, tint: 0.02 },
      line: { light: 0.36, paper: 0.4, tint: 0.024 },
      ink: { light: 0.925, paper: 0.9, tint: 0.006 },
      muted: { light: 0.75, paper: 0.8, tint: 0.022, on: ['sky', 'bubble', 'sheet'], ratio: 4.6 },
      name: { light: 0.82, tint: 0.095, on: ['sky', 'bubble', 'sheet', 'chip'], ratio: 4.6 },
      edge: { light: 0.6, tint: 0.075, on: ['raised', 'sheet', 'sky'], ratio: 3.05 },
      fill: { light: 0.8, tint: 0.11, on: ['label'], ratio: 5 },
      press: { light: 0.87, tint: 0.09, on: ['label'], ratio: 5 },
      label: { light: 0.21, tint: 0.02 },
    },
  };

  const cube = (v) => v * v * v;
  const linear = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  const encoded = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);

  function toLab(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => linear(parseInt(hex.slice(i, i + 2), 16) / 255));
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
  }
  function toLinear([light, a, b]) {
    const l = cube(light + 0.3963377774 * a + 0.2158037573 * b), m = cube(light - 0.1055613458 * a - 0.0638541728 * b), s = cube(light - 0.0894841775 * a - 1.291485548 * b);
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
  }
  const inside = (channels) => channels.every((v) => v > -0.0005 && v < 1.0005);
  function toHex([light, a, b]) {
    let low = 0, high = 1;
    if (!inside(toLinear([light, a, b]))) for (let i = 0; i < 18; i++) { const mid = (low + high) / 2; if (inside(toLinear([light, a * mid, b * mid]))) low = mid; else high = mid; }
    else low = 1;
    return `#${toLinear([light, a * low, b * low]).map((v) => Math.round(encoded(Math.min(1, Math.max(0, v))) * 255).toString(16).padStart(2, '0')).join('')}`;
  }
  const glow = (hex) => { const [r, g, b] = [1, 3, 5].map((i) => linear(parseInt(hex.slice(i, i + 2), 16) / 255)); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  function contrast(one, two) {
    const [high, low] = [glow(one), glow(two)].sort((a, b) => b - a);
    return (high + 0.05) / (low + 0.05);
  }

  const done = new Map();
  /** Turns one bot colour into every colour of the page. Lightness is fixed per role, so only hue and strength change between bots. */
  function themeOf(source, mode) {
    const key = source + mode;
    if (!done.has(key)) done.set(key, blendAll(source, mode));
    return done.get(key);
  }
  function blendAll(source, mode) {
    const recipe = RECIPES[mode], [, a, b] = toLab(source), chroma = Math.hypot(a, b) || 1e-6, strength = Math.min(1, Math.max(FAINT, chroma / FULL));
    const theme = {}, away = mode === 'light' ? -STEP : STEP;
    const blend = ({ light, paper = 0, tint }) => toHex([light, PAPER[0] * paper + a / chroma * tint * strength, PAPER[1] * paper + b / chroma * tint * strength]);
    const order = Object.keys(recipe).sort((one, two) => Number(Boolean(recipe[one].on)) - Number(Boolean(recipe[two].on)));
    order.forEach((role) => {
      let part = recipe[role];
      theme[role] = blend(part);
      while (part.on && part.on.some((other) => contrast(theme[role], theme[other]) < part.ratio)) {
        part = { ...part, light: part.light + away };
        theme[role] = blend(part);
      }
    });
    return theme;
  }

  root.AgentTheme = { themeOf, contrast };
})(window);

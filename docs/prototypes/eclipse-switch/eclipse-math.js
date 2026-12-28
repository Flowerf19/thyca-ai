(function (root) {
  'use strict';

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smoothstep = (a, b, x) => {
    const t = clamp((x - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  };
  const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const lerpRgb = (a, b, t) => a.map((v, i) => lerp(v, b[i], t));
  const viewSize = () => [root.document.documentElement.clientWidth, root.document.documentElement.clientHeight];

  root.EclipseMath = { clamp, lerp, smoothstep, hexRgb, lerpRgb, viewSize };
})(window);

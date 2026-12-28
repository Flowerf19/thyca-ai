(function (root) {
  'use strict';

  const { CatBody, CRITTERS, PLANETS, EXPRESSIONS } = root;
  const { smoothstep, hexRgb, lerpRgb } = root.EclipseMath;

  const MOON_R = 11.4;
  const SUN_R = 10.3;
  const SUN_CX = 48;
  const MOON_HOME_X = 16;
  const TRAVEL = SUN_CX - MOON_HOME_X;
  const BODY_R = 56;
  const FIT = { small: { bold: 1.7, spread: 1.35, drop: 5, plain: true }, large: { bold: 1.25, spread: 1.1, drop: 1 } };

  const rgbCss = (rgb) => `rgb(${Math.round(rgb[0])},${Math.round(rgb[1])},${Math.round(rgb[2])})`;
  const trackSkin = (color) => ['light', 'dark'].map((mode) => {
    const theme = root.AgentTheme.themeOf(color, mode);
    const blend = (one, two, t) => lerpRgb(hexRgb(theme[one]), hexRgb(theme[two]), t);
    return { rim: blend('line', 'muted', 0.25), top: blend('line', 'muted', 0.32), bottom: blend('chip', 'raised', 0.15) };
  });

  function svgMarkup(id, large) {
    const fit = large ? FIT.large : FIT.small, line = large ? 1 : 2.6, outline = CatBody.bodyPath(0, 0);
    const cat = (name, look, mood) => CatBody.still(look, mood, { id: `${id}-${name}`, line, fit });
    const moonlit = { ...CRITTERS.moon, lean: -90 };
    return `<svg class="eclipse-art" viewBox="0 0 64 32" aria-hidden="true" focusable="false">
  <defs>
    <linearGradient id="${id}-track" x1="0" y1="0" x2="0" y2="1">
      <stop class="eclipse-track-top" offset="0" />
      <stop class="eclipse-track-bottom" offset="1" />
    </linearGradient>
    <radialGradient id="${id}-halo">
      <stop offset="0.4" stop-color="#FFC13D" stop-opacity="0.75" />
      <stop offset="0.66" stop-color="#FF8A1C" stop-opacity="0.26" />
      <stop offset="1" stop-color="#FF8A1C" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="${id}-coronahalo">
      <stop offset="0.36" stop-color="#FFF3C4" stop-opacity="0.6" />
      <stop offset="0.6" stop-color="#FFF3C4" stop-opacity="0.18" />
      <stop offset="1" stop-color="#FFF3C4" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="${id}-flash">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.98" />
      <stop offset="0.35" stop-color="#FFF3C4" stop-opacity="0.6" />
      <stop offset="1" stop-color="#FFC24A" stop-opacity="0" />
    </radialGradient>
    <clipPath id="${id}-clip"><rect x="1.3" y="1.3" width="61.4" height="29.4" rx="14.7" /></clipPath>
  </defs>
  <rect class="eclipse-track-rim" x="0.4" y="0.4" width="63.2" height="31.2" rx="15.6" />
  <rect x="1.3" y="1.3" width="61.4" height="29.4" rx="14.7" fill="url(#${id}-track)" />
  <g clip-path="url(#${id}-clip)">
    <circle class="e-halo" cx="${SUN_CX}" cy="16" r="21" fill="url(#${id}-halo)" />
    <circle class="e-corona-halo" cx="${SUN_CX}" cy="16" r="27" fill="url(#${id}-coronahalo)" opacity="0" />
    <g transform="translate(${SUN_CX} 16.5) scale(${SUN_R / BODY_R})">
      <g class="e-sun-calm">${cat('sun', PLANETS.sun, EXPRESSIONS.LIST.happy)}</g>
      <g class="e-sun-alert" display="none">${cat('sun-alert', PLANETS.sun, EXPRESSIONS.LIST.alert)}</g>
      <path class="e-ember" d="${outline}" fill="#E9651F" opacity="0" />
    </g>
    <g class="e-moon">
      <g transform="scale(${MOON_R / BODY_R})">
        <path class="e-corona-soft" d="${outline}" fill="none" stroke="#FFF3C4" stroke-width="14" stroke-linejoin="round" opacity="0" />
        <path class="e-corona" d="${outline}" fill="none" stroke="#FFFBE0" stroke-width="6" stroke-linejoin="round" opacity="0" />
        ${cat('moon', moonlit, EXPRESSIONS.MOON.doze)}
        <g class="e-shadow" opacity="0" style="--planet-ink:#A79CCB">${cat('shadow', CRITTERS.shadow, EXPRESSIONS.MOON.doze)}</g>
      </g>
    </g>
    <g class="e-diamond" opacity="0">
      <circle r="7.5" fill="url(#${id}-flash)" />
      <path d="M -5.4 0 L -0.85 -0.85 L 0 -5.4 L 0.85 -0.85 L 5.4 0 L 0.85 0.85 L 0 5.4 L -0.85 0.85 Z" fill="#FFFBE0" />
    </g>
  </g>
</svg>`;
  }

  function buildRefs(button) {
    const q = (sel) => button.querySelector(sel);
    return {
      rim: q('.eclipse-track-rim'),
      trackTop: q('.eclipse-track-top'),
      trackBottom: q('.eclipse-track-bottom'),
      halo: q('.e-halo'),
      sunCalm: q('.e-sun-calm'),
      sunAlert: q('.e-sun-alert'),
      ember: q('.e-ember'),
      moon: q('.e-moon'),
      shadow: q('.e-shadow'),
      coronaHalo: q('.e-corona-halo'),
      corona: q('.e-corona'),
      coronaSoft: q('.e-corona-soft'),
      diamond: q('.e-diamond'),
    };
  }

  function renderProgress(refs, p, [light, dusk]) {
    const track = (part) => rgbCss(lerpRgb(light[part], dusk[part], p));
    refs.rim.setAttribute('fill', track('rim'));
    refs.trackTop.setAttribute('stop-color', track('top'));
    refs.trackBottom.setAttribute('stop-color', track('bottom'));
    const mx = MOON_HOME_X + TRAVEL * p;
    refs.moon.setAttribute('transform', `translate(${mx.toFixed(3)} 16.5)`);
    refs.shadow.setAttribute('opacity', smoothstep(0.38, 0.86, p).toFixed(3));
    const alarmed = p > 0.12;
    refs.sunCalm.setAttribute('display', alarmed ? 'none' : 'inline');
    refs.sunAlert.setAttribute('display', alarmed ? 'inline' : 'none');
    refs.ember.setAttribute('opacity', (0.6 * smoothstep(0.35, 0.9, p)).toFixed(3));
    refs.halo.setAttribute('opacity', (1 - smoothstep(0.55, 0.92, p)).toFixed(3));
    const corona = smoothstep(0.87, 0.975, p);
    refs.coronaHalo.setAttribute('opacity', corona.toFixed(3));
    refs.corona.setAttribute('opacity', corona.toFixed(3));
    refs.coronaSoft.setAttribute('opacity', (corona * 0.4).toFixed(3));
    const flash = Math.exp(-Math.pow((p - 0.942) / 0.03, 2));
    refs.diamond.setAttribute('transform', `translate(${(mx + MOON_R * 0.985).toFixed(2)} ${(16.5 - MOON_R * 0.17).toFixed(2)}) scale(${(0.65 + 0.45 * flash).toFixed(3)})`);
    refs.diamond.setAttribute('opacity', flash.toFixed(3));
  }

  function originOf(button) {
    const rect = button.getBoundingClientRect();
    const unit = rect.height / 32;
    const cx = rect.left + 48 * unit;
    const cy = rect.top + 16.5 * unit;
    const rim = MOON_R * unit;
    const maxRadius = Math.max(
      Math.hypot(cx, cy), Math.hypot(window.innerWidth - cx, cy),
      Math.hypot(cx, window.innerHeight - cy), Math.hypot(window.innerWidth - cx, window.innerHeight - cy),
    ) + 4;
    return { cx, cy, rim, unit, maxRadius };
  }

  root.EclipseArt = { MOON_R, trackSkin, svgMarkup, buildRefs, renderProgress, originOf };
})(window);

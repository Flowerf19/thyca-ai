(function (root) {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const RING_STYLES = ['band', 'wire', 'cassini', 'multi-wire', 'dust', 'arcs', 'debris'];

  const DEFAULT_RING_PRESETS = {
    sun: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 82,
      inclinationDeg: 76,
      tiltDeg: -18,
      bandWidth: 4,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#FDE68A',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    mercury: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 76,
      inclinationDeg: 76,
      tiltDeg: -20,
      bandWidth: 3.5,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#F8D49D',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    venus: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 78,
      inclinationDeg: 76,
      tiltDeg: -16,
      bandWidth: 4.5,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#F5E1A4',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    earth: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 78,
      inclinationDeg: 76,
      tiltDeg: -22,
      bandWidth: 4,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#BAE6FD',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    mars: {
      enabled: false,
      style: 'debris',
      cx: 100,
      cy: 103,
      radius: 81,
      inclinationDeg: 75.5,
      tiltDeg: -25.2,
      bandWidth: 7.4,
      strokeWidth: 1.65,
      strokeColor: '',
      fillColor: '#C8A58C',
      outerFillColor: '',
      opacity: 0.96,
      dashed: false,
    },
    jupiter: {
      enabled: false,
      style: 'dust',
      cx: 100,
      cy: 102,
      radius: 76,
      inclinationDeg: 79,
      tiltDeg: -3.5,
      bandWidth: 4.5,
      strokeWidth: 1.35,
      strokeColor: '',
      fillColor: '#CFA27A',
      outerFillColor: '',
      opacity: 0.68,
      dashed: false,
    },
    saturn: {
      enabled: true,
      style: 'cassini',
      cx: 99,
      cy: 105,
      radius: 78.5,
      inclinationDeg: 75.8,
      tiltDeg: -26.7,
      bandWidth: 11,
      strokeWidth: 2.1,
      strokeColor: '',
      fillColor: '#F6E5CA',
      outerFillColor: '#E7CEA9',
      opacity: 1,
      dashed: false,
    },
    uranus: {
      enabled: true,
      style: 'multi-wire',
      cx: 96,
      cy: 100,
      radius: 73.5,
      inclinationDeg: 80.5,
      tiltDeg: -82.2,
      bandWidth: 0,
      strokeWidth: 2.4,
      strokeColor: '',
      fillColor: '#D8EEF5',
      outerFillColor: '',
      opacity: 1,
      dashed: false,
    },
    neptune: {
      enabled: false,
      style: 'arcs',
      cx: 100,
      cy: 102,
      radius: 86,
      inclinationDeg: 76.5,
      tiltDeg: -28.3,
      bandWidth: 0,
      strokeWidth: 1.4,
      strokeColor: '',
      fillColor: '#7DD3FC',
      outerFillColor: '',
      opacity: 0.86,
      dashed: false,
    },
    pluto: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 76,
      inclinationDeg: 75,
      tiltDeg: -22,
      bandWidth: 3,
      strokeWidth: 2.0,
      strokeColor: '',
      fillColor: '#DDD2B6',
      outerFillColor: '',
      opacity: 0.8,
      dashed: false,
    },
  };

  function clamp(v, lo, hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
  }

  function finiteOr(v, fallback) {
    return typeof v === 'number' && Number.isFinite(v) ? v : fallback;
  }

  function fmt(n) {
    if (!Number.isFinite(n)) return '0';
    const rounded = Math.round(n * 100) / 100;
    return Math.abs(rounded) < 0.005 ? '0' : String(rounded);
  }

  function escapeAttr(val) {
    return String(val)
      .replace(/&/g, '&amp;')
      .replace(/"/g, '&quot;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function getAttr(el, name) {
    if (!el) return null;
    if (typeof el.getAttribute === 'function') return el.getAttribute(name);
    if (el._attrs && Object.prototype.hasOwnProperty.call(el._attrs, name)) {
      return el._attrs[name];
    }
    return null;
  }

  function shadeHex(hex, factor) {
    const clean = String(hex || '').trim();
    if (!/^#[0-9a-fA-F]{6}$/.test(clean)) return '#E7CEA9';
    const r = Math.round(clamp(parseInt(clean.slice(1, 3), 16) * factor, 0, 255));
    const g = Math.round(clamp(parseInt(clean.slice(3, 5), 16) * factor, 0, 255));
    const b = Math.round(clamp(parseInt(clean.slice(5, 7), 16) * factor, 0, 255));
    return (
      '#' +
      [r, g, b]
        .map(function (c) {
          return c.toString(16).padStart(2, '0');
        })
        .join('')
        .toUpperCase()
    );
  }

  function normalizeStyle(rawStyle, fallbackStyle, bandWidth) {
    const candidate = String(rawStyle || '').trim();
    if (RING_STYLES.indexOf(candidate) !== -1) return candidate;
    if (RING_STYLES.indexOf(fallbackStyle) !== -1) return fallbackStyle;
    return bandWidth <= 0.4 ? 'wire' : 'band';
  }

  function cloneSpec(spec) {
    return {
      enabled: Boolean(spec.enabled),
      style: spec.style,
      cx: spec.cx,
      cy: spec.cy,
      radius: spec.radius,
      rx: spec.rx,
      ry: spec.ry,
      inclinationDeg: spec.inclinationDeg,
      tiltDeg: spec.tiltDeg,
      bandWidth: spec.bandWidth,
      strokeWidth: spec.strokeWidth,
      strokeColor: spec.strokeColor,
      fillColor: spec.fillColor,
      outerFillColor: spec.outerFillColor || '',
      opacity: spec.opacity,
      dashed: Boolean(spec.dashed),
    };
  }

  function getDefaultRingSpec(planetId) {
    const base =
      (planetId && DEFAULT_RING_PRESETS[planetId]) || DEFAULT_RING_PRESETS.earth;
    return normalizeRingSpec(base, planetId);
  }

  function normalizeRingSpec(rawSpec, planetId) {
    const base =
      (planetId && DEFAULT_RING_PRESETS[planetId]) || DEFAULT_RING_PRESETS.earth;
    const raw = rawSpec || {};
    const enabled =
      raw.enabled !== undefined
        ? raw.enabled === true || raw.enabled === '1' || raw.enabled === 'true'
        : Boolean(base.enabled);

    const cx = finiteOr(
      raw.cx !== undefined && raw.cx !== null && raw.cx !== '' ? Number(raw.cx) : NaN,
      base.cx
    );
    const cy = finiteOr(
      raw.cy !== undefined && raw.cy !== null && raw.cy !== '' ? Number(raw.cy) : NaN,
      base.cy
    );

    const rawRx =
      raw.radius !== undefined && raw.radius !== null && raw.radius !== ''
        ? Number(raw.radius)
        : raw.rx !== undefined && raw.rx !== null && raw.rx !== ''
          ? Number(raw.rx)
          : NaN;
    const rx = Number(clamp(finiteOr(rawRx, base.radius), 56, 95).toFixed(2));

    let ry;
    let inclinationDeg;
    const hasExplicitRy =
      raw.ry !== undefined && raw.ry !== null && raw.ry !== '' && Number.isFinite(Number(raw.ry));
    const hasExplicitIncl =
      raw.inclinationDeg !== undefined &&
      raw.inclinationDeg !== null &&
      raw.inclinationDeg !== '' &&
      Number.isFinite(Number(raw.inclinationDeg));

    if (hasExplicitIncl && !hasExplicitRy) {
      inclinationDeg = Number(clamp(Number(raw.inclinationDeg), 0, 86).toFixed(1));
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 5, 88).toFixed(2));
    } else if (hasExplicitRy) {
      ry = Number(clamp(Number(raw.ry), 5, 88).toFixed(2));
      inclinationDeg = Number(((Math.acos(clamp(ry / rx, 0, 1)) * 180) / Math.PI).toFixed(1));
    } else {
      inclinationDeg = Number(clamp(base.inclinationDeg, 0, 86).toFixed(1));
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 5, 88).toFixed(2));
    }

    const rawTilt =
      raw.tiltDeg !== undefined && raw.tiltDeg !== null && raw.tiltDeg !== ''
        ? Number(raw.tiltDeg)
        : raw.tilt !== undefined && raw.tilt !== null && raw.tilt !== ''
          ? Number(raw.tilt)
          : NaN;
    const tiltDeg = Number(clamp(finiteOr(rawTilt, base.tiltDeg), -180, 180).toFixed(2));

    const bandWidth = Number(
      clamp(
        finiteOr(
          raw.bandWidth !== undefined && raw.bandWidth !== null && raw.bandWidth !== ''
            ? Number(raw.bandWidth)
            : NaN,
          base.bandWidth
        ),
        0,
        18
      ).toFixed(2)
    );

    const strokeWidth = Number(
      clamp(
        finiteOr(
          raw.strokeWidth !== undefined && raw.strokeWidth !== null && raw.strokeWidth !== ''
            ? Number(raw.strokeWidth)
            : NaN,
          base.strokeWidth
        ),
        0.8,
        6
      ).toFixed(2)
    );

    const strokeColor =
      raw.strokeColor !== undefined && raw.strokeColor !== null
        ? String(raw.strokeColor).trim()
        : base.strokeColor;
    const fillColor =
      raw.fillColor !== undefined && raw.fillColor !== null && String(raw.fillColor).trim() !== ''
        ? String(raw.fillColor).trim()
        : base.fillColor;
    const outerFillColor =
      raw.outerFillColor !== undefined && raw.outerFillColor !== null
        ? String(raw.outerFillColor).trim()
        : base.outerFillColor || '';
    const opacity = Number(
      clamp(
        finiteOr(
          raw.opacity !== undefined && raw.opacity !== null && raw.opacity !== ''
            ? Number(raw.opacity)
            : NaN,
          base.opacity
        ),
        0.1,
        1
      ).toFixed(2)
    );
    const dashed =
      raw.dashed !== undefined
        ? raw.dashed === true || raw.dashed === '1' || raw.dashed === 'true'
        : Boolean(base.dashed);

    const style = normalizeStyle(raw.style, base.style, bandWidth);

    return {
      enabled: enabled,
      style: style,
      cx: cx,
      cy: cy,
      radius: rx,
      rx: rx,
      ry: ry,
      inclinationDeg: inclinationDeg,
      tiltDeg: tiltDeg,
      bandWidth: bandWidth,
      strokeWidth: strokeWidth,
      strokeColor: strokeColor,
      fillColor: fillColor,
      outerFillColor: outerFillColor,
      opacity: opacity,
      dashed: dashed,
    };
  }

  function ellipsePoint(cx, cy, rx, ry, cosT, sinT, thetaRad) {
    const lx = rx * Math.cos(thetaRad);
    const ly = ry * Math.sin(thetaRad);
    return {
      x: cx + lx * cosT - ly * sinT,
      y: cy + lx * sinT + ly * cosT,
    };
  }

  function buildArcSegment(cx, cy, rx, ry, tiltDeg, cosT, sinT, startDeg, endDeg) {
    const p1 = ellipsePoint(cx, cy, rx, ry, cosT, sinT, (startDeg * Math.PI) / 180);
    const p2 = ellipsePoint(cx, cy, rx, ry, cosT, sinT, (endDeg * Math.PI) / 180);
    const largeArc = Math.abs(endDeg - startDeg) > 180 ? 1 : 0;
    return (
      'M ' +
      fmt(p1.x) +
      ' ' +
      fmt(p1.y) +
      ' A ' +
      fmt(rx) +
      ' ' +
      fmt(ry) +
      ' ' +
      fmt(tiltDeg) +
      ' ' +
      largeArc +
      ' 1 ' +
      fmt(p2.x) +
      ' ' +
      fmt(p2.y)
    );
  }

  function buildHalfArcs(cx, cy, rx, ry, tiltDeg, cosT, sinT) {
    const lx = cx - rx * cosT;
    const ly = cy - rx * sinT;
    const rpx = cx + rx * cosT;
    const rpy = cy + rx * sinT;
    return {
      lx: lx,
      ly: ly,
      rxPt: rpx,
      ryPt: rpy,
      backArc:
        'M ' +
        fmt(lx) +
        ' ' +
        fmt(ly) +
        ' A ' +
        fmt(rx) +
        ' ' +
        fmt(ry) +
        ' ' +
        fmt(tiltDeg) +
        ' 0 1 ' +
        fmt(rpx) +
        ' ' +
        fmt(rpy),
      frontArc:
        'M ' +
        fmt(rpx) +
        ' ' +
        fmt(rpy) +
        ' A ' +
        fmt(rx) +
        ' ' +
        fmt(ry) +
        ' ' +
        fmt(tiltDeg) +
        ' 0 1 ' +
        fmt(lx) +
        ' ' +
        fmt(ly),
    };
  }

  function buildRockShardPath(px, py, size, rotDeg) {
    const r = (rotDeg * Math.PI) / 180;
    const c = Math.cos(r);
    const s = Math.sin(r);
    const pts = [
      [-1.05, -0.32],
      [-0.22, -0.96],
      [0.94, -0.48],
      [1.06, 0.44],
      [-0.42, 0.92],
    ];
    return (
      pts
        .map(function (pt, idx) {
          const x = px + (pt[0] * c - pt[1] * s) * size;
          const y = py + (pt[0] * s + pt[1] * c) * size;
          return (idx === 0 ? 'M ' : 'L ') + fmt(x) + ' ' + fmt(y);
        })
        .join(' ') + ' Z'
    );
  }

  function buildDebrisChunks(spec, aspect, cosT, sinT, entries) {
    return entries.map(function (e) {
      const rChunk = clamp(spec.rx + e.offset, 54, 94);
      const ryChunk = clamp(rChunk * aspect, 4.2, 88);
      const pt = ellipsePoint(spec.cx, spec.cy, rChunk, ryChunk, cosT, sinT, (e.deg * Math.PI) / 180);
      return {
        d: buildRockShardPath(pt.x, pt.y, e.size, spec.tiltDeg + e.rot),
        fill: e.fill,
        micro: Boolean(e.micro),
      };
    });
  }

  function buildBandHalfPaths(cx, cy, rxIn, ryIn, rxOut, ryOut, tiltDeg, cosT, sinT) {
    const outer = buildHalfArcs(cx, cy, rxOut, ryOut, tiltDeg, cosT, sinT);
    const inner = buildHalfArcs(cx, cy, rxIn, ryIn, tiltDeg, cosT, sinT);
    const backBandPath =
      outer.backArc +
      ' L ' +
      fmt(inner.rxPt) +
      ' ' +
      fmt(inner.ryPt) +
      ' A ' +
      fmt(rxIn) +
      ' ' +
      fmt(ryIn) +
      ' ' +
      fmt(tiltDeg) +
      ' 0 0 ' +
      fmt(inner.lx) +
      ' ' +
      fmt(inner.ly) +
      ' Z';
    const frontBandPath =
      outer.frontArc +
      ' L ' +
      fmt(inner.lx) +
      ' ' +
      fmt(inner.ly) +
      ' A ' +
      fmt(rxIn) +
      ' ' +
      fmt(ryIn) +
      ' ' +
      fmt(tiltDeg) +
      ' 0 0 ' +
      fmt(inner.rxPt) +
      ' ' +
      fmt(inner.ryPt) +
      ' Z';
    return {
      outer: outer,
      inner: inner,
      backBandPath: backBandPath,
      frontBandPath: frontBandPath,
    };
  }

  function computeRingGeometry(spec) {
    const tiltRad = (spec.tiltDeg * Math.PI) / 180;
    const cosT = Math.cos(tiltRad);
    const sinT = Math.sin(tiltRad);
    const aspect = spec.ry / spec.rx;
    const center = buildHalfArcs(spec.cx, spec.cy, spec.rx, spec.ry, spec.tiltDeg, cosT, sinT);

    if (spec.style === 'multi-wire' && spec.bandWidth <= 0.4) {
      const inner1Rx = Number(clamp(spec.rx * 0.875, 56, spec.rx - 4).toFixed(2));
      const inner1Ry = Number(clamp(inner1Rx * aspect, 4.2, 88).toFixed(2));
      const inner2Rx = Number(clamp(spec.rx * 0.8, 55, inner1Rx - 3.5).toFixed(2));
      const inner2Ry = Number(clamp(inner2Rx * aspect, 3.8, 88).toFixed(2));
      return {
        isBand: false,
        style: 'multi-wire',
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        subRings: [
          {
            rx: inner1Rx,
            ry: inner1Ry,
            arcs: buildHalfArcs(spec.cx, spec.cy, inner1Rx, inner1Ry, spec.tiltDeg, cosT, sinT),
            strokeFactor: 0.56,
            strokeOpacity: 0.72,
          },
          {
            rx: inner2Rx,
            ry: inner2Ry,
            arcs: buildHalfArcs(spec.cx, spec.cy, inner2Rx, inner2Ry, spec.tiltDeg, cosT, sinT),
            strokeFactor: 0.4,
            strokeOpacity: 0.44,
          },
        ],
      };
    }

    if (spec.style === 'arcs' && spec.bandWidth <= 0.4) {
      const innerRx = Number(clamp(spec.rx * 0.84, 57, spec.rx - 5).toFixed(2));
      const innerRy = Number(clamp(innerRx * aspect, 4.2, 88).toFixed(2));
      const adamsSectors = [
        { name: 'courage', startDeg: 14, endDeg: 22, widthFactor: 1.75, opacity: 0.78 },
        { name: 'liberte', startDeg: 30, endDeg: 43, widthFactor: 2.0, opacity: 0.88 },
        { name: 'egalite', startDeg: 49, endDeg: 66, widthFactor: 2.15, opacity: 0.92 },
        { name: 'fraternite', startDeg: 72, endDeg: 98, widthFactor: 2.3, opacity: 0.96 },
      ];
      return {
        isBand: false,
        style: 'arcs',
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        innerRing: buildHalfArcs(spec.cx, spec.cy, innerRx, innerRy, spec.tiltDeg, cosT, sinT),
        frontArcClumps: adamsSectors.map(function (s) {
          return {
            name: s.name,
            widthFactor: s.widthFactor,
            opacity: s.opacity,
            d: buildArcSegment(
              spec.cx,
              spec.cy,
              spec.rx,
              spec.ry,
              spec.tiltDeg,
              cosT,
              sinT,
              s.startDeg,
              s.endDeg
            ),
          };
        }),
      };
    }

    if (spec.bandWidth <= 0.4) {
      return {
        isBand: false,
        style: 'wire',
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
      };
    }

    const halfW = spec.bandWidth * 0.5;
    const rxOut = Number(clamp(spec.rx + halfW, 56, 96).toFixed(2));
    const rxIn = Number(clamp(spec.rx - halfW, 48, rxOut - 2).toFixed(2));
    const ryOut = Number(clamp(rxOut * aspect, 4.5, 89).toFixed(2));
    const ryIn = Number(clamp(rxIn * aspect, 3.5, Math.max(3.6, ryOut - 0.5)).toFixed(2));

    if (spec.style === 'cassini' && rxOut - rxIn >= 6.5) {
      const totalW = rxOut - rxIn;
      const gapW = Number(clamp(totalW * 0.16, 1.5, 3.0).toFixed(2));
      const bW = Number(((totalW - gapW) * 0.6).toFixed(2));
      const rxBOut = Number((rxIn + bW).toFixed(2));
      const rxAIn = Number((rxBOut + gapW).toFixed(2));
      const rxGapMid = Number(((rxBOut + rxAIn) * 0.5).toFixed(2));
      const rxBMid = Number(((rxIn + rxBOut) * 0.5).toFixed(2));
      const ryBOut = Number(clamp(rxBOut * aspect, 3.8, ryOut - 0.5).toFixed(2));
      const ryAIn = Number(clamp(rxAIn * aspect, ryBOut + 0.15, ryOut - 0.3).toFixed(2));
      const ryGapMid = Number(clamp(rxGapMid * aspect, 3.9, ryOut - 0.35).toFixed(2));
      const ryBMid = Number(clamp(rxBMid * aspect, 3.7, ryBOut - 0.1).toFixed(2));

      const bBand = buildBandHalfPaths(spec.cx, spec.cy, rxIn, ryIn, rxBOut, ryBOut, spec.tiltDeg, cosT, sinT);
      const aBand = buildBandHalfPaths(spec.cx, spec.cy, rxAIn, ryAIn, rxOut, ryOut, spec.tiltDeg, cosT, sinT);
      const gapArcs = buildHalfArcs(spec.cx, spec.cy, rxGapMid, ryGapMid, spec.tiltDeg, cosT, sinT);
      const bSheen = buildHalfArcs(spec.cx, spec.cy, rxBMid, ryBMid, spec.tiltDeg, cosT, sinT);

      return {
        isBand: true,
        style: 'cassini',
        rxOut: rxOut,
        ryOut: ryOut,
        rxIn: rxIn,
        ryIn: ryIn,
        rxBOut: rxBOut,
        rxAIn: rxAIn,
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        backOuterArc: aBand.outer.backArc,
        backInnerArc: bBand.inner.backArc,
        frontOuterArc: aBand.outer.frontArc,
        frontInnerArc: bBand.inner.frontArc,
        backBBandPath: bBand.backBandPath,
        frontBBandPath: bBand.frontBandPath,
        backABandPath: aBand.backBandPath,
        frontABandPath: aBand.frontBandPath,
        backGapArc: gapArcs.backArc,
        frontGapArc: gapArcs.frontArc,
        backSheenArc: bSheen.backArc,
        frontSheenArc: bSheen.frontArc,
        gapWidth: gapW,
      };
    }

    const fullBand = buildBandHalfPaths(spec.cx, spec.cy, rxIn, ryIn, rxOut, ryOut, spec.tiltDeg, cosT, sinT);

    if (spec.style === 'dust') {
      const gossRx = Number(clamp(rxOut + 3.2, rxOut + 1, 96).toFixed(2));
      const gossRy = Number(clamp(gossRx * aspect, 4.6, 89).toFixed(2));
      const gossamer = buildHalfArcs(spec.cx, spec.cy, gossRx, gossRy, spec.tiltDeg, cosT, sinT);
      return {
        isBand: true,
        style: 'dust',
        rxOut: rxOut,
        ryOut: ryOut,
        rxIn: rxIn,
        ryIn: ryIn,
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        backBandPath: fullBand.backBandPath,
        frontBandPath: fullBand.frontBandPath,
        backGossamerArc: gossamer.backArc,
        frontGossamerArc: gossamer.frontArc,
      };
    }

    if (spec.style === 'debris') {
      const backChunks = buildDebrisChunks(spec, aspect, cosT, sinT, [
        { deg: 194, offset: 0.6, size: 3.1, rot: 18, fill: '#C4B5A5', micro: false },
        { deg: 214, offset: -1.4, size: 2.1, rot: -26, fill: '#D97A4A', micro: true },
        { deg: 326, offset: -1.2, size: 2.2, rot: 32, fill: '#B5A495', micro: true },
        { deg: 346, offset: 0.8, size: 3.3, rot: -14, fill: '#C4B5A5', micro: false },
      ]);
      const frontChunks = buildDebrisChunks(spec, aspect, cosT, sinT, [
        { deg: 10, offset: -0.5, size: 3.7, rot: 22, fill: '#C4B5A5', micro: false },
        { deg: 27, offset: 1.5, size: 2.2, rot: -34, fill: '#D97A4A', micro: true },
        { deg: 48, offset: -0.9, size: 3.3, rot: 14, fill: '#B5A495', micro: false },
        { deg: 70, offset: 1.1, size: 2.1, rot: -18, fill: '#E39C6B', micro: true },
        { deg: 94, offset: -0.4, size: 3.9, rot: 8, fill: '#C4B5A5', micro: false },
        { deg: 118, offset: 1.4, size: 2.3, rot: 38, fill: '#D97A4A', micro: true },
        { deg: 140, offset: -0.8, size: 3.2, rot: -22, fill: '#B5A495', micro: false },
        { deg: 160, offset: 0.9, size: 3.5, rot: 16, fill: '#C4B5A5', micro: false },
        { deg: 172, offset: -1.4, size: 2.0, rot: -40, fill: '#E39C6B', micro: true },
      ]);
      return {
        isBand: true,
        style: 'debris',
        rxOut: rxOut,
        ryOut: ryOut,
        rxIn: rxIn,
        ryIn: ryIn,
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        backBandPath: fullBand.backBandPath,
        frontBandPath: fullBand.frontBandPath,
        backChunks: backChunks,
        frontChunks: frontChunks,
      };
    }

    return {
      isBand: true,
      style: 'band',
      rxOut: rxOut,
      ryOut: ryOut,
      rxIn: rxIn,
      ryIn: ryIn,
      backCenterArc: center.backArc,
      frontCenterArc: center.frontArc,
      backOuterArc: fullBand.outer.backArc,
      backInnerArc: fullBand.inner.backArc,
      frontOuterArc: fullBand.outer.frontArc,
      frontInnerArc: fullBand.inner.frontArc,
      backBandPath: fullBand.backBandPath,
      frontBandPath: fullBand.frontBandPath,
    };
  }

  function buildDataAttrs(spec, halfName) {
    const attrs = [
      'class="planet-ring-group planet-ring-' + halfName + '"',
      'data-ring-enabled="1"',
      'data-ring-style="' + escapeAttr(spec.style) + '"',
      'data-ring-cx="' + fmt(spec.cx) + '"',
      'data-ring-cy="' + fmt(spec.cy) + '"',
      'data-ring-rx="' + fmt(spec.rx) + '"',
      'data-ring-ry="' + fmt(spec.ry) + '"',
      'data-ring-inclination="' + fmt(spec.inclinationDeg) + '"',
      'data-ring-tilt="' + fmt(spec.tiltDeg) + '"',
      'data-ring-band-width="' + fmt(spec.bandWidth) + '"',
      'data-ring-stroke-width="' + fmt(spec.strokeWidth) + '"',
      'data-ring-stroke-color="' + escapeAttr(spec.strokeColor) + '"',
      'data-ring-fill-color="' + escapeAttr(spec.fillColor) + '"',
      'data-ring-opacity="' + fmt(spec.opacity) + '"',
    ];
    if (spec.outerFillColor) {
      attrs.push('data-ring-outer-fill-color="' + escapeAttr(spec.outerFillColor) + '"');
    }
    if (spec.dashed) {
      attrs.push('data-ring-dashed="1"');
    }
    if (spec.opacity < 0.999) {
      attrs.push('opacity="' + fmt(spec.opacity) + '"');
    }
    return attrs.join(' ');
  }

  function compileRingMarkup(rawSpec, planetId) {
    const spec = normalizeRingSpec(rawSpec, planetId);
    if (!spec.enabled) {
      return { spec: spec, backXml: '', frontXml: '' };
    }
    const geo = computeRingGeometry(spec);
    const strokeHex = spec.strokeColor || '#231F1D';
    const dashAttr = spec.dashed ? ' stroke-dasharray="10 6"' : '';
    const customStrokeCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring';

    if (geo.style === 'multi-wire') {
      const iceCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring planet-ring-ice';
      const iceHex = spec.strokeColor || '#2C3A45';
      const mainStyle =
        ' fill="none" stroke="' +
        escapeAttr(iceHex) +
        '" stroke-width="' +
        fmt(spec.strokeWidth) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const backSubs = geo.subRings
        .map(function (sub) {
          const sw = fmt(Math.max(0.85, spec.strokeWidth * sub.strokeFactor));
          return (
            '<path class="' +
            iceCls +
            ' planet-ring-sub" fill="none" stroke="' +
            escapeAttr(iceHex) +
            '" stroke-width="' +
            sw +
            '" stroke-opacity="' +
            fmt(sub.strokeOpacity) +
            '" stroke-linecap="round" stroke-linejoin="round"' +
            dashAttr +
            ' d="' +
            sub.arcs.backArc +
            '"/>'
          );
        })
        .join('');
      const frontSubs = geo.subRings
        .map(function (sub) {
          const sw = fmt(Math.max(0.85, spec.strokeWidth * sub.strokeFactor));
          return (
            '<path class="' +
            iceCls +
            ' planet-ring-sub" fill="none" stroke="' +
            escapeAttr(iceHex) +
            '" stroke-width="' +
            sw +
            '" stroke-opacity="' +
            fmt(sub.strokeOpacity) +
            '" stroke-linecap="round" stroke-linejoin="round"' +
            dashAttr +
            ' d="' +
            sub.arcs.frontArc +
            '"/>'
          );
        })
        .join('');
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<g class="planet-micro">' +
        backSubs +
        '</g>' +
        '<path class="' +
        iceCls +
        '"' +
        mainStyle +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '</g>';
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<g class="planet-micro">' +
        frontSubs +
        '</g>' +
        '<path class="' +
        iceCls +
        '"' +
        mainStyle +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (geo.style === 'arcs') {
      const arcCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring-arc';
      const arcHex = spec.strokeColor || '#2563EB';
      const baseSw = fmt(Math.max(0.95, spec.strokeWidth * 0.88));
      const innerSw = fmt(Math.max(0.8, spec.strokeWidth * 0.68));
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<g class="planet-micro">' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-inner" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        innerSw +
        '" stroke-opacity="0.28" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.innerRing.backArc +
        '"/>' +
        '</g>' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-base" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        baseSw +
        '" stroke-opacity="0.38" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '</g>';
      const clumpsXml = geo.frontArcClumps
        .map(function (c) {
          const clumpSw = fmt(Math.max(2.0, spec.strokeWidth * c.widthFactor));
          const coreSw = fmt(Math.max(0.9, spec.strokeWidth * 0.82));
          return (
            '<path class="' +
            arcCls +
            ' planet-ring-arc-clump" data-arc-name="' +
            escapeAttr(c.name) +
            '" fill="none" stroke="' +
            escapeAttr(arcHex) +
            '" stroke-width="' +
            clumpSw +
            '" stroke-opacity="' +
            fmt(c.opacity) +
            '" stroke-linecap="round" d="' +
            c.d +
            '"/>' +
            '<g class="planet-micro"><path class="planet-ring-arc-core" fill="none" stroke="' +
            escapeAttr(spec.fillColor) +
            '" stroke-width="' +
            coreSw +
            '" stroke-opacity="0.82" stroke-linecap="round" d="' +
            c.d +
            '"/></g>'
          );
        })
        .join('');
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<g class="planet-micro">' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-inner" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        innerSw +
        '" stroke-opacity="0.30" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.innerRing.frontArc +
        '"/>' +
        '</g>' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-base" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        baseSw +
        '" stroke-opacity="0.40" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        clumpsXml +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (geo.style === 'debris') {
      const debrisCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring-debris';
      const debrisHex = spec.strokeColor || '#8C624A';
      const coreSw = fmt(Math.max(1.0, spec.strokeWidth * 0.92));
      const renderChunk = function (c) {
        return (
          '<path class="planet-ring-debris-rock" fill="' +
          escapeAttr(c.fill) +
          '" stroke="#231F1D" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" d="' +
          c.d +
          '"/>'
        );
      };
      const buildHalfDebris = function (halfName, bandPath, centerArc, chunks) {
        const mainRocks = chunks
          .filter(function (c) {
            return !c.micro;
          })
          .map(renderChunk)
          .join('');
        const microRocks = chunks
          .filter(function (c) {
            return c.micro;
          })
          .map(renderChunk)
          .join('');
        return (
          '<g ' +
          buildDataAttrs(spec, halfName) +
          '>' +
          '<path class="planet-ring-band planet-ring-debris-dust" fill="' +
          escapeAttr(spec.fillColor) +
          '" fill-opacity="0.58" stroke="none" d="' +
          bandPath +
          '"/>' +
          '<path class="' +
          debrisCls +
          ' planet-ring-debris-core" fill="none" stroke="' +
          escapeAttr(debrisHex) +
          '" stroke-width="' +
          coreSw +
          '" stroke-opacity="0.78" stroke-linecap="round" stroke-dasharray="14 5 7 4" d="' +
          centerArc +
          '"/>' +
          mainRocks +
          '<g class="planet-micro">' +
          microRocks +
          '</g>' +
          '</g>'
        );
      };
      return {
        spec: spec,
        backXml: buildHalfDebris('back', geo.backBandPath, geo.backCenterArc, geo.backChunks),
        frontXml: buildHalfDebris('front', geo.frontBandPath, geo.frontCenterArc, geo.frontChunks),
      };
    }

    if (geo.style === 'dust') {
      const dustCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring-dust';
      const dustHex = spec.strokeColor || '#8E6544';
      const coreSw = fmt(Math.max(0.95, spec.strokeWidth));
      const gossSw = fmt(Math.max(0.8, spec.strokeWidth * 0.65));
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<path class="planet-ring-band planet-ring-dust-sheet" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.34" stroke="none" d="' +
        geo.backBandPath +
        '"/>' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-core" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        coreSw +
        '" stroke-opacity="0.76" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-gossamer" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        gossSw +
        '" stroke-opacity="0.34" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.backGossamerArc +
        '"/>' +
        '</g>' +
        '</g>';
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<path class="planet-ring-band planet-ring-dust-sheet" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.38" stroke="none" d="' +
        geo.frontBandPath +
        '"/>' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-core" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        coreSw +
        '" stroke-opacity="0.80" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-gossamer" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        gossSw +
        '" stroke-opacity="0.38" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.frontGossamerArc +
        '"/>' +
        '</g>' +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (geo.style === 'cassini') {
      const innerSw = Number(Math.max(1.1, spec.strokeWidth * 0.82).toFixed(2));
      const gapSw = Number(clamp(geo.gapWidth * 0.72, 1.15, 1.9).toFixed(2));
      const aFill = spec.outerFillColor || shadeHex(spec.fillColor, 0.93);
      const outerStrokeAttr =
        ' fill="none" stroke="' +
        escapeAttr(strokeHex) +
        '" stroke-width="' +
        fmt(spec.strokeWidth) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const innerStrokeAttr =
        ' fill="none" stroke="' +
        escapeAttr(strokeHex) +
        '" stroke-width="' +
        fmt(innerSw) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const gapStrokeAttr =
        ' fill="none" stroke="#231F1D" stroke-width="' +
        fmt(gapSw) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;

      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<path class="planet-ring-band planet-ring-band-b" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.96" stroke="none" d="' +
        geo.backBBandPath +
        '"/>' +
        '<path class="planet-ring-band planet-ring-band-a" fill="' +
        escapeAttr(aFill) +
        '" fill-opacity="0.94" stroke="none" d="' +
        geo.backABandPath +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.62" stroke-width="1.25" stroke-linecap="round" d="' +
        geo.backSheenArc +
        '"/>' +
        '</g>' +
        '<path class="planet-ring-gap"' +
        gapStrokeAttr +
        ' d="' +
        geo.backGapArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-outer"' +
        outerStrokeAttr +
        ' d="' +
        geo.backOuterArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-inner"' +
        innerStrokeAttr +
        ' d="' +
        geo.backInnerArc +
        '"/>' +
        '</g>';

      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<path class="planet-ring-band planet-ring-band-b" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.96" stroke="none" d="' +
        geo.frontBBandPath +
        '"/>' +
        '<path class="planet-ring-band planet-ring-band-a" fill="' +
        escapeAttr(aFill) +
        '" fill-opacity="0.94" stroke="none" d="' +
        geo.frontABandPath +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.66" stroke-width="1.25" stroke-linecap="round" d="' +
        geo.frontSheenArc +
        '"/>' +
        '</g>' +
        '<path class="planet-ring-gap"' +
        gapStrokeAttr +
        ' d="' +
        geo.frontGapArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-outer"' +
        outerStrokeAttr +
        ' d="' +
        geo.frontOuterArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-inner"' +
        innerStrokeAttr +
        ' d="' +
        geo.frontInnerArc +
        '"/>' +
        '</g>';

      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (!geo.isBand) {
      const strokeStyleAttr =
        ' stroke="' +
        escapeAttr(strokeHex) +
        '" stroke-width="' +
        fmt(spec.strokeWidth) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<path class="' +
        customStrokeCls +
        '" fill="none"' +
        strokeStyleAttr +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '</g>';
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<path class="' +
        customStrokeCls +
        '" fill="none"' +
        strokeStyleAttr +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    const innerSw = Number(Math.max(1.1, spec.strokeWidth * 0.78).toFixed(2));
    const bandFillAttr =
      ' fill="' + escapeAttr(spec.fillColor) + '" fill-opacity="0.92" stroke="none"';
    const outerStrokeAttr =
      ' fill="none" stroke="' +
      escapeAttr(strokeHex) +
      '" stroke-width="' +
      fmt(spec.strokeWidth) +
      '" stroke-linecap="round" stroke-linejoin="round"' +
      dashAttr;
    const innerStrokeAttr =
      ' fill="none" stroke="' +
      escapeAttr(strokeHex) +
      '" stroke-width="' +
      fmt(innerSw) +
      '" stroke-linecap="round" stroke-linejoin="round"' +
      dashAttr;
    const showSheen = spec.bandWidth >= 5.5 && !spec.dashed;
    const sheenBack = showSheen
      ? '<g class="planet-micro"><path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.58" stroke-width="1.3" stroke-linecap="round" d="' +
        geo.backCenterArc +
        '"/></g>'
      : '';
    const sheenFront = showSheen
      ? '<g class="planet-micro"><path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.62" stroke-width="1.3" stroke-linecap="round" d="' +
        geo.frontCenterArc +
        '"/></g>'
      : '';

    const backXml =
      '<g ' +
      buildDataAttrs(spec, 'back') +
      '>' +
      '<path class="planet-ring-band"' +
      bandFillAttr +
      ' d="' +
      geo.backBandPath +
      '"/>' +
      sheenBack +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-outer"' +
      outerStrokeAttr +
      ' d="' +
      geo.backOuterArc +
      '"/>' +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-inner"' +
      innerStrokeAttr +
      ' d="' +
      geo.backInnerArc +
      '"/>' +
      '</g>';

    const frontXml =
      '<g ' +
      buildDataAttrs(spec, 'front') +
      '>' +
      '<path class="planet-ring-band"' +
      bandFillAttr +
      ' d="' +
      geo.frontBandPath +
      '"/>' +
      sheenFront +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-outer"' +
      outerStrokeAttr +
      ' d="' +
      geo.frontOuterArc +
      '"/>' +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-inner"' +
      innerStrokeAttr +
      ' d="' +
      geo.frontInnerArc +
      '"/>' +
      '</g>';

    return { spec: spec, backXml: backXml, frontXml: frontXml };
  }

  function readRingSpecFromSvg(svgEl, planetId) {
    if (!svgEl || typeof svgEl.querySelector !== 'function') {
      return getDefaultRingSpec(planetId);
    }
    const ringEl = svgEl.querySelector('.planet-ring-group');
    if (!ringEl) {
      const def = getDefaultRingSpec(planetId);
      def.enabled = false;
      return def;
    }
    const rawStyle = getAttr(ringEl, 'data-ring-style');
    const rawCx = getAttr(ringEl, 'data-ring-cx');
    const rawCy = getAttr(ringEl, 'data-ring-cy');
    const rawRx = getAttr(ringEl, 'data-ring-rx');
    const rawRy = getAttr(ringEl, 'data-ring-ry');
    const rawIncl = getAttr(ringEl, 'data-ring-inclination');
    const rawTilt = getAttr(ringEl, 'data-ring-tilt');
    const rawBand = getAttr(ringEl, 'data-ring-band-width');
    const rawSw = getAttr(ringEl, 'data-ring-stroke-width');
    const rawSc = getAttr(ringEl, 'data-ring-stroke-color');
    const rawFc = getAttr(ringEl, 'data-ring-fill-color');
    const rawOfc = getAttr(ringEl, 'data-ring-outer-fill-color');
    const rawOp = getAttr(ringEl, 'data-ring-opacity');
    const rawDash = getAttr(ringEl, 'data-ring-dashed');
    return normalizeRingSpec(
      {
        enabled: true,
        style: rawStyle !== null ? rawStyle : undefined,
        cx: rawCx !== null ? Number(rawCx) : undefined,
        cy: rawCy !== null ? Number(rawCy) : undefined,
        rx: rawRx !== null ? Number(rawRx) : undefined,
        ry: rawRy !== null ? Number(rawRy) : undefined,
        inclinationDeg: rawRy === null && rawIncl !== null ? Number(rawIncl) : undefined,
        tiltDeg: rawTilt !== null ? Number(rawTilt) : undefined,
        bandWidth: rawBand !== null ? Number(rawBand) : undefined,
        strokeWidth: rawSw !== null ? Number(rawSw) : undefined,
        strokeColor: rawSc !== null ? rawSc : undefined,
        fillColor: rawFc !== null ? rawFc : undefined,
        outerFillColor: rawOfc !== null ? rawOfc : undefined,
        opacity: rawOp !== null ? Number(rawOp) : undefined,
        dashed: rawDash === '1' || rawDash === 'true',
      },
      planetId
    );
  }

  function removeRingGroups(layerEl) {
    if (!layerEl) return;
    if (typeof layerEl.querySelectorAll === 'function') {
      const existing = Array.prototype.slice.call(layerEl.querySelectorAll('.planet-ring-group'));
      for (let i = 0; i < existing.length; i += 1) {
        if (existing[i].parentNode && typeof existing[i].parentNode.removeChild === 'function') {
          existing[i].parentNode.removeChild(existing[i]);
        }
      }
      return;
    }
    if (Array.isArray(layerEl.children)) {
      layerEl.children = layerEl.children.filter(function (ch) {
        const cls = String(getAttr(ch, 'class') || '');
        return cls.indexOf('planet-ring-group') === -1;
      });
    }
  }

  function insertXmlAtLayerStart(doc, layerEl, xmlMarkup) {
    if (!layerEl || !xmlMarkup) return;
    if (typeof DOMParser !== 'undefined' && doc && typeof doc.importNode === 'function') {
      const parsed = new DOMParser().parseFromString(
        '<svg xmlns="' + SVG_NS + '">' + xmlMarkup + '</svg>',
        'image/svg+xml'
      );
      if (parsed.getElementsByTagName('parsererror').length > 0) {
        throw new Error('Failed to parse ring SVG fragment');
      }
      const firstExisting = layerEl.firstChild || null;
      Array.prototype.slice.call(parsed.documentElement.childNodes).forEach(function (child) {
        const imported = doc.importNode(child, true);
        if (firstExisting && typeof layerEl.insertBefore === 'function') {
          layerEl.insertBefore(imported, firstExisting);
        } else {
          layerEl.appendChild(imported);
        }
      });
      return;
    }
    if (doc && typeof doc.createElementNS === 'function') {
      const holder = doc.createElementNS(SVG_NS, 'g');
      holder.innerHTML = xmlMarkup;
      const firstExisting = layerEl.firstChild || null;
      while (holder.firstChild) {
        if (firstExisting && typeof layerEl.insertBefore === 'function') {
          layerEl.insertBefore(holder.firstChild, firstExisting);
        } else {
          layerEl.appendChild(holder.firstChild);
        }
      }
      return;
    }
    if (typeof layerEl.setRingXml === 'function') {
      layerEl.setRingXml(xmlMarkup);
    }
  }

  function mergeRingPatch(currentSpec, patch) {
    const merged = cloneSpec(currentSpec);
    if (!patch || typeof patch !== 'object') return merged;
    if (
      (Object.prototype.hasOwnProperty.call(patch, 'radius') ||
        Object.prototype.hasOwnProperty.call(patch, 'rx')) &&
      !Object.prototype.hasOwnProperty.call(patch, 'ry')
    ) {
      delete merged.ry;
    }
    if (
      Object.prototype.hasOwnProperty.call(patch, 'inclinationDeg') &&
      !Object.prototype.hasOwnProperty.call(patch, 'ry')
    ) {
      delete merged.ry;
    }
    if (
      Object.prototype.hasOwnProperty.call(patch, 'ry') &&
      !Object.prototype.hasOwnProperty.call(patch, 'inclinationDeg')
    ) {
      delete merged.inclinationDeg;
    }
    Object.assign(merged, patch);
    return merged;
  }

  function applyRingToSvg(svgEl, partialOrFullSpec, planetId) {
    if (!svgEl || typeof svgEl.querySelector !== 'function') return null;
    const current = readRingSpecFromSvg(svgEl, planetId);
    const merged = mergeRingPatch(current, partialOrFullSpec);
    const compiled = compileRingMarkup(merged, planetId);
    const backLayer = svgEl.querySelector('#layer-ring-back');
    const frontLayer = svgEl.querySelector('#layer-ring-front');
    removeRingGroups(backLayer);
    removeRingGroups(frontLayer);
    const doc = svgEl.ownerDocument || (typeof document !== 'undefined' ? document : null);
    if (compiled.spec.enabled) {
      insertXmlAtLayerStart(doc, backLayer, compiled.backXml);
      insertXmlAtLayerStart(doc, frontLayer, compiled.frontXml);
    }
    return compiled.spec;
  }
  root.SolarRingSystem = {
    RING_STYLES: RING_STYLES,
    DEFAULT_RING_PRESETS: DEFAULT_RING_PRESETS,
    getDefaultRingSpec: getDefaultRingSpec,
    normalizeRingSpec: normalizeRingSpec,
    computeRingGeometry: computeRingGeometry,
    compileRingMarkup: compileRingMarkup,
    readRingSpecFromSvg: readRingSpecFromSvg,
    applyRingToSvg: applyRingToSvg,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

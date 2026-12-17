(function (root) {
  'use strict';

  const DEFAULT_PLANET_CENTERS = {
    sun: [100, 102],
    mercury: [100, 102],
    venus: [100, 102],
    earth: [100, 102],
    mars: [100, 102],
    jupiter: [100, 102],
    saturn: [98, 102],
    uranus: [92, 100],
    neptune: [100, 102],
    pluto: [100, 102],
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
    const rounded = Math.round(n * 1000) / 1000;
    return Math.abs(rounded) < 0.0005 ? '0' : String(rounded);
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

  function setAttr(el, name, val) {
    if (!el) return;
    if (typeof el.setAttribute === 'function') {
      el.setAttribute(name, String(val));
    } else if (el._attrs) {
      el._attrs[name] = String(val);
    }
  }

  function removeAttr(el, name) {
    if (!el) return;
    if (typeof el.removeAttribute === 'function') {
      el.removeAttribute(name);
    } else if (el._attrs) {
      delete el._attrs[name];
    }
  }

  function keplerSpeed(radius, direction) {
    const r = clamp(finiteOr(Number(radius), 74), 46, 95);
    const dir = direction !== undefined && Number(direction) < 0 ? -1 : 1;
    return Number((dir * 1.05 * Math.pow(74 / r, 1.5)).toFixed(3));
  }

  function normalizeOrbitSpec(rawSpec, planetId) {
    const raw = rawSpec || {};
    const center =
      (planetId && DEFAULT_PLANET_CENTERS[planetId]) || DEFAULT_PLANET_CENTERS.earth;
    const cx = finiteOr(
      raw.cx !== undefined && raw.cx !== null && raw.cx !== '' ? Number(raw.cx) : NaN,
      center[0]
    );
    const cy = finiteOr(
      raw.cy !== undefined && raw.cy !== null && raw.cy !== '' ? Number(raw.cy) : NaN,
      center[1]
    );
    const rawRx =
      raw.radius !== undefined && raw.radius !== null && raw.radius !== ''
        ? Number(raw.radius)
        : raw.rx !== undefined && raw.rx !== null && raw.rx !== ''
          ? Number(raw.rx)
          : NaN;
    const rx = Number(clamp(finiteOr(rawRx, 74), 40, 95).toFixed(2));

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
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 4, 90).toFixed(2));
    } else if (hasExplicitRy) {
      ry = Number(clamp(Number(raw.ry), 4, 90).toFixed(2));
      inclinationDeg = Number(((Math.acos(clamp(ry / rx, 0, 1)) * 180) / Math.PI).toFixed(1));
    } else {
      inclinationDeg = 70;
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 4, 90).toFixed(2));
    }

    const rawTilt =
      raw.tiltDeg !== undefined && raw.tiltDeg !== null && raw.tiltDeg !== ''
        ? Number(raw.tiltDeg)
        : raw.tilt !== undefined && raw.tilt !== null && raw.tilt !== ''
          ? Number(raw.tilt)
          : NaN;
    const tiltDeg = Number(clamp(finiteOr(rawTilt, 0), -180, 180).toFixed(2));

    const rawEcc =
      raw.eccentricity !== undefined && raw.eccentricity !== null && raw.eccentricity !== ''
        ? Number(raw.eccentricity)
        : raw.ecc !== undefined && raw.ecc !== null && raw.ecc !== ''
          ? Number(raw.ecc)
          : NaN;
    const eccentricity = Number(clamp(finiteOr(rawEcc, 0), 0, 0.42).toFixed(3));

    const explicitDir =
      raw.direction !== undefined && raw.direction !== null && raw.direction !== ''
        ? Number(raw.direction) < 0
          ? -1
          : 1
        : null;

    let speed;
    if (
      raw.speed !== undefined &&
      raw.speed !== null &&
      raw.speed !== '' &&
      Number.isFinite(Number(raw.speed))
    ) {
      let spd = Number(raw.speed);
      if (explicitDir === -1 && spd > 0) {
        spd = -spd;
      } else if (explicitDir === 1 && spd < 0) {
        spd = -spd;
      }
      speed = Number(clamp(spd, -6, 6).toFixed(3));
    } else {
      speed = keplerSpeed(rx, explicitDir !== null ? explicitDir : 1);
    }

    let phase;
    let phaseDeg;
    if (
      raw.phaseDeg !== undefined &&
      raw.phaseDeg !== null &&
      raw.phaseDeg !== '' &&
      Number.isFinite(Number(raw.phaseDeg))
    ) {
      phaseDeg = Number(Number(raw.phaseDeg).toFixed(1));
      phase = Number(((phaseDeg * Math.PI) / 180).toFixed(4));
    } else {
      phase = Number(
        finiteOr(
          raw.phase !== undefined && raw.phase !== null && raw.phase !== ''
            ? Number(raw.phase)
            : NaN,
          0
        ).toFixed(4)
      );
      phaseDeg = Number(((phase * 180) / Math.PI).toFixed(1));
    }

    const depthScale = Number(
      clamp(
        finiteOr(
          raw.depthScale !== undefined && raw.depthScale !== null && raw.depthScale !== ''
            ? Number(raw.depthScale)
            : NaN,
          0.2
        ),
        0,
        0.5
      ).toFixed(3)
    );

    const baseX = finiteOr(
      raw.baseX !== undefined && raw.baseX !== null && raw.baseX !== '' ? Number(raw.baseX) : NaN,
      0
    );
    const baseY = finiteOr(
      raw.baseY !== undefined && raw.baseY !== null && raw.baseY !== '' ? Number(raw.baseY) : NaN,
      0
    );

    const alignTangent = raw.alignTangent === true || raw.alignTangent === '1' || raw.alignTangent === 'true';
    const selfSpinDeg = Number(
      clamp(
        finiteOr(
          raw.selfSpinDeg !== undefined && raw.selfSpinDeg !== null && raw.selfSpinDeg !== ''
            ? Number(raw.selfSpinDeg)
            : NaN,
          0
        ),
        -360,
        360
      ).toFixed(2)
    );
    const trackEye = raw.trackEye === true || raw.trackEye === '1' || raw.trackEye === 'true';

    return {
      id: raw.id ? String(raw.id) : '',
      cx: cx,
      cy: cy,
      radius: rx,
      rx: rx,
      ry: ry,
      inclinationDeg: inclinationDeg,
      tiltDeg: tiltDeg,
      eccentricity: eccentricity,
      direction: speed < 0 ? -1 : 1,
      speed: speed,
      phase: phase,
      phaseDeg: phaseDeg,
      depthScale: depthScale,
      baseX: baseX,
      baseY: baseY,
      alignTangent: alignTangent,
      selfSpinDeg: selfSpinDeg,
      trackEye: trackEye,
    };
  }

  function sampleOrbit(spec, elapsedSec) {
    const t = finiteOr(Number(elapsedSec), 0);
    const theta = spec.phase + t * spec.speed;
    const e = spec.eccentricity || 0;
    const thetaEff = e > 0 ? theta + 2 * e * Math.sin(theta) : theta;
    const semiMinor = e > 0 ? Math.sqrt(Math.max(0.25, 1 - e * e)) : 1;
    const cosE = Math.cos(thetaEff);
    const sinE = Math.sin(thetaEff);
    const lx = spec.rx * cosE - spec.rx * e * 0.55;
    const ly = spec.ry * semiMinor * sinE;
    const tiltRad = (spec.tiltDeg * Math.PI) / 180;
    const cosT = Math.cos(tiltRad);
    const sinT = Math.sin(tiltRad);
    const px = spec.cx + lx * cosT - ly * sinT;
    const py = spec.cy + lx * sinT + ly * cosT;
    const z = sinE;
    const inFront = z >= 0;
    const scale = clamp(1 + spec.depthScale * z, 0.5, 1.8);

    let angleDeg = 0;
    if (spec.alignTangent) {
      const dirSign = spec.speed < 0 ? -1 : 1;
      const dTheta = dirSign * (1 + 2 * e * Math.cos(theta));
      const dlx = -spec.rx * sinE * dTheta;
      const dly = spec.ry * semiMinor * cosE * dTheta;
      const dpx = dlx * cosT - dly * sinT;
      const dpy = dlx * sinT + dly * cosT;
      if (Math.abs(dpx) > 1e-6 || Math.abs(dpy) > 1e-6) {
        angleDeg = (Math.atan2(dpy, dpx) * 180) / Math.PI;
      }
    } else if (spec.selfSpinDeg) {
      angleDeg = (t * spec.selfSpinDeg) % 360;
    }

    return {
      px: px,
      py: py,
      z: z,
      inFront: inFront,
      scale: scale,
      angleDeg: angleDeg,
    };
  }

  function buildOrbitTransform(sample, baseX, baseY) {
    const bx = finiteOr(Number(baseX), 0);
    const by = finiteOr(Number(baseY), 0);
    const parts = ['translate(' + fmt(sample.px) + ', ' + fmt(sample.py) + ')'];
    if (Math.abs(sample.angleDeg) >= 0.05) {
      parts.push('rotate(' + fmt(sample.angleDeg) + ')');
    }
    parts.push('scale(' + fmt(sample.scale) + ')');
    if (Math.abs(bx) >= 0.001 || Math.abs(by) >= 0.001) {
      parts.push('translate(' + fmt(-bx) + ', ' + fmt(-by) + ')');
    }
    return parts.join(' ');
  }

  function readOrbitSpecFromElement(el) {
    const rawCx = getAttr(el, 'data-orbit-cx');
    const rawCy = getAttr(el, 'data-orbit-cy');
    const rawRx = getAttr(el, 'data-orbit-rx');
    const rawRy = getAttr(el, 'data-orbit-ry');
    const rawIncl = getAttr(el, 'data-orbit-inclination');
    const rawTilt = getAttr(el, 'data-orbit-tilt');
    const rawEcc = getAttr(el, 'data-orbit-ecc');
    const rawSpeed = getAttr(el, 'data-orbit-speed');
    const rawPhase = getAttr(el, 'data-orbit-phase');
    const rawBaseX = getAttr(el, 'data-orbit-base-x');
    const rawBaseY = getAttr(el, 'data-orbit-base-y');
    const rawDepth = getAttr(el, 'data-orbit-depth-scale');
    const rawAlign = getAttr(el, 'data-orbit-align-tangent');
    const rawSpin = getAttr(el, 'data-orbit-self-spin');
    const rawTrack = getAttr(el, 'data-orbit-track-eye');
    const rawId = getAttr(el, 'data-orbit-id');
    return normalizeOrbitSpec({
      id: rawId || '',
      cx: rawCx !== null ? Number(rawCx) : 100,
      cy: rawCy !== null ? Number(rawCy) : 100,
      rx: rawRx !== null ? Number(rawRx) : 66,
      ry: rawRy !== null ? Number(rawRy) : undefined,
      inclinationDeg: rawRy === null && rawIncl !== null ? Number(rawIncl) : undefined,
      tiltDeg: rawTilt !== null ? Number(rawTilt) : 0,
      eccentricity: rawEcc !== null ? Number(rawEcc) : 0,
      speed: rawSpeed !== null ? Number(rawSpeed) : 0.9,
      phase: rawPhase !== null ? Number(rawPhase) : 0,
      baseX: rawBaseX !== null ? Number(rawBaseX) : rawCx !== null ? Number(rawCx) : 100,
      baseY: rawBaseY !== null ? Number(rawBaseY) : rawCy !== null ? Number(rawCy) : 100,
      depthScale: rawDepth !== null ? Number(rawDepth) : 0.2,
      alignTangent: rawAlign === '1' || rawAlign === 'true',
      selfSpinDeg: rawSpin !== null ? Number(rawSpin) : 0,
      trackEye: rawTrack === '1' || rawTrack === 'true',
    });
  }

  function writeOrbitSpecToElement(el, spec) {
    if (!el || !spec) return;
    if (spec.id) {
      setAttr(el, 'data-orbit-id', spec.id);
    }
    setAttr(el, 'data-orbit-cx', fmt(spec.cx));
    setAttr(el, 'data-orbit-cy', fmt(spec.cy));
    setAttr(el, 'data-orbit-rx', fmt(spec.rx));
    setAttr(el, 'data-orbit-ry', fmt(spec.ry));
    setAttr(el, 'data-orbit-inclination', fmt(spec.inclinationDeg));
    setAttr(el, 'data-orbit-tilt', fmt(spec.tiltDeg));
    setAttr(el, 'data-orbit-ecc', fmt(spec.eccentricity));
    setAttr(el, 'data-orbit-speed', fmt(spec.speed));
    setAttr(el, 'data-orbit-phase', fmt(spec.phase));
    setAttr(el, 'data-orbit-base-x', fmt(spec.baseX));
    setAttr(el, 'data-orbit-base-y', fmt(spec.baseY));
    setAttr(el, 'data-orbit-depth-scale', fmt(spec.depthScale));
    if (spec.alignTangent) {
      setAttr(el, 'data-orbit-align-tangent', '1');
    } else {
      removeAttr(el, 'data-orbit-align-tangent');
    }
    if (spec.selfSpinDeg) {
      setAttr(el, 'data-orbit-self-spin', fmt(spec.selfSpinDeg));
    } else {
      removeAttr(el, 'data-orbit-self-spin');
    }
    if (spec.trackEye) {
      setAttr(el, 'data-orbit-track-eye', '1');
    } else {
      removeAttr(el, 'data-orbit-track-eye');
    }
  }

  function buildOrbitActorMarkup(rawSpec, planetId) {
    const spec = normalizeOrbitSpec(rawSpec, planetId);
    const sample0 = sampleOrbit(spec, 0);
    const tf = buildOrbitTransform(sample0, spec.baseX, spec.baseY);
    const attrs = ['class="orbit-actor"'];
    if (spec.id) {
      attrs.push('data-orbit-id="' + escapeAttr(spec.id) + '"');
    }
    attrs.push('data-orbit-cx="' + fmt(spec.cx) + '"');
    attrs.push('data-orbit-cy="' + fmt(spec.cy) + '"');
    attrs.push('data-orbit-rx="' + fmt(spec.rx) + '"');
    attrs.push('data-orbit-ry="' + fmt(spec.ry) + '"');
    attrs.push('data-orbit-inclination="' + fmt(spec.inclinationDeg) + '"');
    attrs.push('data-orbit-tilt="' + fmt(spec.tiltDeg) + '"');
    attrs.push('data-orbit-ecc="' + fmt(spec.eccentricity) + '"');
    attrs.push('data-orbit-speed="' + fmt(spec.speed) + '"');
    attrs.push('data-orbit-phase="' + fmt(spec.phase) + '"');
    attrs.push('data-orbit-base-x="' + fmt(spec.baseX) + '"');
    attrs.push('data-orbit-base-y="' + fmt(spec.baseY) + '"');
    attrs.push('data-orbit-depth-scale="' + fmt(spec.depthScale) + '"');
    if (spec.alignTangent) {
      attrs.push('data-orbit-align-tangent="1"');
    }
    if (spec.selfSpinDeg) {
      attrs.push('data-orbit-self-spin="' + fmt(spec.selfSpinDeg) + '"');
    }
    if (spec.trackEye) {
      attrs.push('data-orbit-track-eye="1"');
    }
    attrs.push('transform="' + tf + '"');
    const body = rawSpec && rawSpec.markup ? String(rawSpec.markup) : '';
    return {
      spec: spec,
      sample: sample0,
      inFront: sample0.inFront,
      xml: '<g ' + attrs.join(' ') + '>' + body + '</g>',
    };
  }

  function compileOrbitActors(orbitsArray, planetId) {
    if (!Array.isArray(orbitsArray) || orbitsArray.length === 0) {
      return { backXml: '', frontXml: '', count: 0 };
    }
    let backXml = '';
    let frontXml = '';
    for (let i = 0; i < orbitsArray.length; i += 1) {
      const built = buildOrbitActorMarkup(orbitsArray[i], planetId);
      if (built.inFront) {
        frontXml += built.xml;
      } else {
        backXml += built.xml;
      }
    }
    return {
      backXml: backXml,
      frontXml: frontXml,
      count: orbitsArray.length,
    };
  }
  root.SolarOrbitSystem = {
    DEFAULT_PLANET_CENTERS: DEFAULT_PLANET_CENTERS,
    keplerSpeed: keplerSpeed,
    normalizeOrbitSpec: normalizeOrbitSpec,
    sampleOrbit: sampleOrbit,
    buildOrbitTransform: buildOrbitTransform,
    readOrbitSpecFromElement: readOrbitSpecFromElement,
    writeOrbitSpecToElement: writeOrbitSpecToElement,
    buildOrbitActorMarkup: buildOrbitActorMarkup,
    compileOrbitActors: compileOrbitActors,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

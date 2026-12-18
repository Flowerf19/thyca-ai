(function (root) {
  'use strict';
  const orbits = root.SolarOrbitSystem;
  const {
    THYCA_STATES,
    IDLE_MODES,
    IDLE_CATALOG,
    STATE_MOTION_CONFIG,
    PLANET_PERSONALITIES,
    DEFAULT_PERSONALITY,
    finiteOr,
    clamp,
    lerp,
    fmt,
    randRange,
    nowFallback,
    isReducedMotion,
    hasAttr,
    getAttr,
    setAttr,
    removeAttr,
    detectPlanetId,
    getPersonality,
    pickWeightedIdle,
    buildEyeTransform,
    buildMouthTransform,
    cloneOrbitSpec,
    applyOrbitSpecToRecord,
    describeParent,
    reparentNode,
  } = root.SolarMotionPresets;
  function createController(options) {
    const opts = options || {};
    let enabled = opts.enabled !== undefined ? Boolean(opts.enabled) : true;
    let gazeEnabled = opts.gazeEnabled !== undefined ? Boolean(opts.gazeEnabled) : true;
    let rareSignatureIdle = opts.rareSignatureIdle !== undefined ? Boolean(opts.rareSignatureIdle) : true;
    const rareIdleChance = Number.isFinite(opts.rareIdleChance) ? clamp(opts.rareIdleChance, 0, 1) : 0.12;
    const rareIdleDurationMs = Number.isFinite(opts.rareIdleDurationMs) ? Math.max(800, opts.rareIdleDurationMs) : 2600;
    const manualLoop = Boolean(opts.manualLoop);
    const onStatusChange = typeof opts.onStatusChange === 'function' ? opts.onStatusChange : null;
    const onRareIdle = typeof opts.onRareIdle === 'function' ? opts.onRareIdle : null;
    const onPet = typeof opts.onPet === 'function' ? opts.onPet : null;
    const onPokeCombo = typeof opts.onPokeCombo === 'function' ? opts.onPokeCombo : null;

    const instances = new Map();
    const pointer = {
      active: false,
      x: 0,
      y: 0,
      lastMoveAt: -Infinity,
      stampPending: false,
    };
    const focus = {
      active: false,
      x: 0,
      y: 0,
      setAt: -Infinity,
      until: -Infinity,
      excludeSvg: null,
      pendingDurationMs: 0,
    };

    let rafId = null;
    let destroyed = false;
    let lastStepAt = null;
    let seq = 0;

    function applyIdleAttr(svgEl, mode) {
      if (mode) {
        setAttr(svgEl, 'data-idle', mode);
        if (svgEl && svgEl.dataset && svgEl.dataset.idle !== mode) {
          svgEl.dataset.idle = mode;
        }
      } else {
        removeAttr(svgEl, 'data-idle');
        if (svgEl && svgEl.dataset && Object.prototype.hasOwnProperty.call(svgEl.dataset, 'idle')) {
          delete svgEl.dataset.idle;
        }
      }
    }

    function resetDomTransforms(inst) {
      for (let i = 0; i < inst.eyes.length; i += 1) {
        removeAttr(inst.eyes[i].el, 'transform');
      }
      if (inst.mouthEl) {
        removeAttr(inst.mouthEl, 'transform');
      }
      for (let i = 0; i < inst.orbits.length; i += 1) {
        const o = inst.orbits[i];
        if (o.initialTransform !== null) {
          setAttr(o.el, 'transform', o.initialTransform);
        } else {
          removeAttr(o.el, 'transform');
        }
        const restoreParent = o.initialParent || o.frontParent;
        if (restoreParent) {
          o.currentParent = reparentNode(o.el, restoreParent, o.currentParent);
        }
        const sample0 = orbits.sampleOrbit(o, 0);
        o.inFront = sample0.inFront;
        o.px = Number(fmt(sample0.px));
        o.py = Number(fmt(sample0.py));
        o.z = Number(fmt(sample0.z));
        o.scale = Number(fmt(sample0.scale));
        o.angleDeg = Number(fmt(sample0.angleDeg));
        o.parentId = describeParent(o.currentParent);
      }
      if (inst.container && inst.container.style) {
        inst.container.style.transform = '';
      }
      if (inst.bodyPose) {
        inst.bodyPose.tx = 0;
        inst.bodyPose.ty = 0;
        inst.bodyPose.rot = 0;
        inst.bodyPose.sx = 1;
        inst.bodyPose.sy = 1;
      }
    }

    function notifyStatus(inst) {
      if (!onStatusChange) return;
      onStatusChange(inst.svgEl, getInstanceState(inst.svgEl));
    }

    function queryInstanceNodes(svgEl, isSignature) {
      const slot = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('#face-slot') : null;
      const backLayer = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('#layer-ring-back') : null;
      const ringFrontLayer = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('#layer-ring-front') : null;
      const overlayLayer = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('.expr-overlay') : null;
      const orientationDeg = finiteOr(Number(getAttr(slot, 'data-orientation')), 0);
      const rawEyes =
        typeof svgEl.querySelectorAll === 'function'
          ? Array.prototype.slice.call(svgEl.querySelectorAll('.eye-group'))
          : [];
      const eyes = rawEyes.map(function (el) {
        const cls = String(getAttr(el, 'class') || '');
        const isLeft = cls.indexOf('eye-left') !== -1;
        const isRight = cls.indexOf('eye-right') !== -1;
        const rawEyeCx = getAttr(el, 'data-eye-cx');
        const rawEyeCy = getAttr(el, 'data-eye-cy');
        const cx = rawEyeCx !== null ? finiteOr(Number(rawEyeCx), 0) : isLeft ? -18 : isRight ? 18 : 0;
        const cy = rawEyeCy !== null ? finiteOr(Number(rawEyeCy), -1.5) : -1.5;
        const blinkable = getAttr(el, 'data-blinkable') === 'true';
        const rawRange = getAttr(el, 'data-gaze-range');
        const defaultRange = isSignature ? 2.4 : 3.0;
        const gazeRange = rawRange !== null ? finiteOr(Number(rawRange), defaultRange) : defaultRange;
        return {
          el: el,
          isLeft: isLeft,
          cx: cx,
          cy: cy,
          blinkable: blinkable,
          gazeRange: clamp(gazeRange, 0, 8),
        };
      });
      const mouthEl = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('.mouth-group') : null;
      const rawMouthCy = mouthEl ? getAttr(mouthEl, 'data-mouth-cy') : null;
      const mouthCy = rawMouthCy !== null ? finiteOr(Number(rawMouthCy), 4.0) : 4.0;
      const rawOrbits =
        typeof svgEl.querySelectorAll === 'function'
          ? Array.prototype.slice.call(svgEl.querySelectorAll('.orbit-actor'))
          : [];
      const orbitsList = rawOrbits.map(function (el, idx) {
        const spec = orbits.readOrbitSpecFromElement(el);
        if (!spec.id) {
          spec.id = 'orbit-' + (idx + 1);
        }
        const cls = String(getAttr(el, 'class') || '');
        const isPermanentMoon =
          cls.indexOf('permanent-moon') !== -1 || cls.indexOf('earth-companion-moon') !== -1;
        const liveParent = el.parentNode || el.parentElement || null;
        const frontParent = isPermanentMoon
          ? ringFrontLayer || liveParent
          : liveParent && liveParent === ringFrontLayer
            ? ringFrontLayer
            : overlayLayer || ringFrontLayer || (liveParent !== backLayer ? liveParent : null) || liveParent;
        const initialTransform = getAttr(el, 'transform');
        const sample0 = orbits.sampleOrbit(spec, 0);
        const initialParent = isPermanentMoon
          ? sample0.inFront
            ? frontParent
            : backLayer || frontParent
          : liveParent || frontParent;
        const rec = {
          el: el,
          isPermanentMoon: isPermanentMoon,
          originAt: null,
          initialSpec: cloneOrbitSpec(spec),
          initialTransform: initialTransform,
          initialParent: initialParent,
          frontParent: frontParent,
          currentParent: liveParent || initialParent,
          inFront: sample0.inFront,
          px: Number(fmt(sample0.px)),
          py: Number(fmt(sample0.py)),
          z: Number(fmt(sample0.z)),
          scale: Number(fmt(sample0.scale)),
          angleDeg: Number(fmt(sample0.angleDeg)),
          parentId: describeParent(liveParent || initialParent),
        };
        applyOrbitSpecToRecord(rec, spec);
        return rec;
      });
      return {
        orientationDeg: orientationDeg,
        eyes: eyes,
        mouthEl: mouthEl,
        mouthCy: mouthCy,
        backLayer: backLayer,
        orbits: orbitsList,
        hasCompanionMoon: Boolean(
          typeof svgEl.querySelector === 'function' && svgEl.querySelector('.earth-companion-moon')
        ),
      };
    }

    function stopLoop() {
      if (rafId !== null && typeof cancelAnimationFrame === 'function') {
        cancelAnimationFrame(rafId);
      }
      rafId = null;
    }

    function scheduleLoop() {
      if (destroyed || manualLoop || !enabled || instances.size === 0) return;
      if (rafId !== null) return;
      if (typeof requestAnimationFrame !== 'function') return;
      rafId = requestAnimationFrame(function (ts) {
        rafId = null;
        if (destroyed || !enabled || instances.size === 0) return;
        if (typeof document !== 'undefined' && document.hidden) {
          lastStepAt = null;
          scheduleLoop();
          return;
        }
        step(ts);
        scheduleLoop();
      });
    }

    function computeBlinkScale(inst, now) {
      if (now < inst.pokeUntil) {
        inst.blinkPhase = 'idle';
        inst.pendingDoubleBlink = false;
        return 1;
      }
      if (inst.blinkPhase === 'idle') {
        if (now >= inst.nextBlinkAt) {
          inst.blinkPhase = 'closing';
          inst.blinkPhaseStart = now;
          inst.pendingDoubleBlink = Math.random() < 0.2;
        }
        return 1;
      }
      const elapsed = Math.max(0, now - inst.blinkPhaseStart);
      if (inst.blinkPhase === 'closing') {
        if (elapsed >= 68) {
          inst.blinkPhase = 'hold';
          inst.blinkPhaseStart = now;
          return 0.08;
        }
        return lerp(1, 0.08, elapsed / 68);
      }
      if (inst.blinkPhase === 'hold') {
        if (elapsed >= 36) {
          inst.blinkPhase = 'opening';
          inst.blinkPhaseStart = now;
        }
        return 0.08;
      }
      if (inst.blinkPhase === 'opening') {
        if (elapsed >= 96) {
          if (inst.pendingDoubleBlink) {
            inst.pendingDoubleBlink = false;
            inst.blinkPhase = 'double-wait';
            inst.blinkPhaseStart = now;
          } else {
            inst.blinkPhase = 'idle';
            const blinkMult = getPersonality(inst.planetId).blinkScale || 1;
            inst.nextBlinkAt = now + randRange(2400, 5400) * blinkMult;
          }
          return 1;
        }
        return lerp(0.08, 1, elapsed / 96);
      }
      if (inst.blinkPhase === 'double-wait') {
        if (elapsed >= 150) {
          inst.blinkPhase = 'closing';
          inst.blinkPhaseStart = now;
        }
        return 1;
      }
      inst.blinkPhase = 'idle';
      return 1;
    }

    function updateIdleMoment(inst, now) {
      if (inst.state !== 'idle') {
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(inst.svgEl, null);
          notifyStatus(inst);
        }
        return null;
      }
      if (inst.lockedIdleMode) {
        if (inst.activeIdleMode !== inst.lockedIdleMode) {
          inst.activeIdleMode = inst.lockedIdleMode;
          inst.idleStartedAt = now;
          applyIdleAttr(inst.svgEl, inst.activeIdleMode);
          notifyStatus(inst);
        }
        return inst.activeIdleMode;
      }
      if (!inst.autoIdle) {
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(inst.svgEl, null);
          notifyStatus(inst);
        }
        return null;
      }
      if (inst.activeIdleMode !== null) {
        if (now >= inst.idleEndsAt) {
          inst.lastIdleMode = inst.activeIdleMode;
          inst.activeIdleMode = null;
          inst.nextIdleAt = now + randRange(6500, 12500);
          applyIdleAttr(inst.svgEl, null);
          notifyStatus(inst);
        }
        return inst.activeIdleMode;
      }
      if (now >= inst.nextIdleAt) {
        if (
          rareSignatureIdle &&
          onRareIdle &&
          inst.planetId &&
          !inst.rareActive &&
          !isReducedMotion() &&
          now >= inst.nextRareIdleAt &&
          Math.random() < rareIdleChance
        ) {
          inst.rareActive = true;
          inst.nextRareIdleAt = now + 26000;
          inst.nextIdleAt = now + randRange(7500, 13000);
          onRareIdle(inst.svgEl, inst.planetId, rareIdleDurationMs);
          return null;
        }
        const picked = pickWeightedIdle(inst.lastIdleMode, inst.planetId);
        const meta = IDLE_CATALOG[picked];
        inst.activeIdleMode = picked;
        inst.idleStartedAt = now;
        inst.idleEndsAt = now + (meta ? meta.durationMs : 2800);
        applyIdleAttr(inst.svgEl, picked);
        notifyStatus(inst);
        return picked;
      }
      return null;
    }

    function computeStateGaze(inst, cfg, now, tSec) {
      const mode = cfg.scanMode;
      if (mode === 'think') {
        return {
          x: cfg.restGazeX + Math.sin(tSec * 1.15 + inst.phaseOffset) * 0.35,
          y: cfg.restGazeY + Math.cos(tSec * 0.85 + inst.phaseOffset) * 0.25,
        };
      }
      if (mode === 'work') {
        return {
          x: Math.sin(tSec * 3.8 + inst.phaseOffset) * 2.0,
          y: cfg.restGazeY,
        };
      }
      if (mode === 'write') {
        const cycle = (((tSec * 0.72 + inst.phaseOffset * 0.2) % 1) + 1) % 1;
        const x = cycle < 0.78 ? -1.8 + (cycle / 0.78) * 3.6 : 1.8 - ((cycle - 0.78) / 0.22) * 3.6;
        return { x: x, y: cfg.restGazeY };
      }
      if (mode === 'group') {
        if (now >= inst.nextGroupGlanceAt) {
          const targets = [
            [-2.4, -0.25],
            [2.4, -0.25],
            [0, -0.15],
            [-1.8, 0.45],
            [1.8, 0.45],
          ];
          const pick = targets[Math.floor(Math.random() * targets.length)];
          inst.groupTargetX = pick[0];
          inst.groupTargetY = pick[1];
          inst.nextGroupGlanceAt = now + randRange(1100, 2200);
        }
        return { x: inst.groupTargetX, y: inst.groupTargetY };
      }
      if (mode === 'wander') {
        if (now >= inst.nextWanderAt) {
          inst.wanderTargetX = randRange(-2.1, 2.1);
          inst.wanderTargetY = randRange(-1.1, 0.9);
          inst.nextWanderAt = now + randRange(1800, 3800);
        }
        return { x: cfg.restGazeX + inst.wanderTargetX, y: cfg.restGazeY + inst.wanderTargetY };
      }
      return { x: cfg.restGazeX, y: cfg.restGazeY };
    }

    function measureCenter(el, rectCache) {
      if (!el || el.isConnected === false || typeof el.getBoundingClientRect !== 'function') {
        return null;
      }
      if (rectCache && rectCache.has(el)) {
        return rectCache.get(el);
      }
      const rect = el.getBoundingClientRect();
      if (!rect || !Number.isFinite(rect.left) || !Number.isFinite(rect.top)) {
        if (rectCache) rectCache.set(el, null);
        return null;
      }
      const w = finiteOr(rect.width, 0);
      const h = finiteOr(rect.height, 0);
      if (w <= 0 && h <= 0) {
        if (rectCache) rectCache.set(el, null);
        return null;
      }
      const center = { x: rect.left + w * 0.5, y: rect.top + h * 0.5, w: w, h: h };
      if (rectCache) rectCache.set(el, center);
      return center;
    }

    function computeWorldPointOffset(inst, targetX, targetY, rectCache) {
      const own = measureCenter(inst.svgEl, rectCache);
      if (!own) return null;
      const dx = targetX - own.x;
      const dy = targetY - own.y;
      const dist = Math.hypot(dx, dy);
      if (!Number.isFinite(dist) || dist < 0.001) {
        return { x: 0, y: 0 };
      }
      const radius = Math.max(120, Math.min(340, Math.max(own.w, own.h) * 2.1));
      const mag = Math.min(1, dist / radius);
      return {
        x: (dx / dist) * mag,
        y: (dy / dist) * mag,
      };
    }

    function orientWorldOffset(inst, wx, wy) {
      const rad = (-inst.orientationDeg * Math.PI) / 180;
      const cosR = Math.cos(rad);
      const sinR = Math.sin(rad);
      return {
        x: wx * cosR - wy * sinR,
        y: wx * sinR + wy * cosR,
      };
    }

    function computeOrientedGaze(inst, targetX, targetY, rectCache) {
      const world = computeWorldPointOffset(inst, targetX, targetY, rectCache);
      if (!world) return null;
      return orientWorldOffset(inst, world.x, world.y);
    }

    function computeInstanceTargetGaze(inst, rectCache) {
      const tgt = inst.gazeTarget;
      if (!tgt) return null;
      if (tgt.kind === 'dir') {
        return orientWorldOffset(inst, tgt.dx, tgt.dy);
      }
      if (tgt.kind === 'point') {
        return computeOrientedGaze(inst, tgt.x, tgt.y, rectCache);
      }
      if (tgt.kind === 'el') {
        const pt = measureCenter(tgt.el, rectCache);
        if (!pt) return null;
        return computeOrientedGaze(inst, pt.x, pt.y, rectCache);
      }
      return null;
    }

    function computePointerGaze(inst, rectCache) {
      return computeOrientedGaze(inst, pointer.x, pointer.y, rectCache);
    }

    function computeFocusGaze(inst, rectCache) {
      return computeOrientedGaze(inst, focus.x, focus.y, rectCache);
    }

    function computeTargetBodyPose(inst, now, activeIdleMode) {
      const t = now * 0.001;
      const ph = inst.phaseOffset || 0;
      const out = { tx: 0, ty: 0, rot: 0, sx: 1, sy: 1 };

      if (now < inst.petUntil && inst.state !== 'offline' && inst.state !== 'error') {
        const w = Math.sin(t * 7.2 + ph);
        out.ty = -1.6 + 1.0 * w;
        out.rot = 2.6 * Math.sin(t * 4.1 + ph);
        out.sx = 1.024 + 0.012 * w;
        out.sy = 0.976 - 0.012 * w;
        return out;
      }

      if (inst.signatureMode) {
        const expr = inst.expression || '';
        if (expr === 'sun/flare' || expr === 'sun/solar-flare') {
          const w = 0.5 - 0.5 * Math.cos(t * 2.42 + ph);
          out.ty = -2.2 * w;
          out.sx = 1 + 0.02 * w;
          out.sy = 1 - 0.015 * w;
          return out;
        }
        if (expr === 'mercury/baked-freeze') {
          const cyc = ((t * 0.36 + ph * 0.1) % 1 + 1) % 1;
          if (cyc > 0.72) {
            const s = Math.sin((cyc - 0.72) * 56);
            out.tx = 1.6 * s;
            out.rot = 1.1 * s;
          }
          return out;
        }
        if (expr === 'mercury/speed-orbit') {
          const w = 0.5 - 0.5 * Math.cos(t * 5.0 + ph);
          out.tx = 2.0 * w;
          out.ty = -1.8 * w;
          out.rot = 2.2 * w;
          return out;
        }
        if (expr === 'venus/sauna-diva') {
          const w = Math.sin(t * 1.5 + ph);
          out.ty = -1.1 * w;
          out.rot = -1.4 * w;
          out.sx = 1 + 0.016 * w;
          out.sy = 1 - 0.014 * w;
          return out;
        }
        if (expr === 'venus/retrograde') {
          out.ty = -1.0 * (0.5 - 0.5 * Math.cos(t * 1.75 + ph));
          out.rot = 2.8 * Math.sin(t * 1.75 + ph);
          return out;
        }
        if (expr === 'earth/satellite-swarm') {
          out.ty = -1.0 + 1.1 * Math.cos(t * 1.36 + ph);
          out.rot = 1.5 * Math.sin(t * 1.36 + ph);
          return out;
        }
        if (expr === 'mars/dust-storm' || expr === 'mars/hold-air') {
          out.tx = 1.2 * Math.sin(t * 3.1 + ph);
          out.ty = -1.0 * (0.5 - 0.5 * Math.cos(t * 2.2 + ph));
          out.rot = 1.6 * Math.sin(t * 2.2 + ph);
          return out;
        }
        if (expr === 'jupiter/bruised') {
          out.ty = -0.8 * Math.sin(t * 1.6 + ph);
          out.rot = 1.8 * Math.sin(t * 1.6 + ph);
          return out;
        }
        if (expr === 'uranus/stink-puff') {
          out.tx = -1.4 * Math.sin(t * 2.1 + ph);
          out.rot = -2.1 * Math.sin(t * 2.1 + ph);
          return out;
        }
        if (expr === 'neptune/supersonic') {
          const w = 0.5 - 0.5 * Math.cos(t * 3.4 + ph);
          out.tx = -2.1 * w;
          out.ty = -0.7 * w;
          out.rot = -2.2 * w;
          return out;
        }
        if (expr === 'pluto/pout-heart') {
          const w = 0.5 - 0.5 * Math.cos(t * 1.9 + ph);
          out.ty = -1.0 * w;
          out.sx = 1 + 0.03 * w;
          out.sy = 1 - 0.022 * w;
          out.rot = -1.4 * Math.sin(t * 1.9 + ph);
          return out;
        }
        const bSig = 0.5 - 0.5 * Math.cos(t * 1.43 + ph);
        out.ty = -1.8 * bSig;
        out.sx = 1 + 0.016 * bSig;
        out.sy = 1 - 0.014 * bSig;
        return out;
      }

      if (inst.state === 'idle' && activeIdleMode) {
        if (activeIdleMode === 'peek') {
          out.tx = 4.0;
          out.rot = 4.0;
          return out;
        }
        if (activeIdleMode === 'hum') {
          out.ty = -1.0 + 1.4 * Math.cos(t * 3.8);
          out.rot = 3.2 * Math.sin(t * 1.9);
          return out;
        }
        if (activeIdleMode === 'dream') {
          out.ty = -2.2 + 1.4 * Math.sin(t * 1.5);
          out.rot = 2.6 * Math.sin(t * 1.1);
          return out;
        }
        if (activeIdleMode === 'stretch') {
          const u = clamp((now - inst.idleStartedAt) / 2200, 0, 1);
          if (u < 0.22) {
            const f = u / 0.22;
            out.ty = 2.0 * f;
            out.sx = 1 + 0.05 * f;
            out.sy = 1 - 0.06 * f;
          } else if (u < 0.65) {
            const f = Math.sin(((u - 0.22) / 0.43) * Math.PI);
            out.ty = -5.2 * f;
            out.sx = 1 - 0.06 * f;
            out.sy = 1 + 0.08 * f;
          }
          return out;
        }
        if (activeIdleMode === 'sleepy') {
          const w = 0.5 - 0.5 * Math.cos(t * 1.85);
          out.ty = 3.4 * w;
          out.rot = 5.0 * w;
          out.sx = 1 + 0.025 * w;
          out.sy = 1 - 0.032 * w;
          return out;
        }
        if (activeIdleMode === 'wink') {
          out.rot = -3.4;
          return out;
        }
        if (activeIdleMode === 'shy') {
          out.tx = -4.6;
          out.sx = 0.98;
          out.sy = 0.99;
          return out;
        }
      }

      const persona = getPersonality(inst.planetId);
      const bRate = persona.breathRate || 1;
      const bAmp = persona.breathAmp || 1;

      if (inst.expression === 'scared') {
        const s = Math.sin(t * 14 + ph);
        out.tx = 0.45 * s;
        out.ty = -0.35 + 0.35 * Math.abs(s);
        out.rot = 0.4 * s;
        return out;
      }
      if (inst.expression === 'angry') {
        const w = 0.5 - 0.5 * Math.cos(t * 3.6 + ph);
        out.ty = -0.8 * w;
        out.sx = 1 + 0.028 * w;
        out.sy = 1 - 0.022 * w;
        out.rot = -1.6 * Math.sin(t * 3.6 + ph);
        return out;
      }
      if (inst.expression === 'love') {
        const w = 0.5 - 0.5 * Math.cos(t * 2.8 + ph);
        out.ty = -2.2 * w;
        out.rot = 2.4 * Math.sin(t * 1.6 + ph);
        return out;
      }

      if (inst.state === 'waiting') {
        out.ty = (-0.8 + 1.2 * Math.cos(t * 1.31 * bRate + ph)) * bAmp;
        out.rot = 1.6 * Math.sin(t * 1.31 * bRate + ph);
        return out;
      }
      if (inst.state === 'thinking') {
        const w = 0.5 - 0.5 * Math.cos(t * 2.0 + ph);
        out.ty = -1.6 * w;
        out.rot = -2.2 - 2.1 * w;
        return out;
      }
      if (inst.state === 'working') {
        const w = Math.sin(t * 8.4 + ph);
        out.ty = -0.8 - 1.5 * w;
        out.sx = 1 - 0.016 * w;
        out.sy = 1 + 0.019 * w;
        return out;
      }
      if (inst.state === 'writing') {
        out.tx = 1.6 * Math.sin(t * 5.2 + ph);
        out.ty = -0.4 + 0.7 * Math.cos(t * 5.2 + ph);
        out.rot = 2.1 * Math.sin(t * 5.2 + ph);
        return out;
      }
      if (inst.state === 'done') {
        const w = 0.5 - 0.5 * Math.cos(t * 3.1 + ph);
        out.ty = -2.6 * w;
        out.sx = 1 - 0.014 * w;
        out.sy = 1 + 0.018 * w;
        return out;
      }
      if (inst.state === 'confused') {
        out.ty = -0.7 * (0.5 - 0.5 * Math.cos(t * 1.85 + ph));
        out.rot = 5.4 * Math.sin(t * 1.85 + ph);
        return out;
      }
      if (inst.state === 'offline') {
        const w = 0.5 - 0.5 * Math.cos(t * 1.21 + ph);
        out.ty = 1.8 * w;
        out.rot = -1.0 + 2.5 * w;
        out.sx = 1 + 0.024 * w;
        out.sy = 1 - 0.026 * w;
        return out;
      }
      if (inst.state === 'group') {
        out.ty = -1.5 + 1.8 * Math.cos(t * 6.4 + ph);
        out.rot = 2.8 * Math.sin(t * 3.2 + ph);
        return out;
      }

      const b = 0.5 - 0.5 * Math.cos(t * 1.43 * bRate + ph);
      out.ty = -1.8 * bAmp * b;
      out.sx = 1 + 0.018 * bAmp * b;
      out.sy = 1 - 0.015 * bAmp * b;
      return out;
    }

    function applyTransitionBeat(inst, now, prevState, prevExpr, nextState, nextExpr, transitionOpt) {
      if (!inst || !enabled) return;
      const s = inst.spring;
      const wasAsleep = prevState === 'offline' || prevExpr === 'sleep';
      const isAsleep = nextState === 'offline' || nextExpr === 'sleep';
      const mode = transitionOpt || 'auto';

      if (mode === 'none') return;

      if (wasAsleep && !isAsleep) {
        s.vsy += 1.65;
        s.vy -= 10;
        s.vtilt += (Math.random() < 0.5 ? -1 : 1) * 16;
        inst.eyeScaleLeft.sy = 0.14;
        inst.eyeScaleRight.sy = 0.14;
        inst.eyeScaleLeft.sx = 1.1;
        inst.eyeScaleRight.sx = 1.1;
        inst.wakeUntil = now + 420;
        inst.blinkPhase = 'idle';
        inst.pendingDoubleBlink = false;
        inst.nextBlinkAt = now + 760;
        return;
      }
      if (!wasAsleep && isAsleep) {
        s.vsy -= 0.95;
        s.vy += 6;
        s.vtilt += 9;
        return;
      }
      const fromActiveWork = prevState === 'working' || prevState === 'writing';
      const isVictory =
        (nextState === 'done' && prevState !== 'done') ||
        ((nextExpr === 'excited' || nextExpr === 'love') && prevExpr !== nextExpr && fromActiveWork);
      if (isVictory) {
        s.vsy += fromActiveWork ? 2.9 : 2.5;
        s.vy -= fromActiveWork ? 31 : 26;
        s.vtilt -= fromActiveWork ? 14 : 10;
        inst.victoryUntil = now + 340;
        return;
      }
      const isStartle =
        (nextState === 'mention' && prevState !== 'mention') ||
        (nextState === 'error' && prevState !== 'error') ||
        ((nextExpr === 'alert' || nextExpr === 'scared' || nextExpr === 'error') && prevExpr !== nextExpr);
      if (isStartle) {
        if (nextState === 'error' || nextExpr === 'error') {
          s.vx -= 34;
          s.vtilt -= 22;
        } else {
          s.vsy += 2.35;
          s.vy -= 21;
          s.vtilt -= 13;
        }
        inst.startleUntil = now + 280;
        return;
      }
      if (mode === 'settle' || prevExpr !== nextExpr || prevState !== nextState) {
        s.vsy -= 0.75;
        s.vy += 4;
        if (!isAsleep) {
          inst.eyeScaleLeft.sy = Math.min(inst.eyeScaleLeft.sy, 0.48);
          inst.eyeScaleRight.sy = Math.min(inst.eyeScaleRight.sy, 0.48);
          inst.wakeUntil = Math.max(inst.wakeUntil, now + 180);
        }
      }
    }

    function stepSpring(inst, now, dt, activeIdleMode) {
      const s = inst.spring;
      const k = 195;
      const d = 15.5;

      const ax = -k * s.x - d * s.vx;
      const ay = -k * s.y - d * s.vy;
      const asy = -k * (s.scaleY - 1) - d * s.vsy;
      const atilt = -k * s.tilt - d * s.vtilt;

      s.vx += ax * dt;
      s.vy += ay * dt;
      s.vsy += asy * dt;
      s.vtilt += atilt * dt;

      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.scaleY += s.vsy * dt;
      s.tilt += s.vtilt * dt;

      const settled =
        Math.abs(s.x) < 0.04 &&
        Math.abs(s.y) < 0.04 &&
        Math.abs(s.scaleY - 1) < 0.0015 &&
        Math.abs(s.tilt) < 0.04 &&
        Math.abs(s.vx) < 0.08 &&
        Math.abs(s.vy) < 0.08 &&
        Math.abs(s.vsy) < 0.01 &&
        Math.abs(s.vtilt) < 0.08;

      if (settled) {
        s.x = 0;
        s.y = 0;
        s.scaleY = 1;
        s.tilt = 0;
        s.vx = 0;
        s.vy = 0;
        s.vsy = 0;
        s.vtilt = 0;
      }

      const targetPose = computeTargetBodyPose(inst, now, activeIdleMode);
      const bp = inst.bodyPose;
      const poseSmooth = clamp(dt * 6.5, 0.06, 1);
      bp.tx = lerp(bp.tx, targetPose.tx, poseSmooth);
      bp.ty = lerp(bp.ty, targetPose.ty, poseSmooth);
      bp.rot = lerp(bp.rot, targetPose.rot, poseSmooth);
      bp.sx = lerp(bp.sx, targetPose.sx, poseSmooth);
      bp.sy = lerp(bp.sy, targetPose.sy, poseSmooth);

      if (inst.container && inst.container.style) {
        const sy = clamp(bp.sy * s.scaleY, 0.74, 1.28);
        const sx = clamp(bp.sx * (2 - s.scaleY), 0.76, 1.26);
        const tx = clamp(bp.tx + s.x, -26, 26);
        const ty = clamp(bp.ty + s.y, -26, 26);
        const rot = clamp(bp.rot + s.tilt, -24, 24);
        const isRest =
          Math.abs(tx) < 0.03 &&
          Math.abs(ty) < 0.03 &&
          Math.abs(rot) < 0.03 &&
          Math.abs(sx - 1) < 0.001 &&
          Math.abs(sy - 1) < 0.001;
        if (isRest) {
          inst.container.style.transform = '';
        } else {
          inst.container.style.transform =
            'translate3d(' +
            fmt(tx) +
            'px, ' +
            fmt(ty) +
            'px, 0) rotate(' +
            fmt(rot) +
            'deg) scale(' +
            fmt(sx) +
            ', ' +
            fmt(sy) +
            ')';
        }
      }
    }

    function applySingleOrbitSample(inst, o, elapsed) {
      const sample = orbits.sampleOrbit(o, elapsed);
      const targetParent = sample.inFront ? o.frontParent : inst.backLayer || o.frontParent;
      if (targetParent) {
        o.currentParent = reparentNode(o.el, targetParent, o.currentParent);
      }
      setAttr(o.el, 'transform', orbits.buildOrbitTransform(sample, o.baseX, o.baseY));
      o.inFront = sample.inFront;
      o.px = Number(fmt(sample.px));
      o.py = Number(fmt(sample.py));
      o.z = Number(fmt(sample.z));
      o.scale = Number(fmt(sample.scale));
      o.angleDeg = Number(fmt(sample.angleDeg));
      o.parentId = describeParent(o.currentParent);
      return sample;
    }

    function stepOrbits(inst, now) {
      if (!inst.orbits || inst.orbits.length === 0) return null;
      let trackedOrbit = null;
      for (let i = 0; i < inst.orbits.length; i += 1) {
        const o = inst.orbits[i];
        const origin = Number.isFinite(o.originAt) ? o.originAt : inst.orbitOriginAt;
        const elapsed = Math.max(0, (now - origin) * 0.001);
        applySingleOrbitSample(inst, o, elapsed);
        if (o.trackEye && !trackedOrbit) {
          trackedOrbit = o;
        }
      }
      return trackedOrbit;
    }

    function computeOrbitEyeGaze(inst, orbit) {
      if (!orbit) return null;
      const dx = orbit.px - orbit.cx;
      const dy = orbit.py - orbit.cy;
      const norm = Math.max(Math.abs(orbit.rx), Math.abs(orbit.ry), 1);
      const nx = clamp(dx / norm, -1, 1);
      const ny = clamp(dy / norm, -1, 1);
      const rad = (-inst.orientationDeg * Math.PI) / 180;
      const cosR = Math.cos(rad);
      const sinR = Math.sin(rad);
      return {
        x: (nx * cosR - ny * sinR) * 3.0,
        y: (nx * sinR + ny * cosR) * 3.0,
      };
    }

    function stepInstance(inst, now, dt, pointerActive, focusActive, reduced, rectCache) {
      if (!inst.timersSeeded) {
        inst.timersSeeded = true;
        inst.orbitOriginAt = now;
        inst.nextBlinkAt = now + randRange(1200, 4600);
        inst.nextWanderAt = now + randRange(1200, 3200);
        inst.nextGroupGlanceAt = now + randRange(900, 2200);
        inst.nextIdleAt = now + randRange(6500, 12500);
      }
      if (inst.pokePending) {
        inst.pokePending = false;
        inst.pokeStartedAt = now;
        inst.pokeUntil = now + 440;
        inst.nextBlinkAt = now + randRange(2400, 5400);
      }
      if (inst.petPending) {
        inst.petPending = false;
        inst.petStartedAt = now;
        inst.petUntil = now + inst.petDurationMs;
      }
      if (inst.idleStartPending) {
        inst.idleStartPending = false;
        inst.idleStartedAt = now;
      }
      if (reduced) {
        if (inst.petAttrOn) {
          inst.petAttrOn = false;
          removeAttr(inst.svgEl, 'data-pet');
        }
        resetDomTransforms(inst);
        return;
      }

      const petting = now < inst.petUntil && inst.state !== 'offline' && inst.state !== 'error';
      if (petting && !inst.petAttrOn) {
        inst.petAttrOn = true;
        setAttr(inst.svgEl, 'data-pet', 'on');
      } else if (!petting && inst.petAttrOn) {
        inst.petAttrOn = false;
        removeAttr(inst.svgEl, 'data-pet');
        notifyStatus(inst);
      }

      const trackedOrbit = stepOrbits(inst, now);

      if (inst.hasCompanionMoon) {
        const lockMood = getAttr(inst.svgEl, 'data-moon-mood-lock');
        let nextMood = 'happy';
        if (lockMood) {
          nextMood = String(lockMood);
        } else {
          const exprId = String(getAttr(inst.svgEl, 'data-expression') || '');
          const moonRec = inst.orbits.find(function (o) {
            return o.id === 'moon';
          });
          if (
            inst.state === 'offline' ||
            exprId === 'sleep' ||
            inst.activeIdleMode === 'sleepy' ||
            inst.activeIdleMode === 'dream'
          ) {
            nextMood = 'cozy';
          } else if (exprId === 'earth/shield-aurora') {
            nextMood = 'blood';
          } else if (moonRec && moonRec.z < -0.58) {
            nextMood = 'blood';
          }
        }
        if (inst.moonMood !== nextMood) {
          inst.moonMood = nextMood;
          setAttr(inst.svgEl, 'data-moon-mood', nextMood);
        }
      }

      let targetGx = 0;
      let targetGy = 0;
      let leftSx = 1;
      let leftSy = 1;
      let rightSx = 1;
      let rightSy = 1;
      let suppressBlink = Boolean(inst.signatureMode);
      let idleOverridesGaze = false;
      let currentIdleMode = null;

      const peerGaze = inst.gazeTarget && gazeEnabled && inst.gaze ? computeInstanceTargetGaze(inst, rectCache) : null;

      const useFocusGaze =
        focusActive &&
        gazeEnabled &&
        inst.gaze &&
        inst.svgEl !== focus.excludeSvg &&
        (!pointerActive || focus.setAt >= pointer.lastMoveAt);

      if (inst.signatureMode) {
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(inst.svgEl, null);
        }
        if (peerGaze) {
          targetGx = peerGaze.x * 3.0;
          targetGy = peerGaze.y * 3.0;
        } else if (useFocusGaze) {
          const fg = computeFocusGaze(inst, rectCache);
          if (fg) {
            targetGx = fg.x * 3.0;
            targetGy = fg.y * 3.0;
          }
        } else if (pointerActive && gazeEnabled && inst.gaze) {
          const ptr = computePointerGaze(inst, rectCache);
          if (ptr) {
            targetGx = ptr.x * 3.0;
            targetGy = ptr.y * 3.0;
          }
        } else if (trackedOrbit) {
          const orbGaze = computeOrbitEyeGaze(inst, trackedOrbit);
          if (orbGaze) {
            targetGx = orbGaze.x;
            targetGy = orbGaze.y;
          }
        }
      } else {
        const cfg = STATE_MOTION_CONFIG[inst.state] || STATE_MOTION_CONFIG.idle;
        const idleMode = updateIdleMoment(inst, now);
        currentIdleMode = idleMode;
        const tSec = now * 0.001;

        const baseGaze = computeStateGaze(inst, cfg, now, tSec);
        targetGx = baseGaze.x;
        targetGy = baseGaze.y;

        if (idleMode === 'look') {
          idleOverridesGaze = true;
          const elapsed = Math.max(0, now - inst.idleStartedAt);
          const stage = Math.floor((elapsed % 3600) / 900);
          if (stage === 0) {
            targetGx = -2.6;
            targetGy = 0;
          } else if (stage === 1) {
            targetGx = 2.6;
            targetGy = 0;
          } else if (stage === 2) {
            targetGx = 2.0;
            targetGy = -1.8;
          } else {
            targetGx = 0;
            targetGy = 0;
          }
        } else if (idleMode === 'peek') {
          idleOverridesGaze = true;
          targetGx = 2.8;
          targetGy = -0.5;
        } else if (idleMode === 'dream') {
          idleOverridesGaze = true;
          targetGx = 2.2;
          targetGy = -2.5;
        } else if (idleMode === 'wink') {
          leftSx = 1.18;
          leftSy = 0.1;
          rightSx = 1.0;
          rightSy = 1.05;
          suppressBlink = true;
        } else if (idleMode === 'sleepy') {
          idleOverridesGaze = true;
          leftSx = 1.04;
          leftSy = 0.28;
          rightSx = 1.04;
          rightSy = 0.28;
          targetGy = 1.4;
          suppressBlink = true;
        } else if (idleMode === 'shy') {
          idleOverridesGaze = true;
          leftSx = 1.15;
          leftSy = 0.12;
          rightSx = 1.15;
          rightSy = 0.12;
          suppressBlink = true;
        } else if (idleMode === 'stretch') {
          leftSx = 1.18;
          leftSy = 0.16;
          rightSx = 1.18;
          rightSy = 0.16;
          suppressBlink = true;
        } else if (idleMode === 'spark') {
          idleOverridesGaze = true;
          leftSx = 1.12;
          leftSy = 1.12;
          rightSx = 1.12;
          rightSy = 1.12;
          targetGy = -1.8;
          suppressBlink = true;
        } else if (idleMode === 'hum') {
          leftSx = 1.05;
          leftSy = 0.74;
          rightSx = 1.05;
          rightSy = 0.74;
        }

        if (peerGaze && cfg.trackWeight > 0) {
          targetGx = peerGaze.x * 3.0;
          targetGy = peerGaze.y * 3.0;
        } else if (!idleOverridesGaze && useFocusGaze && cfg.trackWeight > 0) {
          const fg = computeFocusGaze(inst, rectCache);
          if (fg) {
            const focusWeight = Math.max(cfg.trackWeight, 0.85);
            targetGx = lerp(targetGx, fg.x * 3.0, focusWeight);
            targetGy = lerp(targetGy, fg.y * 3.0, focusWeight);
          }
        } else if (!idleOverridesGaze && pointerActive && gazeEnabled && inst.gaze && cfg.trackWeight > 0) {
          const ptr = computePointerGaze(inst, rectCache);
          if (ptr) {
            const ptrX = ptr.x * 3.0;
            const ptrY = ptr.y * 3.0;
            targetGx = lerp(targetGx, ptrX, cfg.trackWeight);
            targetGy = lerp(targetGy, ptrY, cfg.trackWeight);
          }
        } else if (!idleOverridesGaze && trackedOrbit) {
          const orbGaze = computeOrbitEyeGaze(inst, trackedOrbit);
          if (orbGaze) {
            targetGx = orbGaze.x;
            targetGy = orbGaze.y;
          }
        }
      }

      if (petting) {
        leftSx = Math.max(leftSx, 1.14);
        leftSy = Math.min(leftSy, 0.22);
        rightSx = Math.max(rightSx, 1.14);
        rightSy = Math.min(rightSy, 0.22);
        suppressBlink = true;
      }

      const gazeSmooth = clamp(dt * 11, 0.08, 1);
      inst.gx = lerp(inst.gx, targetGx, gazeSmooth);
      inst.gy = lerp(inst.gy, targetGy, gazeSmooth);

      const blinkSy = suppressBlink ? 1 : computeBlinkScale(inst, now);
      const blinkSx = blinkSy < 0.99 ? 1 + (1 - blinkSy) * 0.14 : 1;

      const poking = now < inst.pokeUntil;
      const startling = now < inst.startleUntil;
      const celebrating = now < inst.victoryUntil;
      let pokeBoost = 1;
      let mouthTarget = 1;
      if (poking) {
        const remain = clamp((inst.pokeUntil - now) / 440, 0, 1);
        pokeBoost = 1 + 0.18 * remain;
        mouthTarget = 1 + 0.16 * remain;
      } else if (startling) {
        const remain = clamp((inst.startleUntil - now) / 280, 0, 1);
        pokeBoost = 1 + 0.12 * remain;
        mouthTarget = 1 + 0.1 * remain;
      } else if (celebrating) {
        const remain = clamp((inst.victoryUntil - now) / 340, 0, 1);
        pokeBoost = 1 + 0.08 * remain;
        mouthTarget = 1 + 0.12 * remain;
      }

      const targetLeftSx = leftSx * blinkSx * (leftSy > 0.4 ? pokeBoost : 1);
      const targetLeftSy = leftSy * blinkSy * (leftSy > 0.4 ? pokeBoost : 1);
      const targetRightSx = rightSx * blinkSx * (rightSy > 0.4 ? pokeBoost : 1);
      const targetRightSy = rightSy * blinkSy * (rightSy > 0.4 ? pokeBoost : 1);

      const waking = now < inst.wakeUntil;
      const scaleSmooth = waking
        ? clamp(dt * 7.2, 0.08, 0.35)
        : blinkSy < 0.99 || poking
          ? 1
          : clamp(dt * 12, 0.15, 1);
      inst.eyeScaleLeft.sx = lerp(inst.eyeScaleLeft.sx, targetLeftSx, scaleSmooth);
      inst.eyeScaleLeft.sy = lerp(inst.eyeScaleLeft.sy, targetLeftSy, scaleSmooth);
      inst.eyeScaleRight.sx = lerp(inst.eyeScaleRight.sx, targetRightSx, scaleSmooth);
      inst.eyeScaleRight.sy = lerp(inst.eyeScaleRight.sy, targetRightSy, scaleSmooth);

      for (let i = 0; i < inst.eyes.length; i += 1) {
        const eye = inst.eyes[i];
        const range = eye.gazeRange;
        let egx = 0;
        let egy = 0;
        if (range > 0) {
          const scaleFactor = range / 3.0;
          egx = clamp(inst.gx * scaleFactor, -range, range);
          egy = clamp(inst.gy * scaleFactor, -range, range);
        }
        const pair = eye.isLeft ? inst.eyeScaleLeft : inst.eyeScaleRight;
        const sx = eye.blinkable ? clamp(pair.sx, 0.7, 1.35) : poking ? clamp(pokeBoost, 1, 1.18) : 1;
        const sy = eye.blinkable ? clamp(pair.sy, 0.08, 1.35) : poking ? clamp(pokeBoost, 1, 1.18) : 1;
        const isIdentity =
          Math.abs(egx) < 0.005 &&
          Math.abs(egy) < 0.005 &&
          Math.abs(sx - 1) < 0.005 &&
          Math.abs(sy - 1) < 0.005;
        if (isIdentity) {
          removeAttr(eye.el, 'transform');
        } else {
          setAttr(eye.el, 'transform', buildEyeTransform(eye.cx, eye.cy, egx, egy, sx, sy));
        }
      }

      inst.mouthScale = lerp(inst.mouthScale, mouthTarget, clamp(dt * 16, 0.25, 1));
      if (inst.mouthEl) {
        if (Math.abs(inst.mouthScale - 1) < 0.004) {
          inst.mouthScale = 1;
          removeAttr(inst.mouthEl, 'transform');
        } else {
          setAttr(inst.mouthEl, 'transform', buildMouthTransform(inst.mouthCy, clamp(inst.mouthScale, 0.85, 1.22)));
        }
      }

      stepSpring(inst, now, dt, currentIdleMode);
    }

    function step(nowMs) {
      if (destroyed) return;
      const now = finiteOr(nowMs, nowFallback());
      if (pointer.stampPending) {
        pointer.lastMoveAt = now;
        pointer.stampPending = false;
      }
      if (focus.pendingDurationMs > 0) {
        focus.setAt = now;
        focus.until = now + focus.pendingDurationMs;
        focus.pendingDurationMs = 0;
      }
      const dt = lastStepAt === null ? 0.016 : clamp((now - lastStepAt) * 0.001, 0, 0.05);
      lastStepAt = now;
      if (!enabled) return;
      const pointerActive = pointer.active && now - pointer.lastMoveAt <= 4500;
      const focusActive = focus.active && now <= focus.until;
      if (focus.active && !focusActive) {
        focus.active = false;
        focus.excludeSvg = null;
      }
      const reduced = isReducedMotion();
      const rectCache = new Map();
      const liveInstances = [];
      instances.forEach(function (inst) {
        if (inst.svgEl && inst.svgEl.isConnected === false) {
          instances.delete(inst.svgEl);
          return;
        }
        liveInstances.push(inst);
      });
      if (!reduced && gazeEnabled) {
        for (let i = 0; i < liveInstances.length; i += 1) {
          const inst = liveInstances[i];
          if (!inst.gaze) continue;
          const tgt = inst.gazeTarget;
          if (tgt) {
            if (tgt.kind === 'el') {
              measureCenter(inst.svgEl, rectCache);
              measureCenter(tgt.el, rectCache);
            } else if (tgt.kind === 'point') {
              measureCenter(inst.svgEl, rectCache);
            }
          } else if (focusActive || pointerActive) {
            measureCenter(inst.svgEl, rectCache);
          }
        }
      }
      for (let i = 0; i < liveInstances.length; i += 1) {
        stepInstance(liveInstances[i], now, dt, pointerActive, focusActive, reduced, rectCache);
      }
      if (instances.size === 0) {
        stopLoop();
      }
    }

    function setPointer(x, y) {
      if (!Number.isFinite(x) || !Number.isFinite(y)) return;
      pointer.active = true;
      pointer.x = x;
      pointer.y = y;
      pointer.stampPending = true;
    }

    function clearPointer() {
      pointer.active = false;
      pointer.stampPending = false;
      pointer.lastMoveAt = -Infinity;
    }

    function setFocusPoint(x, y, durationMs, excludeSvg) {
      if (!Number.isFinite(x) || !Number.isFinite(y)) return false;
      const dur = clamp(finiteOr(Number(durationMs), 2200), 200, 12000);
      focus.active = true;
      focus.x = x;
      focus.y = y;
      focus.excludeSvg = excludeSvg || null;
      if (lastStepAt !== null) {
        focus.setAt = lastStepAt;
        focus.until = lastStepAt + dur;
        focus.pendingDurationMs = 0;
      } else {
        focus.pendingDurationMs = dur;
        focus.until = Infinity;
      }
      return true;
    }

    function clearFocusPoint() {
      focus.active = false;
      focus.setAt = -Infinity;
      focus.until = -Infinity;
      focus.excludeSvg = null;
      focus.pendingDurationMs = 0;
    }

    function setGazeTarget(svgEl, target) {
      const inst = instances.get(svgEl);
      if (!inst) return false;
      if (!target) {
        inst.gazeTarget = null;
        return true;
      }
      if (target.el && target.el !== svgEl && typeof target.el.getBoundingClientRect === 'function') {
        inst.gazeTarget = { kind: 'el', el: target.el };
        return true;
      }
      if (Number.isFinite(target.x) && Number.isFinite(target.y)) {
        inst.gazeTarget = { kind: 'point', x: target.x, y: target.y };
        return true;
      }
      if (Number.isFinite(target.dx) && Number.isFinite(target.dy)) {
        inst.gazeTarget = {
          kind: 'dir',
          dx: clamp(target.dx, -1, 1),
          dy: clamp(target.dy, -1, 1),
        };
        return true;
      }
      inst.gazeTarget = null;
      return false;
    }

    function clearGazeTarget(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst) return false;
      inst.gazeTarget = null;
      return true;
    }

    function clearAllGazeTargets() {
      instances.forEach(function (inst) {
        inst.gazeTarget = null;
      });
    }

    function setState(svgEl, state) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      const prevState = inst.state;
      const prevExpr = inst.expression;
      const nextState = String(state || 'idle');
      inst.state = nextState;
      inst.expression = String(getAttr(svgEl, 'data-expression') || nextState);
      setAttr(svgEl, 'data-thyca-state', nextState);
      if (nextState !== 'idle' && inst.activeIdleMode !== null) {
        inst.activeIdleMode = null;
        applyIdleAttr(svgEl, null);
      }
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      if (prevState !== nextState) {
        applyTransitionBeat(inst, now, prevState, prevExpr, nextState, inst.expression, 'auto');
      }
      notifyStatus(inst);
    }

    function refreshExpression(svgEl, instOpts) {
      if (!svgEl || destroyed) return null;
      const inst = instances.get(svgEl);
      if (!inst) {
        return register(svgEl, instOpts);
      }
      const cfgOpts = instOpts || {};
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const prevState = inst.state;
      const prevExpr = inst.expression;
      const exprAttr = String(getAttr(svgEl, 'data-expression') || '');
      const signatureMode = cfgOpts.signatureMode === true || exprAttr.indexOf('/') !== -1;
      const existingState = getAttr(svgEl, 'data-thyca-state');
      const nextState = signatureMode
        ? 'idle'
        : String(cfgOpts.state || existingState || inst.state || 'idle');

      const existingByEl = new Map();
      for (let i = 0; i < inst.orbits.length; i += 1) {
        existingByEl.set(inst.orbits[i].el, inst.orbits[i]);
      }

      const parsed = queryInstanceNodes(svgEl, signatureMode);
      const mergedOrbits = parsed.orbits.map(function (rec) {
        if (existingByEl.has(rec.el)) {
          return existingByEl.get(rec.el);
        }
        rec.originAt = now;
        return rec;
      });

      inst.state = nextState;
      inst.expression = exprAttr || nextState;
      inst.signatureMode = signatureMode;
      if (!signatureMode) {
        inst.rareActive = false;
      }
      inst.autoIdle = signatureMode ? false : cfgOpts.autoIdle !== undefined ? Boolean(cfgOpts.autoIdle) : inst.autoIdle;
      if (cfgOpts.gaze !== undefined) {
        inst.gaze = Boolean(cfgOpts.gaze);
      }
      if (cfgOpts.container && cfgOpts.container.style) {
        inst.container = cfgOpts.container;
      }
      inst.orientationDeg = parsed.orientationDeg;
      inst.eyes = parsed.eyes;
      inst.mouthEl = parsed.mouthEl;
      inst.mouthCy = parsed.mouthCy;
      inst.backLayer = parsed.backLayer;
      inst.orbits = mergedOrbits;
      inst.hasCompanionMoon = parsed.hasCompanionMoon;

      setAttr(svgEl, 'data-motion', enabled ? 'on' : 'off');
      if (signatureMode) {
        removeAttr(svgEl, 'data-thyca-state');
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(svgEl, null);
        }
      } else {
        setAttr(svgEl, 'data-thyca-state', nextState);
        if (nextState !== 'idle' && inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(svgEl, null);
        }
        if (cfgOpts.idleMode && cfgOpts.idleMode !== 'auto') {
          setIdleMode(svgEl, cfgOpts.idleMode);
        }
      }

      applyTransitionBeat(
        inst,
        now,
        prevState,
        prevExpr,
        nextState,
        inst.expression,
        cfgOpts.transition || 'auto'
      );
      notifyStatus(inst);
      return inst;
    }

    function setIdleMode(svgEl, mode) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      if (inst.signatureMode) {
        inst.lockedIdleMode = null;
        inst.activeIdleMode = null;
        applyIdleAttr(svgEl, null);
        notifyStatus(inst);
        return;
      }
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      if (!mode || mode === 'auto') {
        inst.lockedIdleMode = null;
        inst.activeIdleMode = null;
        inst.nextIdleAt = now + randRange(6500, 12500);
        applyIdleAttr(svgEl, null);
        notifyStatus(inst);
        return;
      }
      const key = String(mode);
      if (IDLE_MODES.indexOf(key) === -1) return;
      inst.lockedIdleMode = key;
      inst.activeIdleMode = inst.state === 'idle' ? key : null;
      if (lastStepAt !== null) {
        inst.idleStartedAt = lastStepAt;
        inst.idleStartPending = false;
      } else {
        inst.idleStartedAt = 0;
        inst.idleStartPending = true;
      }
      applyIdleAttr(svgEl, inst.activeIdleMode);
      notifyStatus(inst);
    }

    function pet(svgEl, durationMs) {
      const inst = instances.get(svgEl);
      if (!inst || !enabled) return false;
      const dur = clamp(finiteOr(Number(durationMs), 1600), 400, 5000);
      inst.spring.vsy -= 1.25;
      inst.spring.vy += 3.6;
      inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 14;
      inst.petDurationMs = dur;
      if (lastStepAt !== null) {
        inst.petPending = false;
        inst.petStartedAt = lastStepAt;
        inst.petUntil = lastStepAt + dur;
      } else {
        inst.petPending = true;
      }
      inst.petAttrOn = true;
      setAttr(svgEl, 'data-pet', 'on');
      if (onPet) {
        onPet(svgEl, inst.planetId, dur);
      }
      notifyStatus(inst);
      return true;
    }

    function poke(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !enabled) return null;
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      if (now - inst.lastPokeAt <= 2400) {
        inst.pokeStreak += 1;
      } else {
        inst.pokeStreak = 1;
      }
      inst.lastPokeAt = now;
      const combo = inst.pokeStreak;
      const mood = combo >= 5 ? 'dizzy' : combo >= 3 ? 'teased' : 'happy';
      if (combo >= 5) {
        inst.pokeStreak = 0;
        inst.spring.vx += (Math.random() < 0.5 ? -1 : 1) * 32;
        inst.spring.vsy -= 4.2;
        inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 95;
      } else if (combo >= 3) {
        inst.spring.vsy -= 5.5;
        inst.spring.vy += 14;
        inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 72;
      } else {
        inst.spring.vsy -= 4.6;
        inst.spring.vy += 12;
        inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 55;
      }
      if (lastStepAt !== null) {
        inst.pokePending = false;
        inst.pokeStartedAt = lastStepAt;
        inst.pokeUntil = lastStepAt + 440;
        inst.nextBlinkAt = lastStepAt + randRange(2400, 5400);
      } else {
        inst.pokePending = true;
      }
      inst.blinkPhase = 'idle';
      inst.pendingDoubleBlink = false;
      if (onPokeCombo) {
        onPokeCombo(svgEl, inst.planetId, combo, mood);
      }
      notifyStatus(inst);
      return { combo: combo, mood: mood };
    }

    function setEnabled(flag) {
      enabled = Boolean(flag);
      instances.forEach(function (inst) {
        setAttr(inst.svgEl, 'data-motion', enabled ? 'on' : 'off');
        if (!enabled) {
          applyIdleAttr(inst.svgEl, null);
          if (inst.petAttrOn) {
            inst.petAttrOn = false;
            removeAttr(inst.svgEl, 'data-pet');
          }
          resetDomTransforms(inst);
        } else if (!inst.signatureMode && inst.state === 'idle' && inst.lockedIdleMode) {
          inst.activeIdleMode = inst.lockedIdleMode;
          applyIdleAttr(inst.svgEl, inst.activeIdleMode);
        }
        notifyStatus(inst);
      });
      if (enabled) {
        scheduleLoop();
      } else {
        stopLoop();
      }
    }

    function setGazeEnabled(flag) {
      gazeEnabled = Boolean(flag);
      instances.forEach(function (inst) {
        notifyStatus(inst);
      });
    }

    function findOrbitRecord(inst, idOrIndex) {
      if (!inst || !inst.orbits || inst.orbits.length === 0) return null;
      if (typeof idOrIndex === 'number') {
        return inst.orbits[idOrIndex] || null;
      }
      const key = String(idOrIndex);
      for (let i = 0; i < inst.orbits.length; i += 1) {
        if (inst.orbits[i].id === key) return inst.orbits[i];
      }
      const asNum = Number(key);
      if (Number.isInteger(asNum) && inst.orbits[asNum]) {
        return inst.orbits[asNum];
      }
      return null;
    }

    function getOrbits(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !inst.orbits) return [];
      return inst.orbits.map(function (o, idx) {
        const snap = cloneOrbitSpec(o);
        snap.index = idx;
        return snap;
      });
    }

    function setOrbitParams(svgEl, idOrIndex, partialSpec) {
      const inst = instances.get(svgEl);
      const o = findOrbitRecord(inst, idOrIndex);
      if (!o || !partialSpec || typeof partialSpec !== 'object') return null;
      const merged = cloneOrbitSpec(o);
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'radius') || Object.prototype.hasOwnProperty.call(partialSpec, 'rx')) {
        if (!Object.prototype.hasOwnProperty.call(partialSpec, 'ry')) {
          delete merged.ry;
        }
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'inclinationDeg') && !Object.prototype.hasOwnProperty.call(partialSpec, 'ry')) {
        delete merged.ry;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'ry') && !Object.prototype.hasOwnProperty.call(partialSpec, 'inclinationDeg')) {
        delete merged.inclinationDeg;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'phaseDeg') && !Object.prototype.hasOwnProperty.call(partialSpec, 'phase')) {
        delete merged.phase;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'phase') && !Object.prototype.hasOwnProperty.call(partialSpec, 'phaseDeg')) {
        delete merged.phaseDeg;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'speed') && !Object.prototype.hasOwnProperty.call(partialSpec, 'direction')) {
        delete merged.direction;
      }
      Object.assign(merged, partialSpec);
      const nextSpec = orbits.normalizeOrbitSpec(merged);
      if (!nextSpec.id) {
        nextSpec.id = o.id;
      }
      applyOrbitSpecToRecord(o, nextSpec);
      orbits.writeOrbitSpecToElement(o.el, nextSpec);
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const origin = Number.isFinite(o.originAt) ? o.originAt : inst.orbitOriginAt;
      const elapsed = enabled ? Math.max(0, (now - origin) * 0.001) : 0;
      applySingleOrbitSample(inst, o, elapsed);
      notifyStatus(inst);
      return cloneOrbitSpec(o);
    }

    function resetOrbits(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !inst.orbits) return [];
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const elapsed = enabled ? Math.max(0, (now - inst.orbitOriginAt) * 0.001) : 0;
      for (let i = 0; i < inst.orbits.length; i += 1) {
        const o = inst.orbits[i];
        applyOrbitSpecToRecord(o, o.initialSpec);
        orbits.writeOrbitSpecToElement(o.el, o.initialSpec);
        const origin = Number.isFinite(o.originAt) ? o.originAt : inst.orbitOriginAt;
        const elapsed = enabled ? Math.max(0, (now - origin) * 0.001) : 0;
        applySingleOrbitSample(inst, o, elapsed);
      }
      notifyStatus(inst);
      return getOrbits(svgEl);
    }

    function getInstanceState(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst) return null;
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      return {
        planetId: inst.planetId || null,
        state: inst.state,
        signatureMode: inst.signatureMode,
        activeIdleMode: inst.activeIdleMode,
        lockedIdleMode: inst.lockedIdleMode,
        blinkPhase: inst.blinkPhase,
        gx: inst.gx,
        gy: inst.gy,
        poking: Boolean(inst.pokePending) || now < inst.pokeUntil,
        petting: Boolean(inst.petPending) || now < inst.petUntil,
        pokeStreak: inst.pokeStreak,
        waking: now < inst.wakeUntil,
        startling: now < inst.startleUntil,
        celebrating: now < inst.victoryUntil,
        rareActive: Boolean(inst.rareActive),
        eyeScaleY: inst.eyeScaleLeft.sy,
        orbitOriginAt: inst.orbitOriginAt,
        enabled: enabled,
        gazeEnabled: gazeEnabled,
        hasGazeTarget: Boolean(inst.gazeTarget),
        moonMood: inst.moonMood || null,
        bodyPose: {
          tx: inst.bodyPose.tx,
          ty: inst.bodyPose.ty,
          rot: inst.bodyPose.rot,
          sx: inst.bodyPose.sx,
          sy: inst.bodyPose.sy,
        },
        orbits: inst.orbits.map(function (o) {
          return {
            id: o.id,
            inFront: o.inFront,
            px: o.px,
            py: o.py,
            z: o.z,
            scale: o.scale,
            parentId: o.parentId,
          };
        }),
        spring: {
          x: inst.spring.x,
          y: inst.spring.y,
          scaleY: inst.spring.scaleY,
          tilt: inst.spring.tilt,
        },
      };
    }

    function register(svgEl, instOpts) {
      if (!svgEl || destroyed) return null;
      if (instances.has(svgEl)) {
        unregister(svgEl);
      }
      const cfgOpts = instOpts || {};
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const exprAttr = String(getAttr(svgEl, 'data-expression') || '');
      const signatureMode = cfgOpts.signatureMode === true || exprAttr.indexOf('/') !== -1;
      const parsed = queryInstanceNodes(svgEl, signatureMode);
      const existingState = getAttr(svgEl, 'data-thyca-state');
      const state = String(cfgOpts.state || existingState || 'idle');
      const phaseOffset = Number.isFinite(cfgOpts.phaseOffset)
        ? cfgOpts.phaseOffset
        : ((seq * 0.73) % 4.4);
      seq += 1;

      const rawParent = cfgOpts.container || svgEl.parentElement || svgEl.parentNode || null;
      const container = rawParent && rawParent.style ? rawParent : null;

      if (svgEl.style && typeof svgEl.style.setProperty === 'function') {
        svgEl.style.setProperty('--solar-phase', '-' + fmt(phaseOffset) + 's');
      }
      setAttr(svgEl, 'data-motion', enabled ? 'on' : 'off');
      if (cfgOpts.state || (!signatureMode && !hasAttr(svgEl, 'data-thyca-state'))) {
        setAttr(svgEl, 'data-thyca-state', state);
      }
      if (signatureMode) {
        applyIdleAttr(svgEl, null);
      }

      const planetId = detectPlanetId(svgEl, cfgOpts.planetId);
      const blinkMult = getPersonality(planetId).blinkScale || 1;
      const inst = {
        svgEl: svgEl,
        planetId: planetId,
        container: container,
        state: state,
        expression: exprAttr || state,
        signatureMode: signatureMode,
        autoIdle: signatureMode ? false : Boolean(cfgOpts.autoIdle),
        gaze: cfgOpts.gaze !== undefined ? Boolean(cfgOpts.gaze) : true,
        gazeTarget: null,
        orientationDeg: parsed.orientationDeg,
        eyes: parsed.eyes,
        mouthEl: parsed.mouthEl,
        mouthCy: parsed.mouthCy,
        backLayer: parsed.backLayer,
        orbits: parsed.orbits,
        hasCompanionMoon: parsed.hasCompanionMoon,
        moonMood: null,
        orbitOriginAt: now,
        phaseOffset: phaseOffset,
        timersSeeded: lastStepAt !== null,
        idleStartPending: false,
        pokePending: false,
        petPending: false,
        petAttrOn: false,
        petStartedAt: 0,
        petUntil: 0,
        petDurationMs: 1600,
        pokeStreak: 0,
        lastPokeAt: -Infinity,
        nextBlinkAt: now + randRange(1200, 4600) * blinkMult,
        blinkPhase: 'idle',
        blinkPhaseStart: 0,
        pendingDoubleBlink: false,
        gx: 0,
        gy: 0,
        wanderTargetX: 0,
        wanderTargetY: 0,
        nextWanderAt: now + randRange(1200, 3200),
        groupTargetX: 0,
        groupTargetY: 0,
        nextGroupGlanceAt: now + randRange(900, 2200),
        lockedIdleMode: null,
        activeIdleMode: null,
        lastIdleMode: null,
        idleStartedAt: 0,
        idleEndsAt: 0,
        nextIdleAt: now + randRange(6500, 12500),
        rareActive: false,
        nextRareIdleAt: now + randRange(10000, 18000),
        pokeStartedAt: 0,
        pokeUntil: 0,
        wakeUntil: 0,
        startleUntil: 0,
        victoryUntil: 0,
        eyeScaleLeft: { sx: 1, sy: 1 },
        eyeScaleRight: { sx: 1, sy: 1 },
        mouthScale: 1,
        bodyPose: { tx: 0, ty: 0, rot: 0, sx: 1, sy: 1 },
        spring: {
          x: 0,
          y: 0,
          scaleY: 1,
          tilt: 0,
          vx: 0,
          vy: 0,
          vsy: 0,
          vtilt: 0,
        },
      };

      instances.set(svgEl, inst);
      if (!signatureMode && cfgOpts.idleMode && cfgOpts.idleMode !== 'auto') {
        setIdleMode(svgEl, cfgOpts.idleMode);
      }
      scheduleLoop();
      return inst;
    }

    function unregister(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      applyIdleAttr(svgEl, null);
      removeAttr(svgEl, 'data-motion');
      removeAttr(svgEl, 'data-pet');
      if (inst.hasCompanionMoon && !getAttr(svgEl, 'data-moon-mood-lock')) {
        removeAttr(svgEl, 'data-moon-mood');
      }
      resetDomTransforms(inst);
      instances.delete(svgEl);
      if (instances.size === 0) {
        stopLoop();
      }
    }

    function clear() {
      const keys = Array.from(instances.keys());
      for (let i = 0; i < keys.length; i += 1) {
        unregister(keys[i]);
      }
    }

    function destroy() {
      clear();
      stopLoop();
      clearPointer();
      clearFocusPoint();
      destroyed = true;
    }

    function setRareSignatureIdle(flag) {
      rareSignatureIdle = Boolean(flag);
    }

    function triggerRareIdle(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !onRareIdle || !inst.planetId || inst.rareActive) return false;
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      inst.rareActive = true;
      inst.nextRareIdleAt = now + 26000;
      onRareIdle(inst.svgEl, inst.planetId, rareIdleDurationMs);
      return true;
    }

    function clearRareIdle(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      inst.rareActive = false;
    }

    return {
      step: step,
      setPointer: setPointer,
      clearPointer: clearPointer,
      setFocusPoint: setFocusPoint,
      clearFocusPoint: clearFocusPoint,
      setGazeTarget: setGazeTarget,
      clearGazeTarget: clearGazeTarget,
      clearAllGazeTargets: clearAllGazeTargets,
      setState: setState,
      refreshExpression: refreshExpression,
      setIdleMode: setIdleMode,
      pet: pet,
      poke: poke,
      setEnabled: setEnabled,
      setGazeEnabled: setGazeEnabled,
      setRareSignatureIdle: setRareSignatureIdle,
      triggerRareIdle: triggerRareIdle,
      clearRareIdle: clearRareIdle,
      getOrbits: getOrbits,
      setOrbitParams: setOrbitParams,
      resetOrbits: resetOrbits,
      getInstanceState: getInstanceState,
      register: register,
      unregister: unregister,
      clear: clear,
      destroy: destroy,
    };
  }
  root.SolarAvatarMotion = {
    THYCA_STATES: THYCA_STATES,
    IDLE_MODES: IDLE_MODES,
    IDLE_CATALOG: IDLE_CATALOG,
    STATE_MOTION_CONFIG: STATE_MOTION_CONFIG,
    PLANET_PERSONALITIES: PLANET_PERSONALITIES,
    createController: createController,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

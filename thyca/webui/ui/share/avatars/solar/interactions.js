(function (root) {
  'use strict';
  const {
    PROJECTILE_SVGS,
    INTERACTION_CATALOG,
    INTERACTION_IDS,
    ICE_PLANETS,
    HOT_BODIES,
    MOON_PLANETS,
    MOONLESS_PLANETS,
    MOON_FLEX_CALLOUTS,
  } = root.SolarInteractionsCatalog;
  function removeNode(el) {
    if (!el) return;
    if (typeof el.remove === 'function') {
      el.remove();
    } else if (el.parentNode && typeof el.parentNode.removeChild === 'function') {
      el.parentNode.removeChild(el);
    }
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

  function isReducedMotion() {
    return (
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function createDirector(options) {
    const opts = options || {};
    const manualTimers = Boolean(opts.manualTimers);
    const onLog = typeof opts.onLog === 'function' ? opts.onLog : null;
    const explicitRingApi = opts.ringApi || null;
    const motionCtrl = opts.motionCtrl || null;
    const canParticipate = typeof opts.canParticipate === 'function' ? opts.canParticipate : null;
    let captionsEnabled = opts.captionsEnabled !== undefined ? Boolean(opts.captionsEnabled) : true;
    let autoRandom = false;
    let autoIntervalMs = opts.intervalMs || 5400;
    let destroyed = false;
    let lastEventId = null;
    let seq = 0;

    const participants = new Map();
    const activeLocks = new Map();
    const realTimers = new Set();
    const activeCallouts = new Set();
    let virtualNow = 0;
    let virtualQueue = [];
    let autoHandle = null;
    let stageEl = null;
    let calloutRafId = null;
    let viewportSyncBound = false;

    function schedule(fn, delayMs) {
      if (destroyed) return null;
      const d = Math.max(0, Number(delayMs) || 0);
      if (manualTimers) {
        const entry = { at: virtualNow + d, fn: fn, cancelled: false };
        virtualQueue.push(entry);
        virtualQueue.sort(function (a, b) {
          return a.at - b.at;
        });
        return entry;
      }
      const id = setTimeout(function () {
        realTimers.delete(id);
        if (!destroyed) fn();
      }, d);
      realTimers.add(id);
      return id;
    }

    function cancelTimer(handle) {
      if (!handle) return;
      if (manualTimers) {
        handle.cancelled = true;
      } else {
        clearTimeout(handle);
        realTimers.delete(handle);
      }
    }

    function advance(ms) {
      if (!manualTimers || destroyed) return;
      const targetTime = virtualNow + Math.max(0, Number(ms) || 0);
      while (virtualQueue.length > 0 && virtualQueue[0].at <= targetTime) {
        const next = virtualQueue.shift();
        if (next.cancelled) continue;
        virtualNow = next.at;
        next.fn();
      }
      virtualNow = targetTime;
    }

    function ensureStage() {
      if (typeof document === 'undefined' || !document.body) return null;
      if (stageEl && stageEl.isConnected) return stageEl;
      stageEl = document.createElement('div');
      stageEl.className = 'solar-fx-stage';
      stageEl.setAttribute('aria-hidden', 'true');
      document.body.appendChild(stageEl);
      return stageEl;
    }

    function getAnchorPoint(planetId) {
      const p = participants.get(planetId);
      if (!p) return null;
      const el = p.getMount ? p.getMount() : p.mountEl;
      if (!el || typeof el.getBoundingClientRect !== 'function') return null;
      const rect = el.getBoundingClientRect();
      if (!rect || (rect.width === 0 && rect.height === 0)) return null;
      return {
        x: rect.left + rect.width * 0.5,
        y: rect.top + rect.height * 0.5,
        top: rect.top,
        width: rect.width,
        height: rect.height,
      };
    }

    function getSvgEl(planetId) {
      const p = participants.get(planetId);
      if (!p) return null;
      return p.getSvg ? p.getSvg() : p.svgEl || null;
    }

    function resolveRingApi() {
      if (explicitRingApi) return explicitRingApi;
      if (typeof globalThis !== 'undefined' && globalThis.SolarRingSystem) {
        return globalThis.SolarRingSystem;
      }
      return null;
    }

    function isEligible(planetId, force) {
      if (!participants.has(planetId)) return false;
      if (force || !canParticipate) return true;
      return Boolean(canParticipate(planetId));
    }

    function hasMoonsVisible(planetId) {
      const svg = getSvgEl(planetId);
      if (!svg || typeof svg.getAttribute !== 'function') return true;
      return svg.getAttribute('data-moons') !== 'off';
    }

    function hasRingVisible(planetId) {
      const rApi = resolveRingApi();
      const svg = getSvgEl(planetId);
      if (rApi && svg && typeof rApi.readRingSpecFromSvg === 'function') {
        const spec = rApi.readRingSpecFromSvg(svg, planetId);
        if (spec && typeof spec.enabled === 'boolean') return spec.enabled;
      }
      return planetId === 'saturn' || planetId === 'uranus';
    }

    function acquireParticipant(planetId) {
      const p = participants.get(planetId);
      if (!p) return null;
      let lock = activeLocks.get(planetId);
      if (!lock) {
        lock = {
          count: 0,
          savedExpr: p.getExpression ? p.getExpression() : null,
          savedRingSpec: null,
          ringModified: false,
        };
        activeLocks.set(planetId, lock);
      }
      lock.count += 1;
      return lock;
    }

    function interruptParticipant(planetId) {
      const key = String(planetId || '');
      const lock = activeLocks.get(key);
      if (!lock) return false;
      activeLocks.delete(key);
      const svg = getSvgEl(key);
      if (svg) {
        removeAttr(svg, 'data-impact');
        removeAttr(svg, 'data-moon-mood-lock');
        removeAttr(svg, 'data-hidden-moons');
      }
      restoreTempRing(key, lock);
      return true;
    }

    function applyTempRing(planetId, ringSpec) {
      const rApi = resolveRingApi();
      const svg = getSvgEl(planetId);
      const lock = activeLocks.get(planetId);
      if (!rApi || !svg) return null;
      if (lock && !lock.ringModified) {
        lock.savedRingSpec = rApi.readRingSpecFromSvg(svg, planetId);
        lock.ringModified = true;
      }
      return rApi.applyRingToSvg(svg, ringSpec, planetId);
    }

    function restoreTempRing(planetId, lock) {
      if (!lock || !lock.ringModified || !lock.savedRingSpec) return;
      const rApi = resolveRingApi();
      const svg = getSvgEl(planetId);
      if (rApi && svg) {
        rApi.applyRingToSvg(svg, lock.savedRingSpec, planetId);
      }
      lock.ringModified = false;
      lock.savedRingSpec = null;
    }

    function releaseParticipant(planetId) {
      const p = participants.get(planetId);
      const lock = activeLocks.get(planetId);
      if (!lock) return;
      lock.count -= 1;
      if (lock.count <= 0) {
        activeLocks.delete(planetId);
        const svg = getSvgEl(planetId);
        if (svg) {
          removeAttr(svg, 'data-impact');
          removeAttr(svg, 'data-moon-mood-lock');
          removeAttr(svg, 'data-hidden-moons');
        }
        if (p && p.restoreExpression && lock.savedExpr !== null) {
          p.restoreExpression(lock.savedExpr);
        }
        restoreTempRing(planetId, lock);
      }
    }

    function setTempExpression(planetId, exprId) {
      if (!activeLocks.has(planetId)) return;
      const p = participants.get(planetId);
      if (!p || !exprId) return;
      if (typeof p.setExpression === 'function') {
        p.setExpression(exprId);
      }
    }

    function setImpact(planetId, impactName) {
      if (!activeLocks.has(planetId)) return;
      const svg = getSvgEl(planetId);
      if (!svg) return;
      if (impactName) {
        setAttr(svg, 'data-impact', impactName);
      } else {
        removeAttr(svg, 'data-impact');
      }
    }

    function setMoonLock(planetId, mood) {
      if (planetId !== 'earth' || !activeLocks.has('earth')) return;
      const svg = getSvgEl('earth');
      if (!svg) return;
      if (mood) {
        setAttr(svg, 'data-moon-mood-lock', mood);
        setAttr(svg, 'data-moon-mood', mood);
      } else {
        removeAttr(svg, 'data-moon-mood-lock');
      }
    }

    function setHiddenMoons(planetId, moonsStr) {
      const svg = getSvgEl(planetId);
      if (!svg) return;
      if (moonsStr) {
        setAttr(svg, 'data-hidden-moons', moonsStr);
      } else {
        removeAttr(svg, 'data-hidden-moons');
      }
    }

    function positionCallout(rec) {
      if (!rec || !rec.el || !rec.el.parentNode) return false;
      const pt = getAnchorPoint(rec.planetId);
      if (!pt) return false;
      const rawTop = pt.top + 8;
      const visibleAtTop = pt.top + pt.height > 20 && pt.top < 20;
      const finalTop = visibleAtTop ? Math.max(28, rawTop) : rawTop;
      rec.el.style.left = Math.round(pt.x) + 'px';
      rec.el.style.top = Math.round(finalTop) + 'px';
      return true;
    }

    function syncAllCallouts() {
      activeCallouts.forEach(function (rec) {
        if (!rec.el || !rec.el.parentNode) {
          activeCallouts.delete(rec);
          return;
        }
        positionCallout(rec);
      });
    }

    function onViewportMove() {
      if (destroyed || activeCallouts.size === 0) return;
      syncAllCallouts();
    }

    function bindViewportSync() {
      if (viewportSyncBound || typeof window === 'undefined' || typeof window.addEventListener !== 'function') return;
      viewportSyncBound = true;
      window.addEventListener('scroll', onViewportMove, { passive: true, capture: true });
      window.addEventListener('resize', onViewportMove, { passive: true });
    }

    function unbindViewportSync() {
      if (!viewportSyncBound || typeof window === 'undefined' || typeof window.removeEventListener !== 'function') return;
      viewportSyncBound = false;
      window.removeEventListener('scroll', onViewportMove, { capture: true });
      window.removeEventListener('resize', onViewportMove);
    }

    function stopCalloutLoop() {
      if (calloutRafId !== null && typeof cancelAnimationFrame === 'function') {
        cancelAnimationFrame(calloutRafId);
      }
      calloutRafId = null;
    }

    function scheduleCalloutLoop() {
      if (destroyed || activeCallouts.size === 0 || calloutRafId !== null) return;
      if (typeof requestAnimationFrame !== 'function') return;
      calloutRafId = requestAnimationFrame(function () {
        calloutRafId = null;
        if (destroyed || activeCallouts.size === 0) return;
        syncAllCallouts();
        if (activeCallouts.size > 0) {
          scheduleCalloutLoop();
        }
      });
    }

    function spawnCallout(planetId, text, tone, durationMs) {
      if (!captionsEnabled || !text || typeof document === 'undefined') return;
      const stage = ensureStage();
      const pt = getAnchorPoint(planetId);
      if (!stage || !pt) return;
      const bubble = document.createElement('div');
      bubble.className = 'solar-comic-callout';
      if (tone) bubble.setAttribute('data-tone', tone);
      bubble.textContent = text;
      stage.appendChild(bubble);
      const rec = { planetId: planetId, el: bubble };
      positionCallout(rec);
      activeCallouts.add(rec);
      bindViewportSync();
      scheduleCalloutLoop();
      schedule(function () {
        activeCallouts.delete(rec);
        if (bubble.parentNode) bubble.parentNode.removeChild(bubble);
        if (activeCallouts.size === 0) stopCalloutLoop();
      }, durationMs || 1500);
    }

    function spawnStationaryFx(planetId, svgKey, durationMs, driftY) {
      if (typeof document === 'undefined' || isReducedMotion()) return;
      const stage = ensureStage();
      const pt = getAnchorPoint(planetId);
      const markup = PROJECTILE_SVGS[svgKey];
      if (!stage || !pt || !markup) return;
      let lastPt = pt;
      const node = document.createElement('div');
      node.className = 'solar-fx-node';
      node.innerHTML = markup;
      node.style.transform =
        'translate(' + Math.round(lastPt.x) + 'px, ' + Math.round(lastPt.y) + 'px) translate(-50%, -50%) scale(0.75)';
      stage.appendChild(node);
      if (typeof requestAnimationFrame === 'function') {
        const start = performance.now();
        const dur = Math.max(180, durationMs || 650);
        const dy = Number(driftY) || 0;
        function tick(now) {
          if (destroyed || !node.parentNode) return;
          const livePt = getAnchorPoint(planetId);
          if (livePt) lastPt = livePt;
          const u = Math.min(1, (now - start) / dur);
          const sc = dy < 0 ? 0.85 + u * 0.35 : 0.75 + Math.sin(u * Math.PI) * 0.48;
          const alpha = u < 0.7 ? 1 : Math.max(0, 1 - (u - 0.7) / 0.3);
          node.style.opacity = String(alpha.toFixed(2));
          node.style.transform =
            'translate(' +
            Math.round(lastPt.x) +
            'px, ' +
            Math.round(lastPt.y + dy * u) +
            'px) translate(-50%, -50%) scale(' +
            sc.toFixed(2) +
            ')';
          if (u < 1) {
            requestAnimationFrame(tick);
          } else if (node.parentNode) {
            node.parentNode.removeChild(node);
          }
        }
        requestAnimationFrame(tick);
        schedule(function () {
          removeNode(node);
        }, dur + 120);
      } else {
        schedule(function () {
          removeNode(node);
        }, durationMs || 650);
      }
    }

    function launchProjectile(fromPlanet, toPlanet, svgKey, flightMs, launchOpts) {
      if (typeof document === 'undefined' || isReducedMotion()) return;
      const stage = ensureStage();
      const p0 = getAnchorPoint(fromPlanet);
      const p1 = getAnchorPoint(toPlanet);
      const markup = PROJECTILE_SVGS[svgKey];
      if (!stage || !p0 || !p1 || !markup) return;
      const cfg = launchOpts || {};
      const arcLift = cfg.arcLift !== undefined ? cfg.arcLift : -54;
      const spinSpeed = cfg.spinSpeed || 0;
      const alignDir = cfg.alignDir !== false;
      const offsetY = cfg.offsetY || 0;

      const node = document.createElement('div');
      node.className = 'solar-fx-node';
      node.innerHTML = markup;
      stage.appendChild(node);

      if (typeof requestAnimationFrame !== 'function') {
        schedule(function () {
          removeNode(node);
        }, flightMs);
        return;
      }

      let lastP0 = p0;
      let lastP1 = p1;
      const start = performance.now();
      const dur = Math.max(220, flightMs || 620);

      function tick(now) {
        if (destroyed || !node.parentNode) return;
        const liveP0 = getAnchorPoint(fromPlanet);
        const liveP1 = getAnchorPoint(toPlanet);
        if (liveP0) lastP0 = liveP0;
        if (liveP1) lastP1 = liveP1;
        const mx = (lastP0.x + lastP1.x) * 0.5;
        const my = Math.min(lastP0.y, lastP1.y) + arcLift + offsetY;
        const t = Math.min(1, (now - start) / dur);
        const inv = 1 - t;
        const x = inv * inv * lastP0.x + 2 * inv * t * mx + t * t * lastP1.x;
        const y = inv * inv * (lastP0.y + offsetY) + 2 * inv * t * my + t * t * lastP1.y;
        let deg = 0;
        if (spinSpeed) {
          deg = t * spinSpeed;
        } else if (alignDir) {
          const dx = 2 * inv * (mx - lastP0.x) + 2 * t * (lastP1.x - mx);
          const dy = 2 * inv * (my - (lastP0.y + offsetY)) + 2 * t * (lastP1.y - my);
          deg = (Math.atan2(dy, dx) * 180) / Math.PI;
        }
        const scale = 0.78 + Math.sin(t * Math.PI) * 0.28;
        node.style.transform =
          'translate(' +
          x.toFixed(1) +
          'px, ' +
          y.toFixed(1) +
          'px) translate(-50%, -50%) rotate(' +
          deg.toFixed(1) +
          'deg) scale(' +
          scale.toFixed(2) +
          ')';
        if (t < 1) {
          requestAnimationFrame(tick);
        } else if (node.parentNode) {
          node.parentNode.removeChild(node);
        }
      }
      requestAnimationFrame(tick);
    }

    function emitLog(summary) {
      if (onLog) onLog(summary);
    }

    function pickTarget(sourcePlanet, explicitTarget, force) {
      if (explicitTarget && explicitTarget !== sourcePlanet && isEligible(explicitTarget, force)) {
        return explicitTarget;
      }
      const candidates = Array.from(participants.keys()).filter(function (id) {
        return id !== sourcePlanet && isEligible(id, force);
      });
      if (candidates.length === 0) return null;
      return candidates[Math.floor(Math.random() * candidates.length)];
    }

    function focusTeamOn(planetId, durationMs) {
      if (!motionCtrl || typeof motionCtrl.setFocusPoint !== 'function') return;
      const pt = getAnchorPoint(planetId);
      const svg = getSvgEl(planetId);
      if (pt) {
        motionCtrl.setFocusPoint(pt.x, pt.y, durationMs || 2200, svg);
      }
    }

    function runSolarFlare(def, explicitTarget, force) {
      if (!isEligible('sun', force)) return null;
      const targets = explicitTarget && explicitTarget !== 'sun' && isEligible(explicitTarget, force)
        ? [explicitTarget]
        : Array.from(participants.keys()).filter(function (id) {
            return id !== 'sun' && isEligible(id, force);
          });
      if (targets.length === 0) return null;

      acquireParticipant('sun');
      setTempExpression('sun', 'sun/flare');
      focusTeamOn('sun', 2400);
      spawnCallout('sun', def.sourceCallout, 'sun', 1400);

      targets.forEach(function (tId, idx) {
        acquireParticipant(tId);
        const delay = 140 + idx * 75;
        schedule(function () {
          launchProjectile('sun', tId, 'solar-wave', 540, { arcLift: -28 });
        }, delay);
        schedule(function () {
          if (tId === 'earth') {
            setTempExpression('earth', 'earth/shield-aurora');
            setImpact('earth', 'shielded');
            setMoonLock('earth', 'blood');
            spawnCallout('earth', 'BẬT KHIÊN!', 'cool', 1600);
          } else if (tId === 'mars') {
            setTempExpression('mars', 'mars/hold-air');
            setImpact('mars', 'tremble');
            spawnCallout('mars', 'KHÍ QUYỂN ƠI!', 'hot', 1600);
          } else if (tId === 'mercury') {
            setTempExpression('mercury', 'mercury/baked-freeze');
            setImpact('mercury', 'hot');
            spawnCallout('mercury', 'NÓNG QUÁ!', 'hot', 1500);
            schedule(function () {
              setImpact('mercury', 'cooling');
              spawnStationaryFx('mercury', 'steam', 1100, -28);
            }, 1050);
          } else {
            setTempExpression(tId, 'hype');
            setImpact(tId, 'tremble');
          }
        }, delay + 520);
        schedule(function () {
          releaseParticipant(tId);
        }, def.durationMs);
      });

      schedule(function () {
        releaseParticipant('sun');
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'sun',
        targets: targets,
        text: '☀️ Sun tung Bão Mặt Trời quét qua ' + targets.length + ' hành tinh (Earth bật khiên, Mars mất khí quyển)!',
      };
      emitLog(summary);
      return summary;
    }

    function runJupiterCometThrow(def, explicitTarget, runOpts) {
      const cfg = runOpts || {};
      const force = Boolean(cfg.force);
      if (!isEligible('jupiter', force)) return null;
      const target = pickTarget('jupiter', explicitTarget, force);
      if (!target) return null;
      const earthDeflects =
        target === 'earth' &&
        (cfg.earthDeflect !== undefined ? Boolean(cfg.earthDeflect) : Math.random() < 0.45);
      const earthRebounds =
        earthDeflects &&
        (cfg.earthRebound !== undefined ? Boolean(cfg.earthRebound) : Math.random() < 0.35);

      acquireParticipant('jupiter');
      acquireParticipant(target);

      setTempExpression('jupiter', 'jupiter/slingshot');
      focusTeamOn('jupiter', 2600);
      spawnCallout('jupiter', def.sourceCallout, 'sun', 1100);

      schedule(function () {
        launchProjectile('jupiter', target, 'comet', 620, { arcLift: -68 });
        if (earthDeflects) {
          setTempExpression('earth', 'earth/shield-aurora');
          setMoonLock('earth', 'blood');
          spawnCallout('earth', 'ĐỠ KHIÊN!', 'cool', 1300);
        } else {
          setTempExpression(target, 'scared');
          setImpact(target, 'tremble');
          setMoonLock(target, 'panic');
          spawnCallout(target, 'Ơ KÌA?!', 'hot', 620);
        }
      }, 360);

      schedule(function () {
        if (earthDeflects) {
          setImpact('earth', 'shielded');
          spawnStationaryFx('earth', 'burst', 420, 0);
          if (earthRebounds) {
            spawnCallout('earth', 'PHẢN ĐÒN!! ⚡', 'cool', 1400);
            launchProjectile('earth', 'jupiter', 'comet', 580, { arcLift: -72 });
            focusTeamOn('jupiter', 2000);
          } else {
            spawnCallout('earth', 'CHẶN ĐƯỢC!', 'cool', 1500);
          }
        } else {
          setTempExpression(target, 'error');
          setImpact(target, 'hot');
          setMoonLock(target, 'panic');
          spawnStationaryFx(target, 'burst', 520, 0);
          spawnCallout(target, 'BÙM!!', 'hot', 1200);
        }
      }, 980);

      if (earthRebounds) {
        schedule(function () {
          setTempExpression('jupiter', 'jupiter/bruised');
          setImpact('jupiter', 'hot');
          spawnStationaryFx('jupiter', 'burst', 520, 0);
          spawnCallout('jupiter', 'ỐI! BẬT NGƯỢC!!', 'hot', 1500);
        }, 1560);
        schedule(function () {
          setImpact('jupiter', 'cooling');
          spawnStationaryFx('jupiter', 'steam', 1300, -34);
        }, 2600);
      }

      schedule(function () {
        if (!earthDeflects) {
          setTempExpression(target, 'confused');
          setImpact(target, 'cooling');
          spawnStationaryFx(target, 'steam', 1500, -34);
          spawnCallout(target, 'XÌ KHÓI...', 'hot', 1200);
        }
      }, 2250);

      schedule(function () {
        releaseParticipant('jupiter');
        releaseParticipant(target);
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'jupiter',
        targets: [target],
        deflected: earthDeflects,
        rebounded: earthRebounds,
        text: earthRebounds
          ? '⚡ Earth bật khiên cực quang PHẢN ĐÒN Sao Chổi bật ngược trúng thẳng Jupiter → bầm mắt dán băng cá nhân!'
          : earthDeflects
            ? '☄️ Jupiter ném Sao Chổi vào Earth — Earth bật khiên cực quang chặn gọn!'
            : '☄️ Jupiter ném Sao Chổi trúng ' + target + ' → BÙM! Hóa đỏ rực rồi nguội dần bốc khói!',
      };
      emitLog(summary);
      return summary;
    }

    function runSelfInteraction(def, force) {
      if (!isEligible(def.source, force)) return null;
      acquireParticipant(def.source);
      setTempExpression(def.source, def.sourceExpr);
      focusTeamOn(def.source, 2400);
      if (def.moonMood) {
        setMoonLock(def.source, def.moonMood);
      }
      spawnCallout(def.source, def.sourceCallout, def.tone, 1800);
      schedule(function () {
        releaseParticipant(def.source);
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: def.source,
        targets: [def.source],
        text: '🌙 ' + def.labelVi + ' (' + def.source + ')',
      };
      emitLog(summary);
      return summary;
    }

    function runStandardPair(def, explicitTarget, force) {
      if (!isEligible(def.source, force)) return null;
      const target = pickTarget(def.source, explicitTarget, force);
      if (!target) return null;

      acquireParticipant(def.source);
      acquireParticipant(target);

      setTempExpression(def.source, def.sourceExpr);
      focusTeamOn(def.source, 2200);
      spawnCallout(def.source, def.sourceCallout, def.tone, 1200);

      const count = def.projectileCount || 1;
      for (let i = 0; i < count; i += 1) {
        (function (idx) {
          schedule(function () {
            launchProjectile(def.source, target, def.projectile, 580, {
              arcLift: -48 - idx * 14,
              offsetY: (idx - (count - 1) * 0.5) * 10,
              spinSpeed: def.projectile === 'ice-crystal' ? 320 : 0,
            });
          }, 220 + idx * 140);
        })(i);
      }

      const isHeatOnIce = def.id === 'venus/sauna-wave' && ICE_PLANETS.indexOf(target) !== -1;
      const isIceOnHot = def.id === 'saturn/ice-shower' && HOT_BODIES.indexOf(target) !== -1;
      const thermalShock = isHeatOnIce || isIceOnHot;

      schedule(function () {
        if (isHeatOnIce) {
          setTempExpression(target, 'scared');
          setImpact(target, 'warm');
          spawnStationaryFx(target, 'steam', 1300, -30);
          spawnCallout(target, 'TAN BĂNG MẤT!!', 'hot', 1500);
        } else if (isIceOnHot) {
          setTempExpression(target, 'confused');
          setImpact(target, 'cooling');
          spawnStationaryFx(target, 'steam', 1300, -30);
          spawnCallout(target, 'XÈO XÈO!!', 'cool', 1500);
        } else {
          if (def.targetExpr) setTempExpression(target, def.targetExpr);
          if (def.targetImpact) setImpact(target, def.targetImpact);
          spawnCallout(target, def.targetCallout, def.tone, 1450);
        }
        if (def.returnProjectile) {
          launchProjectile(target, def.source, def.returnProjectile, 560, {
            arcLift: -44,
          });
        }
      }, 800);

      if (def.returnProjectile && (def.sourceReturnExpr || def.sourceReturnImpact)) {
        schedule(function () {
          if (def.sourceReturnExpr) setTempExpression(def.source, def.sourceReturnExpr);
          if (def.sourceReturnImpact) setImpact(def.source, def.sourceReturnImpact);
        }, 1360);
      }

      if (def.targetExprFollowup) {
        schedule(function () {
          setTempExpression(target, def.targetExprFollowup);
        }, 1650);
      }

      schedule(function () {
        releaseParticipant(def.source);
        releaseParticipant(target);
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: def.source,
        targets: [target],
        thermalShock: thermalShock,
        text: isHeatOnIce
          ? '💨 Nóng gặp Lạnh! Sóng nhiệt Venus thổi trúng hành tinh băng ' + target + ' → xì khói tan băng!'
          : isIceOnHot
            ? '💨 Lạnh gặp Nóng! Mưa băng Saturn rơi trúng ' + target + ' → xèo xèo bốc khói trắng!'
            : def.id === 'earth/satellite-ping'
              ? '📡 Trái Đất gửi PING! → ' + target + ' đáp PONG!'
              : '✨ ' + def.labelVi + ' → ' + target + ' (' + (def.targetCallout || '') + ')',
      };
      emitLog(summary);
      return summary;
    }

    function runMarsPhobosRing(def, explicitTarget, force) {
      if (!isEligible('mars', force)) return null;
      let rival = null;
      if (explicitTarget && explicitTarget !== 'mars' && isEligible(explicitTarget, force) && hasRingVisible(explicitTarget)) {
        rival = explicitTarget;
      } else {
        const ringed = Array.from(participants.keys()).filter(function (id) {
          return id !== 'mars' && isEligible(id, force) && hasRingVisible(id);
        });
        if (ringed.length > 0) {
          rival = ringed[Math.floor(Math.random() * ringed.length)];
        }
      }

      const spectators = Array.from(participants.keys()).filter(function (id) {
        return id !== 'mars' && isEligible(id, force);
      });

      acquireParticipant('mars');
      spectators.forEach(function (id) {
        acquireParticipant(id);
      });

      if (rival) {
        setTempExpression(rival, 'smug');
        spawnCallout(rival, 'NHẪN XỊN KHÔNG? ✨', 'cool', 1550);
      }
      setTempExpression('mars', 'alert');
      focusTeamOn('mars', 3200);
      spawnCallout('mars', def.sourceCallout, 'hot', 1500);

      schedule(function () {
        setTempExpression('mars', 'hype');
        setHiddenMoons('mars', 'phobos');
        spawnStationaryFx('mars', 'phobos-crack', 1100, -24);
        spawnCallout('mars', 'RẮC!! ROCHE LIMIT!', 'sun', 1200);
      }, 1600);

      if (spectators.length > 0) {
        schedule(function () {
          spectators.forEach(function (id) {
            if (id === 'earth') {
              setTempExpression('earth', 'scared');
              setMoonLock('earth', 'panic');
            } else if (id !== rival && id !== 'jupiter') {
              setTempExpression(id, 'scared');
            }
          });
        }, 1900);
      }

      schedule(function () {
        setTempExpression('mars', 'smug');
        const rApi = resolveRingApi();
        if (rApi) {
          const marsDebris = Object.assign({}, rApi.getDefaultRingSpec('mars'), { enabled: true });
          applyTempRing('mars', marsDebris);
        }
        setImpact('mars', 'ring-craft');
        spawnCallout('mars', 'NHẪN TỰ CHẾ! 😎', 'sun', 3800);
      }, 2850);

      if (spectators.length > 0) {
        schedule(function () {
          spectators.forEach(function (id) {
            if (id === rival || id === 'saturn' || id === 'uranus') {
              setTempExpression(id, 'confused');
            } else if (id === 'earth') {
              setTempExpression('earth', 'scared');
              setMoonLock('earth', 'panic');
            } else if (id === 'jupiter') {
              setTempExpression('jupiter', 'excited');
            } else if (id === 'sun') {
              setTempExpression('sun', 'confused');
            } else {
              setTempExpression(id, 'scared');
            }
          });
        }, 3100);
      }

      schedule(function () {
        setImpact('mars', 'ring-fade');
      }, 7400);

      schedule(function () {
        releaseParticipant('mars');
        spectators.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'mars',
        targets: spectators.length > 0 ? spectators : ['mars'],
        text: rival
          ? '🪨 Thấy ' + rival + ' khoe nhẫn, Mars ghen tị xé luôn Phobos ở giới hạn Roche để tự đeo nhẫn đá bụi — cả hệ trố mắt nhìn!'
          : '🪨 Mars xé Phobos ở giới hạn Roche để tự chế vành đai đá bụi!',
      };
      emitLog(summary);
      return summary;
    }

    function runMoonFlexOff(def, force) {
      const allIds = Array.from(participants.keys()).filter(function (id) {
        return isEligible(id, force);
      });
      if (allIds.length === 0) return null;
      const flexers = MOON_PLANETS.filter(function (id) {
        return isEligible(id, force) && (force || hasMoonsVisible(id));
      });
      const moonless = MOONLESS_PLANETS.filter(function (id) {
        return isEligible(id, force);
      });
      if (flexers.length === 0) return null;

      allIds.forEach(function (id) {
        acquireParticipant(id);
      });

      const lead = flexers.indexOf('jupiter') !== -1 ? 'jupiter' : flexers[0];
      const leadCallout = MOON_FLEX_CALLOUTS[lead] || def.sourceCallout;
      setTempExpression(lead, 'smug');
      focusTeamOn(lead, 2000);
      spawnCallout(lead, leadCallout, 'sun', 1700);

      schedule(function () {
        flexers.forEach(function (id) {
          if (id === lead) return;
          setTempExpression(id, id === 'earth' || id === 'pluto' ? 'excited' : 'smug');
        });
        const secondaryIds = [];
        if (flexers.indexOf('saturn') !== -1 && lead !== 'saturn') secondaryIds.push('saturn');
        if (flexers.indexOf('earth') !== -1 && lead !== 'earth') secondaryIds.push('earth');
        if (secondaryIds.length === 0) {
          const extra = flexers.find(function (id) {
            return id !== lead;
          });
          if (extra) secondaryIds.push(extra);
        }
        secondaryIds.forEach(function (id) {
          spawnCallout(id, MOON_FLEX_CALLOUTS[id] || def.sourceCallout, 'cool', 1600);
        });
      }, 450);

      schedule(function () {
        if (moonless.indexOf('mercury') !== -1) {
          setTempExpression('mercury', 'confused');
          spawnCallout('mercury', 'KHÔNG CÓ TRĂNG...', 'hot', 1800);
          focusTeamOn('mercury', 1600);
        }
        if (moonless.indexOf('venus') !== -1) {
          setTempExpression('venus', 'angry');
          spawnCallout('venus', 'AI CẦN ĐÂU!! 😤', 'hot', 1850);
        }
        if (allIds.indexOf('sun') !== -1) {
          setTempExpression('sun', 'confused');
        }
      }, 1450);

      schedule(function () {
        if (moonless.indexOf('venus') !== -1) {
          spawnStationaryFx('venus', 'steam', 1100, -28);
        }
        if (moonless.indexOf('mercury') !== -1) {
          setTempExpression('mercury', 'angry');
        }
      }, 3100);

      schedule(function () {
        allIds.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: lead,
        targets: moonless.length > 0 ? moonless : flexers,
        flexers: flexers,
        moonless: moonless,
        text: '🌙 Hội 7 hành tinh có mặt trăng đồng loạt khoe trăng — bộ đôi không mặt trăng Mercury & Venus dỗi xì khói!',
      };
      emitLog(summary);
      return summary;
    }

    function runTotalEclipse(def, force) {
      if (!isEligible('sun', force)) return null;
      const others = Array.from(participants.keys()).filter(function (id) {
        return id !== 'sun' && isEligible(id, force);
      });
      acquireParticipant('sun');
      others.forEach(function (id) {
        acquireParticipant(id);
      });

      focusTeamOn('sun', 3600);
      if (others.indexOf('earth') !== -1) {
        setTempExpression('earth', 'excited');
        setMoonLock('earth', 'blood');
        spawnCallout('earth', 'MẶT TRĂNG CHẮN RỒI! 🌑', 'cool', 1400);
      }

      schedule(function () {
        setTempExpression('sun', 'sun/diamond-eclipse');
        spawnCallout('sun', def.sourceCallout, 'sun', 2800);
        others.forEach(function (id) {
          setImpact(id, 'eclipse-dim');
          if (id === 'earth' || id === 'venus' || id === 'pluto' || id === 'neptune') {
            setTempExpression(id, 'love');
          } else {
            setTempExpression(id, 'excited');
          }
        });
        if (others.indexOf('pluto') !== -1) {
          spawnCallout('pluto', 'ĐẸP QUÁ ♥', 'love', 1800);
        }
        if (others.indexOf('saturn') !== -1) {
          spawnCallout('saturn', 'VÒNG KIM CƯƠNG! ✨', 'cool', 1800);
        }
      }, 650);

      schedule(function () {
        releaseParticipant('sun');
        others.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'sun',
        targets: others.length > 0 ? others : ['sun'],
        text: '🌑 Nhật Thực Toàn Hệ! Sun lóe Vòng Kim Cương, cả hệ tối dịu và mắt sáng rực cùng ngắm!',
      };
      emitLog(summary);
      return summary;
    }

    function runYawnChain(def, explicitTarget, runOpts) {
      const cfg = runOpts || {};
      const force = Boolean(cfg.force);
      const allIds = Array.from(participants.keys()).filter(function (id) {
        return isEligible(id, force);
      });
      if (allIds.length === 0) return null;
      const starter =
        cfg.starterPlanet && isEligible(cfg.starterPlanet, force)
          ? cfg.starterPlanet
          : isEligible('uranus', force)
            ? 'uranus'
            : allIds[0];
      const pool = allIds.filter(function (id) {
        return id !== starter;
      });
      const catchers = [];
      if (explicitTarget && explicitTarget !== starter && isEligible(explicitTarget, force)) {
        catchers.push(explicitTarget);
      }
      const rest = pool.filter(function (id) {
        return catchers.indexOf(id) === -1;
      });
      while (catchers.length < 2 && rest.length > 0) {
        const pickIdx = Math.floor(Math.random() * rest.length);
        catchers.push(rest.splice(pickIdx, 1)[0]);
      }
      const group = [starter].concat(catchers);
      group.forEach(function (id) {
        acquireParticipant(id);
      });

      setTempExpression(starter, 'sleep');
      setMoonLock(starter, 'cozy');
      focusTeamOn(starter, 1800);
      spawnCallout(starter, def.sourceCallout, 'cool', 1500);

      if (catchers.length > 0) {
        schedule(function () {
          catchers.forEach(function (id) {
            setTempExpression(id, 'sleep');
            setMoonLock(id, 'cozy');
            spawnCallout(id, 'NGÁP LÂY... 💤', 'cool', 1400);
          });
        }, 800);
      }

      schedule(function () {
        group.forEach(function (id) {
          setTempExpression(id, 'alert');
          setMoonLock(id, null);
        });
        spawnCallout(starter, 'ỦA TỈNH RỒI!!', 'sun', 1350);
      }, 2600);

      schedule(function () {
        group.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: starter,
        targets: catchers.length > 0 ? catchers : [starter],
        text:
          catchers.length > 0
            ? '🥱 ' + starter + ' ngáp dài làm ' + catchers.join(' & ') + ' ngáp lây ngủ gật rồi cả bọn giật mình tỉnh giấc!'
            : '🥱 ' + starter + ' ngáp dài rồi giật mình tỉnh giấc!',
      };
      emitLog(summary);
      return summary;
    }

    function triggerA2APingPong(fromId, toId, runOpts) {
      if (destroyed || !fromId || !toId || fromId === toId) return null;
      if (!participants.has(fromId) || !participants.has(toId)) return null;
      const cfg = runOpts || {};
      const isPong = Boolean(cfg.isPong);
      const flightMs = Math.max(260, Number(cfg.flightMs) || 640);
      const svgKey = isPong ? 'radio-pong' : 'radio-ping';
      const p1 = getAnchorPoint(toId);
      const toSvg = getSvgEl(toId);
      if (motionCtrl && typeof motionCtrl.setFocusPoint === 'function' && p1) {
        motionCtrl.setFocusPoint(p1.x, p1.y, flightMs + 500, toSvg);
      }
      launchProjectile(fromId, toId, svgKey, flightMs, {
        arcLift: cfg.arcLift !== undefined ? cfg.arcLift : -62,
        alignDir: true,
      });
      if (cfg.showCaption && captionsEnabled) {
        spawnCallout(fromId, isPong ? 'PONG!' : 'PING!', 'cool', 900);
      }
      schedule(function () {
        const targetSvg = getSvgEl(toId);
        if (targetSvg && !activeLocks.has(toId)) {
          setAttr(targetSvg, 'data-impact', 'shielded');
          schedule(function () {
            if (!activeLocks.has(toId)) {
              const cur = getSvgEl(toId);
              if (cur && cur.getAttribute && cur.getAttribute('data-impact') === 'shielded') {
                removeAttr(cur, 'data-impact');
              }
            }
          }, 420);
        }
      }, flightMs);
      const summary = {
        seq: ++seq,
        id: isPong ? 'a2a/pong' : 'a2a/ping',
        source: fromId,
        targets: [toId],
        text: (isPong ? '📡 PONG: ' : '📡 PING: ') + fromId + ' → ' + toId,
      };
      emitLog(summary);
      return summary;
    }

    function trigger(eventId, runOpts) {
      if (destroyed) return null;
      const def = INTERACTION_CATALOG[eventId];
      if (!def) return null;
      const cfg = runOpts || {};
      const force = Boolean(cfg.force);
      lastEventId = eventId;
      if (def.id === 'sun/solar-flare') {
        return runSolarFlare(def, cfg.targetPlanet, force);
      }
      if (def.id === 'jupiter/comet-throw') {
        return runJupiterCometThrow(def, cfg.targetPlanet, cfg);
      }
      if (def.id === 'mars/phobos-ring') {
        return runMarsPhobosRing(def, cfg.targetPlanet, force);
      }
      if (def.id === 'moons/flex-off') {
        return runMoonFlexOff(def, force);
      }
      if (def.id === 'sun/total-eclipse') {
        return runTotalEclipse(def, force);
      }
      if (def.id === 'idle/yawn-chain') {
        return runYawnChain(def, cfg.targetPlanet, cfg);
      }
      if (def.targetMode === 'self') {
        return runSelfInteraction(def, force);
      }
      return runStandardPair(def, cfg.targetPlanet, force);
    }

    function triggerRandom() {
      if (destroyed || participants.size === 0) return null;
      const eligibleIds = Array.from(participants.keys()).filter(function (id) {
        return isEligible(id, false);
      });
      if (eligibleIds.length === 0) return null;
      const eligible = INTERACTION_IDS.filter(function (id) {
        const def = INTERACTION_CATALOG[id];
        if (def.id === 'moons/flex-off') {
          return MOON_PLANETS.some(function (m) {
            return isEligible(m, false) && hasMoonsVisible(m);
          });
        }
        if (def.id === 'idle/yawn-chain') {
          return eligibleIds.length >= 1;
        }
        if (!isEligible(def.source, false)) return false;
        if (def.targetMode !== 'self' && eligibleIds.length < 2) return false;
        return true;
      });
      if (eligible.length === 0) return null;
      const pool =
        eligible.length > 1
          ? eligible.filter(function (id) {
              return id !== lastEventId;
            })
          : eligible;
      let totalW = 0;
      for (let i = 0; i < pool.length; i += 1) {
        totalW += INTERACTION_CATALOG[pool[i]].weight || 1;
      }
      let r = Math.random() * totalW;
      let picked = pool[0];
      for (let i = 0; i < pool.length; i += 1) {
        r -= INTERACTION_CATALOG[pool[i]].weight || 1;
        if (r <= 0) {
          picked = pool[i];
          break;
        }
      }
      return trigger(picked);
    }

    function scheduleNextAuto() {
      if (autoHandle) {
        cancelTimer(autoHandle);
        autoHandle = null;
      }
      if (!autoRandom || destroyed) return;
      const jitter = Math.round(autoIntervalMs * (0.82 + Math.random() * 0.42));
      autoHandle = schedule(function () {
        autoHandle = null;
        if (!autoRandom || destroyed) return;
        const hidden = typeof document !== 'undefined' && document.hidden;
        if (!hidden && !isReducedMotion()) {
          triggerRandom();
        }
        scheduleNextAuto();
      }, jitter);
    }

    function setAutoRandom(flag, intervalMs) {
      autoRandom = Boolean(flag);
      if (Number.isFinite(intervalMs) && intervalMs >= 1800) {
        autoIntervalMs = intervalMs;
      }
      scheduleNextAuto();
    }

    function setCaptionsEnabled(flag) {
      captionsEnabled = Boolean(flag);
    }

    function registerAvatar(planetId, hooks) {
      if (!planetId || !hooks) return;
      participants.set(String(planetId), hooks);
    }

    function unregisterAvatar(planetId) {
      participants.delete(String(planetId));
      activeLocks.delete(String(planetId));
    }

    function getState() {
      return {
        autoRandom: autoRandom,
        captionsEnabled: captionsEnabled,
        registeredCount: participants.size,
        activeCount: activeLocks.size,
        lastEventId: lastEventId,
      };
    }

    function stopAll() {
      stopCalloutLoop();
      unbindViewportSync();
      activeCallouts.clear();
      realTimers.forEach(function (id) {
        clearTimeout(id);
      });
      realTimers.clear();
      virtualQueue = [];
      activeLocks.forEach(function (lock, planetId) {
        const svg = getSvgEl(planetId);
        if (svg) {
          removeAttr(svg, 'data-impact');
          removeAttr(svg, 'data-moon-mood-lock');
          removeAttr(svg, 'data-hidden-moons');
        }
        restoreTempRing(planetId, lock);
        const p = participants.get(planetId);
        if (p && typeof p.restoreExpression === 'function') p.restoreExpression();
      });
      activeLocks.clear();
      if (stageEl) stageEl.innerHTML = '';
      if (motionCtrl && typeof motionCtrl.clearFocusPoint === 'function') {
        motionCtrl.clearFocusPoint();
      }
    }

    function destroy() {
      destroyed = true;
      autoRandom = false;
      stopCalloutLoop();
      unbindViewportSync();
      activeCallouts.clear();
      if (autoHandle) cancelTimer(autoHandle);
      autoHandle = null;
      realTimers.forEach(function (id) {
        clearTimeout(id);
      });
      realTimers.clear();
      virtualQueue = [];
      activeLocks.forEach(function (lock, planetId) {
        const svg = getSvgEl(planetId);
        if (svg) {
          removeAttr(svg, 'data-impact');
          removeAttr(svg, 'data-moon-mood-lock');
          removeAttr(svg, 'data-hidden-moons');
        }
        restoreTempRing(planetId, lock);
      });
      activeLocks.clear();
      participants.clear();
      if (stageEl) {
        removeNode(stageEl);
      }
      stageEl = null;
      if (motionCtrl && typeof motionCtrl.clearFocusPoint === 'function') {
        motionCtrl.clearFocusPoint();
      }
    }

    return {
      registerAvatar: registerAvatar,
      unregisterAvatar: unregisterAvatar,
      interruptParticipant: interruptParticipant,
      stopAll: stopAll,
      triggerA2APingPong: triggerA2APingPong,
      trigger: trigger,
      triggerRandom: triggerRandom,
      setAutoRandom: setAutoRandom,
      setCaptionsEnabled: setCaptionsEnabled,
      advance: advance,
      getState: getState,
      destroy: destroy,
    };
  }
  root.SolarInteractions = {
    INTERACTION_CATALOG: INTERACTION_CATALOG,
    INTERACTION_IDS: INTERACTION_IDS,
    PROJECTILE_SVGS: PROJECTILE_SVGS,
    createDirector: createDirector,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

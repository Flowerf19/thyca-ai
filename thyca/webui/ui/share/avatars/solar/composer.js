(function (root) {
  'use strict';
  const shared = root.SolarSharedExpressions;
  const orbits = root.SolarOrbitSystem;

  const SVG_NS = 'http://www.w3.org/2000/svg';

  const PLANET_FACE_CONFIG = {
    sun: { scale: 0.86, badgeAnchor: [156, 26, 0.88] },
    mercury: { scale: 1.0, badgeAnchor: [144, 34, 0.96] },
    venus: { scale: 1.0, badgeAnchor: [152, 28, 0.9] },
    earth: { scale: 0.96, badgeAnchor: [154, 42, 1.0] },
    mars: { scale: 1.0, badgeAnchor: [144, 34, 0.96] },
    jupiter: { scale: 1.0, badgeAnchor: [143, 34, 0.96] },
    saturn: { scale: 1.0, badgeAnchor: [148, 34, 0.96] },
    uranus: { scale: 0.8, badgeAnchor: [36, 46, 0.96] },
    neptune: { scale: 1.0, badgeAnchor: [143, 34, 0.96] },
    pluto: { scale: 1.0, badgeAnchor: [154, 40, 1.0] },
  };

  function getPackMap(extraPacks) {
    const packs = {};
    if (root && root.SolarPlanetPacks) {
      Object.assign(packs, root.SolarPlanetPacks);
    }
    if (root && root.SolarCharacterExpressions && root.SolarCharacterExpressions.CHARACTER_EXPRESSIONS) {
      Object.assign(packs, root.SolarCharacterExpressions.CHARACTER_EXPRESSIONS);
    }
    if (extraPacks) {
      Object.assign(packs, extraPacks);
    }
    return packs;
  }

  function resolveExpressionId(nameOrState, planetId, extraPacks) {
    if (nameOrState === '' || nameOrState === null || nameOrState === undefined || nameOrState === 'none') {
      return 'none';
    }
    const key = String(nameOrState);
    if (Object.prototype.hasOwnProperty.call(shared.SHARED_EXPRESSIONS, key)) {
      return key;
    }
    if (Object.prototype.hasOwnProperty.call(shared.THYCA_STATE_MAP, key)) {
      return shared.THYCA_STATE_MAP[key];
    }
    const packs = getPackMap(extraPacks);
    if (key.includes('/')) {
      const owner = key.split('/')[0];
      if (planetId && owner !== planetId) {
        throw new Error('Expression ' + key + ' belongs to planet ' + owner + ', not ' + planetId);
      }
      const pack = packs[owner];
      if (pack && pack.expressions && Object.prototype.hasOwnProperty.call(pack.expressions, key)) {
        return key;
      }
    }
    if (planetId && packs[planetId] && packs[planetId].expressions) {
      const localId = planetId + '/' + key;
      if (Object.prototype.hasOwnProperty.call(packs[planetId].expressions, localId)) {
        return localId;
      }
      if (key === 'primary' && packs[planetId].primary) {
        return packs[planetId].primary;
      }
      if (key === 'alt') {
        if (packs[planetId].alt) {
          return packs[planetId].alt;
        }
        const altKey = Object.keys(packs[planetId].expressions).find(function (k) {
          return k !== packs[planetId].primary;
        });
        if (altKey) {
          return altKey;
        }
      }
    }
    throw new Error('Unknown expression or Thyca state: ' + key);
  }

  function getExpressionDef(planetId, expressionId, extraPacks) {
    if (!Object.prototype.hasOwnProperty.call(PLANET_FACE_CONFIG, planetId)) {
      throw new Error('Unknown planet ID: ' + String(planetId));
    }
    const resolvedId = resolveExpressionId(expressionId, planetId, extraPacks);
    if (resolvedId === 'none') {
      return { resolvedId: 'none', expr: null };
    }
    if (Object.prototype.hasOwnProperty.call(shared.SHARED_EXPRESSIONS, resolvedId)) {
      return { resolvedId: resolvedId, expr: shared.SHARED_EXPRESSIONS[resolvedId] };
    }
    const packs = getPackMap(extraPacks);
    const expr = packs[planetId].expressions[resolvedId];
    return { resolvedId: resolvedId, expr: expr };
  }

  function composeExpressionLayers(planetId, expressionId, slotMeta, extraPacks) {
    const def = getExpressionDef(planetId, expressionId, extraPacks);
    if (def.resolvedId === 'none') {
      return { resolvedId: 'none', backXml: '', surfaceXml: '', faceXml: '' };
    }
    const expr = def.expr;
    const cfg = PLANET_FACE_CONFIG[planetId];
    const centerParts = String((slotMeta && slotMeta.center) || '100,90')
      .split(',')
      .map(Number);
    const cx = centerParts[0];
    const cy = centerParts[1];
    const rot = Number((slotMeta && slotMeta.orientation) || 0);
    const parts = ['translate(' + cx + ', ' + cy + ')'];
    if (rot) {
      parts.push('rotate(' + rot + ')');
    }
    if (cfg.scale !== 1) {
      parts.push('scale(' + cfg.scale + ')');
    }

    const compiledOrbits =
      orbits && Array.isArray(expr.orbits) && expr.orbits.length > 0
        ? orbits.compileOrbitActors(expr.orbits, planetId)
        : { backXml: '', frontXml: '', count: 0 };

    const rawBack = (expr.backMarkup || '') + compiledOrbits.backXml;
    const backXml = rawBack
      ? '<g class="expr-back" data-expression="' + def.resolvedId + '">' + rawBack + '</g>'
      : '';
    const surfaceXml = expr.surfaceMarkup
      ? '<g class="expr-surface" data-expression="' + def.resolvedId + '">' + expr.surfaceMarkup + '</g>'
      : '';

    let faceXml =
      '<g class="face-core" data-expression="' +
      def.resolvedId +
      '" transform="' +
      parts.join(' ') +
      '">' +
      expr.coreMarkup +
      '</g>';

    const rawOverlay = (expr.overlayMarkup || '') + compiledOrbits.frontXml;
    if (rawOverlay || compiledOrbits.count > 0) {
      faceXml += '<g class="expr-overlay" data-expression="' + def.resolvedId + '">' + rawOverlay + '</g>';
    }

    if (expr.badgeMarkup) {
      const bx = cfg.badgeAnchor[0];
      const by = cfg.badgeAnchor[1];
      const bs = cfg.badgeAnchor[2];
      const badgeParts = ['translate(' + bx + ', ' + by + ')'];
      if (bs !== 1) {
        badgeParts.push('scale(' + bs + ')');
      }
      faceXml +=
        '<g class="face-badge" data-expression="' +
        def.resolvedId +
        '" transform="' +
        badgeParts.join(' ') +
        '">' +
        expr.badgeMarkup +
        '</g>';
    }

    return {
      resolvedId: def.resolvedId,
      backXml: backXml,
      surfaceXml: surfaceXml,
      faceXml: faceXml,
    };
  }

  function composeFaceMarkup(planetId, expressionId, slotMeta, extraPacks) {
    return composeExpressionLayers(planetId, expressionId, slotMeta, extraPacks).faceXml;
  }

  function replaceOrAppendSvgMarkup(doc, parentEl, xmlMarkup, replace) {
    if (!parentEl) return;
    if (replace) {
      parentEl.textContent = '';
    }
    if (!xmlMarkup) return;
    if (typeof DOMParser !== 'undefined') {
      const parsed = new DOMParser().parseFromString(
        '<svg xmlns="' + SVG_NS + '">' + xmlMarkup + '</svg>',
        'image/svg+xml'
      );
      if (parsed.getElementsByTagName('parsererror').length > 0) {
        throw new Error('Failed to parse SVG markup fragment');
      }
      Array.prototype.slice.call(parsed.documentElement.childNodes).forEach(function (child) {
        parentEl.appendChild(doc.importNode(child, true));
      });
      return;
    }
    const holder = doc.createElementNS(SVG_NS, 'g');
    holder.innerHTML = xmlMarkup;
    while (holder.firstChild) {
      parentEl.appendChild(holder.firstChild);
    }
  }

  function collectAllElements(rootEl) {
    if (!rootEl) return [];
    if (typeof rootEl.querySelectorAll === 'function') {
      const list = Array.prototype.slice.call(rootEl.querySelectorAll('*'));
      if (list.length > 0) return list;
    }
    const out = [];
    function walk(node) {
      if (!node) return;
      const kids = node.children || node.childNodes;
      if (!kids) return;
      for (let i = 0; i < kids.length; i += 1) {
        const child = kids[i];
        if (child && typeof child.getAttribute === 'function') {
          out.push(child);
          walk(child);
        }
      }
    }
    walk(rootEl);
    return out;
  }

  function scopeSvgIds(svgEl, uid) {
    if (!svgEl || uid === undefined || uid === null) return {};
    const suffix = '-u' + String(uid);
    const idMap = {};
    const defTags = ['clipPath', 'radialGradient', 'linearGradient'];
    for (let t = 0; t < defTags.length; t += 1) {
      const nodes =
        typeof svgEl.querySelectorAll === 'function'
          ? Array.prototype.slice.call(svgEl.querySelectorAll(defTags[t]))
          : [];
      for (let i = 0; i < nodes.length; i += 1) {
        const el = nodes[i];
        if (!el || typeof el.getAttribute !== 'function' || typeof el.setAttribute !== 'function') continue;
        const oldId = el.getAttribute('id') || el.id || null;
        if (!oldId) continue;
        const newId = oldId + suffix;
        idMap[oldId] = newId;
        el.setAttribute('id', newId);
      }
    }
    if (Object.keys(idMap).length === 0) return idMap;
    const allNodes = collectAllElements(svgEl);
    const refAttrs = ['clip-path', 'fill', 'stroke'];
    for (let i = 0; i < allNodes.length; i += 1) {
      const el = allNodes[i];
      if (!el || typeof el.getAttribute !== 'function' || typeof el.setAttribute !== 'function') continue;
      for (let a = 0; a < refAttrs.length; a += 1) {
        const attrName = refAttrs[a];
        const val = el.getAttribute(attrName);
        if (!val || val.indexOf('url(#') === -1) continue;
        const updated = val.replace(/url\(#([^)]+)\)/g, function (m, refId) {
          return Object.prototype.hasOwnProperty.call(idMap, refId) ? 'url(#' + idMap[refId] + ')' : m;
        });
        if (updated !== val) {
          el.setAttribute(attrName, updated);
        }
      }
    }
    return idMap;
  }

  function applyExpressionToSvg(svgEl, planetId, expressionId, extraPacks) {
    const slot = svgEl.querySelector('#face-slot');
    if (!slot) {
      throw new Error('SVG missing #face-slot for planet: ' + String(planetId));
    }
    svgEl.querySelectorAll('#layer-ring-back .expr-back, #layer-ring-back .orbit-actor:not(.permanent-moon):not(.earth-companion-moon), #layer-surface .expr-surface').forEach(function (el) {
      el.remove();
    });
    const layers = composeExpressionLayers(
      planetId,
      expressionId,
      {
        center: slot.getAttribute('data-center'),
        orientation: slot.getAttribute('data-orientation'),
      },
      extraPacks
    );
    const doc = svgEl.ownerDocument || (typeof document !== 'undefined' ? document : null);
    replaceOrAppendSvgMarkup(doc, svgEl.querySelector('#layer-ring-back'), layers.backXml, false);
    replaceOrAppendSvgMarkup(doc, svgEl.querySelector('#layer-surface'), layers.surfaceXml, false);
    replaceOrAppendSvgMarkup(doc, slot, layers.faceXml, true);
    svgEl.setAttribute('data-expression', layers.resolvedId);
    svgEl.setAttribute('data-planet', planetId);
    const rawKey = String(expressionId);
    if (Object.prototype.hasOwnProperty.call(shared.THYCA_STATE_MAP, rawKey)) {
      svgEl.setAttribute('data-thyca-state', rawKey);
    } else if (Object.prototype.hasOwnProperty.call(shared.SHARED_EXPRESSIONS, layers.resolvedId)) {
      const mappedState = shared.SHARED_EXPRESSIONS[layers.resolvedId].thycaStates[0];
      if (mappedState) {
        svgEl.setAttribute('data-thyca-state', mappedState);
      } else {
        svgEl.removeAttribute('data-thyca-state');
      }
    } else {
      svgEl.removeAttribute('data-thyca-state');
    }
    return layers.resolvedId;
  }

  function extractAttr(attrText, attrName) {
    const match = attrText.match(new RegExp(attrName + '="([^"]*)"'));
    return match ? match[1] : null;
  }

  function appendInsideGroupById(svgText, groupId, innerXml) {
    if (!innerXml) return svgText;
    const startRe = new RegExp('<g\\b[^>]*\\bid="' + groupId + '"[^>]*>');
    const startMatch = startRe.exec(svgText);
    if (!startMatch) {
      throw new Error('Missing <g id="' + groupId + '">');
    }
    const openEnd = startMatch.index + startMatch[0].length;
    if (startMatch[0].endsWith('/>')) {
      return (
        svgText.slice(0, openEnd - 2) +
        '>' +
        innerXml +
        '</g>' +
        svgText.slice(openEnd)
      );
    }
    const tagRe = /<\/?g\b[^>]*>/g;
    tagRe.lastIndex = openEnd;
    let depth = 1;
    let m;
    while ((m = tagRe.exec(svgText)) !== null) {
      const token = m[0];
      if (token.startsWith('</g')) {
        depth -= 1;
        if (depth === 0) {
          return svgText.slice(0, m.index) + innerXml + svgText.slice(m.index);
        }
      } else if (!token.endsWith('/>')) {
        depth += 1;
      }
    }
    throw new Error('Unbalanced <g> tags inside id="' + groupId + '"');
  }

  function composeSvgString(planetId, baseSvgText, expressionId, extraPacks) {
    const slotRe = /<g\b([^>]*\bid="face-slot"[^>]*)><\/g>/;
    const match = baseSvgText.match(slotRe);
    if (!match) {
      throw new Error('Empty <g id="face-slot"></g> not found for planet: ' + String(planetId));
    }
    const attrs = match[1];
    const layers = composeExpressionLayers(
      planetId,
      expressionId,
      {
        center: extractAttr(attrs, 'data-center'),
        orientation: extractAttr(attrs, 'data-orientation'),
      },
      extraPacks
    );
    let out = baseSvgText.replace(slotRe, '<g' + attrs + '>' + layers.faceXml + '</g>');
    out = appendInsideGroupById(out, 'layer-ring-back', layers.backXml);
    out = appendInsideGroupById(out, 'layer-surface', layers.surfaceXml);
    return out;
  }
  root.SolarAvatarComposer = {
    PLANET_FACE_CONFIG: PLANET_FACE_CONFIG,
    resolveExpressionId: resolveExpressionId,
    getExpressionDef: getExpressionDef,
    composeExpressionLayers: composeExpressionLayers,
    composeFaceMarkup: composeFaceMarkup,
    scopeSvgIds: scopeSvgIds,
    applyExpressionToSvg: applyExpressionToSvg,
    composeSvgString: composeSvgString,
  };
})(typeof globalThis !== 'undefined' ? globalThis : window);

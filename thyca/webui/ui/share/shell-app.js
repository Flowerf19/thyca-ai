'use strict';

function selectBot(id) {
  if (window.ThycaRouter) return ThycaRouter.dispatch('selectBot', id);
  return false;
}
function loadConversation(id, botId) {
  if (window.ThycaRouter) return ThycaRouter.dispatch('loadConversation', id, botId);
  return false;
}

function setupLocked() {
  const router = window.ThycaRouter;
  return typeof router?.setupState === 'function' && router.setupState() !== 'ready';
}

function syncSidebarChrome() {
  const sidebar = $('#chat-sidebar');
  const rightSidebar = $('#chat-sidebar-right');
  const navSidebar = $('#nav-sidebar');
  const shell = $('.notebook-shell');
  const locked = setupLocked();
  const narrow = matchMedia('(max-width:850px)').matches;
  const collapsed = !narrow && shell?.dataset.sidebarCollapsed === 'true';
  const navOpen = !locked && Boolean(navSidebar?.classList.contains('mobile-open'));
  const open = !locked && (narrow ? Boolean(sidebar?.classList.contains('mobile-open')) : !collapsed);
  if (shell) shell.dataset.mobileDrawerOpen = String(narrow && (open || navOpen));
  const navBtn = $('#nav-toggle');
  if (navBtn) {
    navBtn.disabled = locked;
    const navLabel = navOpen ? 'Đóng điều hướng' : 'Mở điều hướng';
    navBtn.setAttribute('aria-expanded', String(navOpen));
    navBtn.setAttribute('aria-label', navLabel);
    navBtn.title = navLabel;
  }
  if (navSidebar) navSidebar.inert = locked || !navOpen;
  const menuBtn = $('.menu-button');
  if (menuBtn) {
    menuBtn.disabled = locked;
    const label = narrow
      ? (open ? 'Đóng thanh bot' : 'Mở thanh bot')
      : (collapsed ? 'Mở rộng thanh bot' : 'Thu gọn thanh bot');
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.setAttribute('aria-label', label);
    menuBtn.title = label;
    menuBtn.dataset.collapsed = String(collapsed);
  }
  if (sidebar) sidebar.inert = locked || !open;
  if (rightSidebar) {
    const rightActive = !locked && !narrow && !collapsed && shell?.dataset.rightWing === 'true';
    rightSidebar.inert = !rightActive;
  }
  const railVisible = !locked && (narrow ? (!open && !navOpen) : collapsed);
  const railWrap = $('#header-rail-wrap');
  if (railWrap) railWrap.setAttribute('aria-hidden', String(!railVisible));
  const railList = $('#rail-avatar-list');
  if (railList) railList.inert = !railVisible;
  if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
}

function openNavMobile() {
  if (setupLocked()) return;
  const navSidebar = $('#nav-sidebar');
  if (!navSidebar) return;
  const narrow = matchMedia('(max-width:850px)').matches;
  const sidebar = $('#chat-sidebar');
  if (sidebar?.classList.contains('mobile-open')) sidebar.classList.remove('mobile-open');
  navSidebar.inert = false;
  navSidebar.classList.add('mobile-open');
  if (narrow) $('#mobile-overlay').hidden = false;
  syncSidebarChrome();
  const cur = $('#nav-sidebar .page-links a.is-current') || $('#nav-sidebar .page-links a');
  cur?.focus?.();
}

function closeNavMobile(restoreFocus = true) {
  const navSidebar = $('#nav-sidebar');
  const wasOpen = Boolean(navSidebar?.classList.contains('mobile-open'));
  navSidebar?.classList.remove('mobile-open');
  if (!$('#chat-sidebar')?.classList.contains('mobile-open')) $('#mobile-overlay').hidden = true;
  syncSidebarChrome();
  if (restoreFocus && wasOpen) $('#nav-toggle')?.focus();
}

function openMobile() {
  if (setupLocked()) return;
  const navSidebar = $('#nav-sidebar');
  if (navSidebar?.classList.contains('mobile-open')) navSidebar.classList.remove('mobile-open');
  $('#chat-sidebar').inert = false;
  $('#chat-sidebar').classList.add('mobile-open');
  $('#mobile-overlay').hidden = false;
  $('.menu-button')?.setAttribute('aria-expanded', 'true');
  syncSidebarChrome();
  const c = $('#team-shared-create');
  const onChat = !document.body?.dataset?.activePage || document.body.dataset.activePage === 'chat';
  if (c && onChat) c.focus();
  else $$('#chat-sidebar .bot-select')[0]?.focus?.();
}

function closeMobile(forceNav = false) {
  const narrow = matchMedia('(max-width:850px)').matches;
  const wasSide = $('#chat-sidebar')?.classList.contains('mobile-open');
  const wasNav = $('#nav-sidebar')?.classList.contains('mobile-open');
  $('#chat-sidebar')?.classList.remove('mobile-open');
  if (narrow || forceNav) $('#nav-sidebar')?.classList.remove('mobile-open');
  $('#mobile-overlay').hidden = true;
  $('.menu-button')?.setAttribute('aria-expanded', 'false');
  syncSidebarChrome();
  if (wasSide && narrow) $('.menu-button')?.focus();
  else if (wasNav && (narrow || forceNav)) $('#nav-toggle')?.focus();
}

function rebuildExpressionBots() {
  const sel = $('#expression-bot');
  if (sel) sel.replaceChildren(...bots.map(b => Object.assign(document.createElement('option'), { value: b.id, textContent: b.name })));
}

function toggleMotion(value) {
  motionPaused = value;
  document.body.classList.toggle('motion-paused', value);
  if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
  const btn = $('#motion-toggle');
  if (!btn) return;
  btn.setAttribute('aria-pressed', String(value));
  btn.setAttribute('aria-label', value ? 'Tiếp tục chuyển động' : 'Tạm dừng chuyển động');
  btn.title = value ? 'Tiếp tục chuyển động' : 'Tạm dừng chuyển động';
  btn.innerHTML = icon(value ? 'play' : 'pause');
}

function handleEvent(id, type, payload = {}) {
  const b = getBot(id); if (!b) return false;
  if (b.state === 'offline' && type !== 'connection.restored') return false;
  if (b.state === 'error' && ['llm.started', 'llm.thinking', 'llm.content', 'tool.started', 'turn.completed'].includes(type)) return false;
  if (type === 'bot.mentioned') return mentionBot(id);
  if (type === 'group.speaker') return setGroupActivity(payload.groupId, id);
  const map = { 'turn.accepted': 'waiting', 'input.waiting': 'waiting', 'llm.started': 'thinking', 'llm.thinking': 'thinking', 'tool.started': 'working', 'skill.started': 'working', 'llm.content': 'writing', 'turn.completed': 'done', 'turn.failed': 'error', 'turn.cancelled': 'idle', 'connection.lost': 'offline', 'connection.restored': 'idle', 'input.required': 'confused' };
  const state = map[type]; if (!state) return false;
  if (type === 'llm.content') { if (b.state !== 'writing' && !setState(id, 'writing')) return false; return notifyText(id, payload.delta || payload.text || ''); }
  return setState(id, state, payload.summary, payload.elapsed);
}

function initShellApp() {
  $$('.dialog-close').forEach(btn => btn.onclick = () => btn.closest('dialog').close());
  $$('dialog').forEach(d => d.addEventListener('click', e => { if (e.target === d) { const r = d.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close(); } }));

  const isNarrow = () => matchMedia('(max-width:850px)').matches;
  const sidebarBand = () => isNarrow()
    ? 'narrow'
    : matchMedia('(max-width:1024px)').matches
      ? 'medium'
      : 'wide';
  let currentBand = sidebarBand();
  const shellEl = $('.notebook-shell');
  if (shellEl) {
    if (currentBand === 'medium') {
      shellEl.dataset.sidebarCollapsed = 'true';
    } else if (!shellEl.dataset.sidebarCollapsed) {
      shellEl.dataset.sidebarCollapsed = 'false';
    }
  }

  function setSidebarMode(collapsed) {
    if (!shellEl) return;
    if (isNarrow()) {
      shellEl.dataset.sidebarCollapsed = 'false';
      document.documentElement.style.removeProperty('--sidebar-width');
      syncSidebarChrome();
      return;
    }
    shellEl.dataset.sidebarCollapsed = collapsed ? 'true' : 'false';
    document.documentElement.style.setProperty('--sidebar-width', collapsed ? '0px' : 'var(--wing-full)');
    syncSidebarChrome();
    if (typeof orderSidebarNodes === 'function') orderSidebarNodes();
  }

  const navBtn = $('#nav-toggle');
  if (navBtn) {
    navBtn.onclick = () => {
      if (setupLocked()) return;
      $('#nav-sidebar')?.classList.contains('mobile-open') ? closeNavMobile() : openNavMobile();
    };
  }
  document.addEventListener('click', ev => {
    if (!isNarrow()) return;
    const navSidebar = $('#nav-sidebar');
    if (!navSidebar?.classList.contains('mobile-open')) return;
    if (ev.target?.closest?.('#nav-toggle')) return;
    if (ev.target?.closest?.('#nav-sidebar [data-page-link]')) { closeNavMobile(false); return; }
    if (!ev.target?.closest?.('#nav-sidebar')) closeNavMobile(false);
  });
  const menuBtn = $('.menu-button');
  if (menuBtn) {
    menuBtn.onclick = () => {
      if (setupLocked()) return;
      if (isNarrow()) {
        $('#chat-sidebar').classList.contains('mobile-open') ? closeMobile() : openMobile();
      } else {
        setSidebarMode(shellEl?.dataset.sidebarCollapsed !== 'true');
      }
    };
  }
  const teamNavTitle = $('#team-nav-title');
  if (teamNavTitle) {
    const clearTeamFilter = () => {
      if (setupLocked()) return;
      const page = window.ThycaRouter?.currentPage?.() || '';
      if (!['dashboard', 'memories', 'profile'].includes(page)) return;
      if (isNarrow() && $('#chat-sidebar')?.classList.contains('mobile-open')) closeMobile();
      window.ThycaRouter.dispatch('selectBot', '');
    };
    teamNavTitle.onclick = clearTeamFilter;
    teamNavTitle.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); clearTeamFilter(); }
    });
  }
  $('#mobile-overlay').onclick = () => closeMobile(true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMobile(true); });

  const themeBtn = $('#theme-toggle');
  if (themeBtn) {
    themeBtn.onclick = () => {
      const dark = document.documentElement?.dataset?.theme === 'dark';
      if (typeof setPrefs === 'function') setPrefs({ theme: dark ? 'light' : 'dark' });
    };
  }
  window.ThycaThemeSync = () => {
    if (typeof refreshAllBotPalettes === 'function') refreshAllBotPalettes();
    if (typeof renderTeam === 'function') renderTeam();
    $$('#message-list [data-bot]').forEach(el => {
      const b = getBot(el.dataset.bot);
      if (b) paint(el, b);
    });
    if (typeof updateComposer === 'function') updateComposer();
    if ($('#expressions-dialog')?.open && typeof buildExpressions === 'function') buildExpressions();
    if (typeof registerLiveRigs === 'function') registerLiveRigs();
    if (typeof wakeEyeLoop === 'function') wakeEyeLoop();
  };

  if ($('#motion-toggle')) $('#motion-toggle').onclick = () => toggleMotion(!motionPaused);
  if (reduced.matches) toggleMotion(true);

  if (typeof document !== 'undefined' && document.addEventListener) {
    document.addEventListener('pointermove', ev => {
      window.ThycaPointer = { clientX: ev.clientX, clientY: ev.clientY };
      if (typeof wakeEyeLoop === 'function') wakeEyeLoop();
    });
    ['#team-bot-list', '#team-bot-list-right'].forEach(sel => {
      const list = $(sel);
      if (!list) return;
      list.addEventListener('pointerover', ev => {
        const el = ev.target?.closest?.('.bot-card');
        const next = el ? (el.dataset.botId || el.dataset.group || null) : null;
        if (window.ThycaHoverCardId !== next) {
          window.ThycaHoverCardId = next;
          if (typeof wakeEyeLoop === 'function') wakeEyeLoop();
        }
      });
      list.addEventListener('pointerleave', () => {
        if (window.ThycaHoverCardId !== null) {
          window.ThycaHoverCardId = null;
          if (typeof wakeEyeLoop === 'function') wakeEyeLoop();
        }
      });
      list.addEventListener('scroll', () => { if (typeof markCtmDirty === 'function') markCtmDirty(); }, { passive: true });
    });
  }
  if (typeof registerLiveRigs === 'function') registerLiveRigs();
  if (typeof wakeEyeLoop === 'function') wakeEyeLoop();

  setInterval(idleTick, 400);
  document.addEventListener('visibilitychange', () => {
    if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
    bots.forEach(b => { clearIdle(b, true); b.idle.nextAt = Date.now() + between(4000, 9000); });
  });

  setSidebarMode(shellEl?.dataset.sidebarCollapsed === 'true');
  if (shellEl && typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(() => shellEl.classList.add('is-ready'));
  }
  addEventListener('resize', () => {
    const nextBand = sidebarBand();
    if (nextBand !== currentBand) {
      if (shellEl) {
        if (nextBand === 'medium') shellEl.dataset.sidebarCollapsed = 'true';
        else shellEl.dataset.sidebarCollapsed = 'false';
      }
      if (nextBand === 'narrow') closeMobile(true);
      currentBand = nextBand;
    }
    if (!isNarrow()) closeMobile();
    setSidebarMode(shellEl?.dataset.sidebarCollapsed === 'true');
    if (typeof orderSidebarNodes === 'function') orderSidebarNodes();
    if (typeof markCtmDirty === 'function') markCtmDirty();
  });

  document.addEventListener('visibilitychange', () => { if (!document.hidden) scheduleRosterSync(); });
  addEventListener('focus', () => scheduleRosterSync());
  setInterval(() => scheduleRosterSync(), 45000);

  window.ThycaShell = {
    setState, mention: mentionBot, notifyText, handleEvent, setGroupActivity, setPeerExchange,
    playIdle: (id, key = null) => beginIdle(id, key, true), setIdleOptions, getIdleOptions: () => ({ ...idleOptions }),
    triggerComic: (eventId = null, opts = {}) => typeof triggerSolarComic === 'function' ? triggerSolarComic(eventId, opts) : null,
    triggerA2A: (fromId, toId, opts = {}) => typeof triggerA2APingPong === 'function' ? triggerA2APingPong(fromId, toId, opts) : null,
    setTheme(mode) {
      const next = mode === 'dark' ? 'dark' : 'light';
      if (typeof setPrefs === 'function') setPrefs({ theme: next });
      return next;
    },
    getTheme() { return document.documentElement?.dataset?.theme === 'dark' ? 'dark' : 'light'; },
    setBotColor(id, color) {
      if (!/^#[a-f0-9]{6}$/i.test(color) || !getBot(id)) return false;
      const b = getBot(id);
      const dark = typeof isDarkMode === 'function' ? isDarkMode() : false;
      b.color = color;
      b.customColor = true;
      b.palette = derivePalette(color, dark);
      localStorage.setItem('thyca.tint.' + id, color);
      paint($('#bot-' + id), b);
      $$('[data-bot-avatar="' + id + '"]').forEach(el => paint(el, b));
      if (typeof renderHeaderBots === 'function') renderHeaderBots();
      if (typeof syncGroupAvatars === 'function') syncGroupAvatars();
      if (typeof updateComposer === 'function') updateComposer();
      if ($('#expressions-dialog')?.open) buildExpressions();
      return true;
    },
    setBotPlanet(id, planet) {
      if (typeof SOLAR_PLANET_IDS === 'undefined' || !SOLAR_PLANET_IDS.includes(planet) || !getBot(id)) return false;
      const b = getBot(id);
      const dark = typeof isDarkMode === 'function' ? isDarkMode() : false;
      b.planet = planet;
      localStorage.setItem('thyca.planet.' + id, planet);
      b.ringEnabled = ringEnabledFor({ id, planet }, planet);
      b.moonsEnabled = moonsEnabledFor({ id, planet }, planet);
      if (!b.customColor && typeof planetAccentHex === 'function') {
        b.color = planetAccentHex(planet, dark);
        b.palette = derivePalette(b.color, dark);
      }
      paint($('#bot-' + id), b);
      const stage = $(`#bot-${id} .card-stage`);
      if (stage) stage.dataset.planet = planet;
      $$('.solar-host[data-bot-avatar="' + id + '"]').forEach(el => syncAvatar(el, b));
      if (typeof renderHeaderBots === 'function') renderHeaderBots();
      if (typeof syncGroupAvatars === 'function') syncGroupAvatars();
      if (typeof updateComposer === 'function') updateComposer();
      if (typeof registerLiveRigs === 'function') registerLiveRigs();
      if ($('#expressions-dialog')?.open) buildExpressions();
      return true;
    },
    setBotRing(id, enabled) {
      const b = getBot(id);
      if (!b || !SOLAR_PLANET_BY_ID?.[planetFor(b)]?.ringCapable) return false;
      b.ringEnabled = Boolean(enabled);
      localStorage.setItem('thyca.ring.' + id, b.ringEnabled ? 'on' : 'off');
      $$('.solar-host[data-bot-avatar="' + id + '"]').forEach(el => syncAvatar(el, b));
      if (typeof renderHeaderBots === 'function') renderHeaderBots();
      if (typeof syncGroupAvatars === 'function') syncGroupAvatars();
      if ($('#expressions-dialog')?.open) buildExpressions();
      return true;
    },
    setBotMoons(id, enabled) {
      const b = getBot(id);
      if (!b || !SOLAR_PLANET_BY_ID?.[planetFor(b)]?.hasMoons) return false;
      b.moonsEnabled = Boolean(enabled);
      localStorage.setItem('thyca.moons.' + id, b.moonsEnabled ? 'on' : 'off');
      $$('.solar-host[data-bot-avatar="' + id + '"]').forEach(el => syncAvatar(el, b));
      if (typeof renderHeaderBots === 'function') renderHeaderBots();
      if (typeof syncGroupAvatars === 'function') syncGroupAvatars();
      if ($('#expressions-dialog')?.open) buildExpressions();
      return true;
    },
    getPeerExchange() { return window.ThycaPeerExchange ? { ...window.ThycaPeerExchange } : null; },
    getState() { return bots.map(b => ({ id: b.id, state: b.state, expression: expressionFor(b), color: b.color, planet: planetFor(b), ringEnabled: ringEnabledFor(b), moonsEnabled: moonsEnabledFor(b), open: b.open, elapsed: b.elapsed, idle: { activity: b.idle?.active || null, comment: b.idle?.comment || '' } })); },
    getGroupActivity() { return activeGroup ? { groupId: activeGroup.id, speaker: activeGroup.speaker, startedAt: activeGroup.start } : null; },
  };
}

initShellApp();

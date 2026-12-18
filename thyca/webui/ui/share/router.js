'use strict';
(function () {
  const pages = new Map();
  const host = document.querySelector('#thyca-page-host');
  const shellReady = bootShell();
  let current = null, route = null, generation = 0, styleRetrySeq = 0;
  let setupState = 'checking', setupGeneration = 0, startupRoute = null, startupReturn = null;
  let lastVaultStatus = null, vaultUiBound = false;
  const chatWorkspace = document.querySelector('#chat-workspace');
  if (chatWorkspace) { chatWorkspace.hidden = true; chatWorkspace.inert = true; chatWorkspace.setAttribute('aria-hidden', 'true'); }
  const PAGE_IDS = ['chat', 'memories', 'profile', 'provider', 'dashboard'];
  const validPage = id => PAGE_IDS.includes(id);

  function parseTurnHash(hash) {
    const raw = String(hash || '').replace(/^#/, '');
    const parts = raw.split('/');
    if (parts.length !== 3 || !/^\d{1,8}$/.test(parts[2])) return null;
    const turn = Number(parts[2]);
    if (!Number.isSafeInteger(turn)) return null;
    let id;
    try { id = decodeURIComponent(parts[1]); } catch { return null; }
    if (parts[0] === 'dm' && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id)) return { kind: 'dm', bot_id: id, turn };
    if (parts[0] === 'groups' && /^group-[0-9a-f]{32}$/.test(id)) return { kind: 'group', group_id: id, turn };
    return null;
  }
  const turnHash = (detail) => detail.kind === 'dm'
    ? '#dm/' + encodeURIComponent(detail.bot_id) + '/' + detail.turn
    : '#groups/' + encodeURIComponent(detail.group_id) + '/' + detail.turn;
  function validCalendarDate(value) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const date = new Date(value + 'T00:00:00Z');
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
  }
  function dashboardRoute(search = '', hash = '', allIfUnbounded = false) {
    const input = new URLSearchParams(String(search).replace(/^\?/, ''));
    const output = new URLSearchParams();
    for (const key of ['bot', 'from', 'to', 'q', 'model', 'status']) {
      const value = input.get(key);
      if (!value || value.length > 200) continue;
      if ((key === 'from' || key === 'to') && !validCalendarDate(value)) continue;
      output.set(key, value);
    }
    let range = input.get('range');
    let from = output.get('from'), to = output.get('to');
    const invalidOrder = !!(from && to && from > to);
    if (invalidOrder) { output.delete('from'); output.delete('to'); from = to = null; }
    if (from || to) range = '';
    else if (range !== 'all') range = allIfUnbounded && !invalidOrder ? 'all' : '';
    if (invalidOrder) range = '';
    if (range === 'all') output.set('range', 'all');
    let detail = null;
    if (String(hash || '').replace(/^#/, '')) detail = parseTurnHash(hash);
    let view = input.get('view');
    if (!['usage', 'cost', 'trace'].includes(view)) view = '';
    if (allIfUnbounded || detail) view = 'trace';
    if (view) output.set('view', view);
    return { page: 'dashboard', search: output.size ? '?' + output.toString() : '', hash: detail ? turnHash(detail) : '' };
  }
  function routeParts(page, search = '', hash = '') {
    if (page === 'trace') return dashboardRoute(search, hash, true);
    if (page === 'dashboard') return dashboardRoute(search, hash);
    const allowed = { chat: ['bot', 'g'], memories: ['bot'], profile: ['bot'], provider: [] }[page] || [];
    const input = new URLSearchParams(String(search).replace(/^\?/, ''));
    const output = new URLSearchParams();
    for (const key of allowed) { const value = input.get(key); if (value && value.length <= 200) output.set(key, value); }
    const rawHash = String(hash).replace(/^#/, '');
    const safeHash = page === 'profile' && /^[A-Za-z0-9_.-]{1,80}$/.test(rawHash) ? '#' + rawHash : '';
    return { page, search: output.size ? '?' + output.toString() : '', hash: safeHash };
  }
  function normalize(value) {
    if (value && value.page === 'settings' && typeof value.search === 'string' && typeof value.hash === 'string') {
      return { page: 'profile', search: '', hash: '' };
    }
    return value && typeof value.page === 'string' && typeof value.search === 'string' && typeof value.hash === 'string'
      && (validPage(value.page) || value.page === 'trace') ? routeParts(value.page, value.search, value.hash) : null;
  }
  function legacyRoute(path, search, hash) {
    const map = { '/ui/chat': 'chat', '/ui/memories': 'memories', '/ui/profile': 'profile', '/ui/provider': 'provider', '/ui/dashboard': 'dashboard', '/ui/trace': 'trace', '/ui/settings': 'profile' };
    let decodedPath;
    try { decodedPath = decodeURIComponent(path); } catch { decodedPath = ''; }
    const key = decodedPath.replace(/\/index\.html$/, '').replace(/\/$/, '') || '/';
    if (key === '/ui/settings') {
      return { page: 'profile', search: '', hash: '' };
    }
    let page = map[key] || 'chat';
    const params = new URLSearchParams(search);
    if (page === 'provider' && params.has('bot')) page = 'profile';
    if (page === 'trace') return dashboardRoute(search, hash, true);
    if (page === 'dashboard' && hash && parseTurnHash(hash)) return dashboardRoute(search, hash);
    if (page === 'chat' && hash && parseTurnHash(hash)) return dashboardRoute(search, hash, true);
    return routeParts(page, search, hash);
  }
  function validReturn(value, detailRoute) {
    if (!value || value.page !== 'dashboard' || value.hash !== '' || detailRoute?.page !== 'dashboard' || !parseTurnHash(detailRoute.hash)) return null;
    const candidate = dashboardRoute(value.search, '');
    if (candidate.search !== value.search || candidate.search !== detailRoute.search) return null;
    return { page: 'dashboard', search: candidate.search, hash: '' };
  }
  function historyState(next, returnTo) {
    const state = { thycaSpa: next };
    const marker = validReturn(returnTo, next);
    if (marker) state.thycaReturn = marker;
    return state;
  }
  function currentRoute() { return route ? { ...route } : { page: 'chat', search: '', hash: '' }; }
  function setNavigationLock() {
    const locked = setupState !== 'ready';
    document.documentElement.dataset.setupState = setupState;
    const sidebar = document.querySelector('#chat-sidebar'), rightSidebar = document.querySelector('#chat-sidebar-right'), menu = document.querySelector('.menu-button');
    const navToggle = document.querySelector('#nav-toggle'), navSidebar = document.querySelector('#nav-sidebar');
    if (locked && (sidebar?.classList.contains('mobile-open') || navSidebar?.classList.contains('mobile-open')) && typeof closeMobile === 'function') closeMobile(true);
    const isNarrow = matchMedia('(max-width:850px)').matches;
    if (sidebar) sidebar.inert = locked || (isNarrow && !sidebar.classList.contains('mobile-open'));
    if (rightSidebar) rightSidebar.inert = locked || isNarrow || document.querySelector('.notebook-shell')?.dataset?.rightWing !== 'true';
    if (menu) menu.disabled = locked;
    if (navToggle) navToggle.disabled = locked;
    if (navSidebar) navSidebar.inert = locked || !navSidebar.classList.contains('mobile-open');
    if (typeof syncSidebarChrome === 'function') syncSidebarChrome();
    for (const link of document.querySelectorAll('[data-page-link]')) {
      const allowLink = !locked || (setupState !== 'vault_locked' && link.dataset.pageLink === 'provider');
      if (!allowLink) {
        if (!link.hasAttribute('data-setup-original-tabindex')) link.dataset.setupOriginalTabindex = link.getAttribute('tabindex') ?? '';
        link.setAttribute('aria-disabled', 'true'); link.tabIndex = -1; link.classList.add('setup-disabled');
      } else {
        link.removeAttribute('aria-disabled'); link.classList.remove('setup-disabled');
        if (link.hasAttribute('data-setup-original-tabindex')) {
          const original = link.dataset.setupOriginalTabindex;
          if (original) link.setAttribute('tabindex', original); else link.removeAttribute('tabindex');
          delete link.dataset.setupOriginalTabindex;
        }
      }
    }
    const vaultBtn = document.querySelector('#vault-open-btn');
    if (vaultBtn) {
      const showBtn = Boolean(lastVaultStatus && !lastVaultStatus.locked && setupState !== 'vault_locked');
      vaultBtn.hidden = !showBtn;
      vaultBtn.dataset.defaultPass = String(Boolean(lastVaultStatus?.isDefaultPassphrase));
    }
  }
  setNavigationLock();
  function renderSetupNotice() {
    const view = pages.get('provider')?.view;
    if (!view && setupState === 'checking') {
      if (lastVaultStatus && !lastVaultStatus.locked) {
        host.querySelectorAll(':scope > [data-setup-notice]').forEach(notice => notice.remove());
        return;
      }
      let notice = host.querySelector('[data-setup-notice]');
      if (!notice) {
        notice = document.createElement('aside'); notice.dataset.setupNotice = 'true';
        notice.setAttribute('role', 'status'); notice.setAttribute('aria-live', 'polite'); host.prepend(notice);
      }
      notice.className = 'setup-notice setup-notice-checking'; notice.textContent = 'Kiểm tra cấu hình model…';
      return;
    }
    host.querySelectorAll(':scope > [data-setup-notice]').forEach(notice => notice.remove());
    if (!view) return;
    let notice = view.querySelector('[data-setup-notice]');
    if (setupState === 'ready' || setupState === 'vault_locked') { notice?.remove(); return; }
    if (!notice) {
      notice = document.createElement('aside'); notice.dataset.setupNotice = 'true';
      notice.setAttribute('role', 'status'); notice.setAttribute('aria-live', 'polite');
      view.prepend(notice);
    }
    notice.className = `setup-notice setup-notice-${setupState}`;
    notice.replaceChildren();
    if (setupState === 'checking') {
      notice.textContent = 'Kiểm tra cấu hình model…';
      return;
    }
    const heading = document.createElement('strong');
    const copy = document.createElement('span');
    if (setupState === 'required') {
      heading.textContent = 'Thiết lập model để bắt đầu';
      notice.append(heading);
      return;
    }
    heading.textContent = 'Không kiểm tra được cấu hình';
    copy.textContent = 'Hãy thử lại. Nếu cấu hình chưa hợp lệ, bạn có thể sửa ở trang này.';
    const retry = document.createElement('button');
    retry.type = 'button'; retry.className = 'quiet-button'; retry.textContent = 'Thử lại';
    retry.addEventListener('click', () => {
      window.dispatchEvent(new Event('thyca:setup-retry'));
      void startSetupCheck();
    });
    notice.append(heading, copy, retry);
  }
  function updateSetupState(next) {
    setupState = next; setNavigationLock(); renderSetupNotice();
  }
  function setupProviderRoute() {
    const next = routeParts('provider');
    if (current?.page === 'provider') {
      if (route?.page !== 'provider' || route.search || route.hash) { route = next; current.ctx.route = next; }
      historyWrite('replaceState', { thycaSpa: next });
      renderSetupNotice();
      return Promise.resolve();
    }
    return navigate('provider', next, { replace: true, force: true });
  }
  const GATE_MASCOT_BOT = { id: 'thyca', name: 'thyca', system: true, avatar: 'sun', planet: 'sun', state: 'idle', ringEnabled: false, moonsEnabled: false };
  function syncGateMascot(expr = 'idle') {
    const hostEl = document.querySelector('#vault-gate-mascot');
    if (!hostEl) return;
    let svg = hostEl.querySelector('svg.solar-avatar');
    if (!svg && typeof avatar === 'function') {
      hostEl.innerHTML = avatar(GATE_MASCOT_BOT, expr, 'expression-preview');
      svg = hostEl.querySelector('svg.solar-avatar');
      if (svg) svg.dataset.gateExpr = expr;
      return;
    }
    if (!svg || svg.dataset.gateExpr === expr) return;
    if (window.SolarAvatarComposer?.applyExpressionToSvg) {
      try {
        window.SolarAvatarComposer.applyExpressionToSvg(svg, 'sun', expr);
        svg.dataset.gateExpr = expr;
      } catch {}
    }
  }
  function triggerGateShake() {
    const card = document.querySelector('.vault-gate-card');
    if (!card) return;
    card.classList.remove('is-shaking');
    void card.offsetWidth;
    card.classList.add('is-shaking');
  }
  function renderVaultGate(vaultInfo) {
    const gate = document.querySelector('#vault-unlock-gate');
    if (!gate) return;
    const locked = setupState === 'vault_locked' && Boolean(vaultInfo?.locked);
    gate.hidden = !locked;
    if (!locked) {
      const input = document.querySelector('#vault-passphrase');
      if (input) input.value = '';
      const errEl = document.querySelector('#vault-unlock-error');
      if (errEl) { errEl.hidden = true; errEl.textContent = ''; }
      syncGateMascot('idle');
      if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
      return;
    }
    for (const item of pages.values()) setWorkspace(item, false);
    if (chatWorkspace) { chatWorkspace.hidden = true; chatWorkspace.inert = true; chatWorkspace.setAttribute('aria-hidden', 'true'); }
    const defaultHint = document.querySelector('#vault-default-hint');
    if (defaultHint) defaultHint.hidden = !vaultInfo.isDefaultPassphrase;
    syncGateMascot('idle');
    if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
    const input = document.querySelector('#vault-passphrase');
    if (input) { input.value = ''; input.focus(); }
  }
  function syncVaultDialog(vaultInfo) {
    const stateEl = document.querySelector('#vault-dialog-state');
    if (stateEl) stateEl.textContent = vaultInfo?.locked ? 'Đang khóa' : 'Đang mở khóa (DEK lưu trong RAM)';
    const hint = document.querySelector('#vault-dialog-default-hint');
    if (hint) hint.hidden = !vaultInfo?.isDefaultPassphrase;
    const sel = document.querySelector('#vault-autolock-select');
    if (sel) sel.value = vaultInfo?.autoLockS ? String(vaultInfo.autoLockS) : '';
  }
  function bindVaultUi() {
    if (vaultUiBound) return;
    vaultUiBound = true;
    const gateThemeBtn = document.querySelector('#vault-gate-theme-toggle');
    if (gateThemeBtn) {
      gateThemeBtn.addEventListener('click', () => {
        if (typeof setPrefs === 'function') {
          setPrefs({ theme: document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark' });
        }
      });
    }
    const toggleBtn = document.querySelector('#vault-passphrase-toggle');
    const passInput = document.querySelector('#vault-passphrase');
    const updateMascotForInput = () => {
      if (!passInput) return;
      if (passInput.type === 'text') { syncGateMascot('confused'); return; }
      syncGateMascot(passInput.value ? 'sleep' : 'idle');
    };
    if (passInput) {
      passInput.addEventListener('input', updateMascotForInput);
      passInput.addEventListener('blur', () => {
        if (!passInput.value && passInput.type === 'password') syncGateMascot('idle');
      });
    }
    if (toggleBtn && passInput) {
      toggleBtn.addEventListener('click', () => {
        const show = passInput.type === 'password';
        passInput.type = show ? 'text' : 'password';
        toggleBtn.textContent = show ? 'Ẩn' : 'Hiện';
        toggleBtn.setAttribute('aria-pressed', String(show));
        updateMascotForInput();
      });
    }
    const unlockForm = document.querySelector('#vault-unlock-form');
    if (unlockForm) {
      unlockForm.addEventListener('submit', async event => {
        event.preventDefault();
        const input = document.querySelector('#vault-passphrase');
        const submit = document.querySelector('#vault-unlock-submit');
        const submitLabel = document.querySelector('#vault-unlock-submit-label');
        const errEl = document.querySelector('#vault-unlock-error');
        const passphrase = input ? input.value : '';
        if (input) input.value = '';
        if (!passphrase) {
          if (errEl) { errEl.textContent = 'Vui lòng nhập mật khẩu két.'; errEl.hidden = false; }
          syncGateMascot('confused');
          triggerGateShake();
          input?.focus();
          return;
        }
        if (submit) submit.disabled = true;
        if (submitLabel) submitLabel.textContent = 'Đang mở khóa…';
        if (errEl) { errEl.hidden = true; errEl.textContent = ''; }
        try {
          lastVaultStatus = await postJson('/api/vault/unlock', { passphrase });
          if (passInput) passInput.type = 'password';
          if (toggleBtn) { toggleBtn.textContent = 'Hiện'; toggleBtn.setAttribute('aria-pressed', 'false'); }
          renderVaultGate(lastVaultStatus);
          window.dispatchEvent(new Event('thyca:vault-changed'));
        } catch (err) {
          if (errEl) {
            errEl.textContent = err?.status === 401 ? 'Mật khẩu chưa đúng.' : (err?.message || 'Không mở khóa được két.');
            errEl.hidden = false;
          }
          syncGateMascot('confused');
          triggerGateShake();
          input?.focus();
        } finally {
          if (submit) submit.disabled = false;
          if (submitLabel) submitLabel.textContent = 'Mở khóa';
        }
      });
    }
    const wireReset = (inputSel, btnSel, errSel, dialogEl) => {
      const btn = document.querySelector(btnSel);
      if (!btn) return;
      btn.addEventListener('click', async () => {
        const inp = document.querySelector(inputSel);
        const errEl = document.querySelector(errSel);
        const confirm = inp ? inp.value.trim() : '';
        if (errEl) { errEl.hidden = true; errEl.textContent = ''; }
        if (confirm !== 'RESET_VAULT') {
          if (errEl) { errEl.textContent = 'Cần gõ chính xác RESET_VAULT để xác nhận.'; errEl.hidden = false; }
          return;
        }
        btn.disabled = true;
        try {
          lastVaultStatus = await postJson('/api/vault/reset', { confirm });
          if (inp) inp.value = '';
          if (dialogEl?.open) dialogEl.close();
          window.dispatchEvent(new Event('thyca:vault-changed'));
        } catch (err) {
          if (errEl) { errEl.textContent = err?.message || 'Không đặt lại được két.'; errEl.hidden = false; }
        } finally {
          btn.disabled = false;
        }
      });
    };
    const vaultDialog = document.querySelector('#vault-dialog');
    wireReset('#vault-gate-reset-input', '#vault-gate-reset-btn', '#vault-gate-reset-error', null);
    wireReset('#vault-dialog-reset-input', '#vault-dialog-reset-btn', '#vault-dialog-reset-error', vaultDialog);
    const openBtn = document.querySelector('#vault-open-btn');
    if (openBtn && vaultDialog) {
      vaultDialog.addEventListener('close', () => {
        if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
      });
      openBtn.addEventListener('click', async () => {
        try { lastVaultStatus = await getJson('/api/vault/status'); } catch {}
        syncVaultDialog(lastVaultStatus);
        vaultDialog.showModal();
        if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
      });
    }
    const lockBtn = document.querySelector('#vault-lock-now');
    if (lockBtn) {
      lockBtn.addEventListener('click', async () => {
        lockBtn.disabled = true;
        try {
          lastVaultStatus = await postJson('/api/vault/lock', {});
          if (vaultDialog?.open) vaultDialog.close();
          window.dispatchEvent(new Event('thyca:vault-changed'));
        } catch (err) {
          if (typeof toast === 'function') toast(err?.message || 'Không khóa được két.');
        } finally {
          lockBtn.disabled = false;
        }
      });
    }
    const autoLockSave = document.querySelector('#vault-autolock-save');
    if (autoLockSave) {
      autoLockSave.addEventListener('click', async () => {
        const sel = document.querySelector('#vault-autolock-select');
        const out = document.querySelector('#vault-autolock-status');
        const val = sel && sel.value ? Number(sel.value) : null;
        autoLockSave.disabled = true;
        try {
          lastVaultStatus = await postJson('/api/vault/settings', { auto_lock_s: val });
          syncVaultDialog(lastVaultStatus);
          if (out) { out.textContent = 'Đã lưu cài đặt tự động khóa.'; out.className = 'vault-feedback'; out.hidden = false; }
        } catch (err) {
          if (out) { out.textContent = err?.message || 'Lưu thất bại.'; out.className = 'vault-feedback is-error'; out.hidden = false; }
        } finally {
          autoLockSave.disabled = false;
        }
      });
    }
    const passForm = document.querySelector('#vault-passphrase-form');
    if (passForm) {
      passForm.addEventListener('submit', async event => {
        event.preventDefault();
        const curEl = document.querySelector('#vault-cur-pass');
        const newEl = document.querySelector('#vault-new-pass');
        const confEl = document.querySelector('#vault-confirm-pass');
        const out = document.querySelector('#vault-pass-status');
        const btn = document.querySelector('#vault-pass-submit');
        const cur = curEl ? curEl.value : '';
        const next = newEl ? newEl.value : '';
        const conf = confEl ? confEl.value : '';
        if (curEl) curEl.value = '';
        if (newEl) newEl.value = '';
        if (confEl) confEl.value = '';
        if (!cur || !next) {
          if (out) { out.textContent = 'Vui lòng nhập đầy đủ mật khẩu.'; out.className = 'vault-feedback is-error'; out.hidden = false; }
          return;
        }
        if (next !== conf) {
          if (out) { out.textContent = 'Mật khẩu mới nhập lại không khớp.'; out.className = 'vault-feedback is-error'; out.hidden = false; }
          return;
        }
        if (btn) btn.disabled = true;
        try {
          lastVaultStatus = await postJson('/api/vault/passphrase', { current_passphrase: cur, new_passphrase: next });
          syncVaultDialog(lastVaultStatus);
          setNavigationLock();
          if (out) { out.textContent = 'Đã đổi mật khẩu két.'; out.className = 'vault-feedback'; out.hidden = false; }
        } catch (err) {
          if (out) { out.textContent = err?.status === 401 ? 'Mật khẩu hiện tại chưa đúng.' : (err?.message || 'Đổi mật khẩu thất bại.'); out.className = 'vault-feedback is-error'; out.hidden = false; }
        } finally {
          if (btn) btn.disabled = false;
        }
      });
    }
  }
  async function startSetupCheck() {
    bindVaultUi();
    const ticket = ++setupGeneration;
    updateSetupState('checking');
    let statusRequest;
    try { statusRequest = getJson('/api/config/status'); }
    catch (error) { statusRequest = Promise.reject(error); }
    let status, failure = null;
    try {
      status = await statusRequest;
      if (!status || typeof status.ready !== 'boolean') throw new Error('invalid readiness response');
    } catch (error) { failure = error; }
    if (ticket !== setupGeneration) return;
    lastVaultStatus = status?.vault && typeof status.vault === 'object' ? status.vault : null;
    if (!failure && lastVaultStatus?.locked === true) {
      updateSetupState('vault_locked');
      renderVaultGate(lastVaultStatus);
      return;
    }
    renderVaultGate(lastVaultStatus);
    if (!failure && status.ready === false) {
      try {
        const config = await getJson('/api/config');
        if (!config || !config.values || typeof config.values !== 'object' || Array.isArray(config.values)) throw new Error('invalid config response');
      } catch (error) { failure = error; }
    }
    if (ticket !== setupGeneration) return;
    if (failure || !status.ready) {
      await setupProviderRoute();
      if (ticket !== setupGeneration) return;
      updateSetupState(failure ? 'error' : 'required');
      return;
    }
    updateSetupState('ready');
    const dest = current?.page && current.page !== 'provider' ? currentRoute() : startupRoute;
    await navigate(dest.page, dest, { replace: true, force: true, returnTo: startupReturn });
  }
  function notifyRoute(entry) {
    if (entry?.ctx) for (const fn of [...entry.ctx.listeners]) fn(currentRoute());
  }
  function showError(view, error, retry) {
    let note = view.querySelector('.spa-error');
    if (!note) { note = document.createElement('div'); note.className = 'spa-error'; note.setAttribute('role', 'alert'); view.append(note); }
    note.replaceChildren(document.createTextNode(`Không thể mở màn hình: ${error?.message || error} `));
    const button = document.createElement('button'); button.type = 'button'; button.textContent = 'Thử lại';
    button.addEventListener('click', retry, { once: true }); note.append(button);
  }
  function styleLink(href, pageStyle) {
    let link = [...document.querySelectorAll('link[data-page-style]')].find(x => new URL(x.href).pathname === href);
    const retry = link?.dataset.loadState === 'failed';
    if (retry) { link.remove(); link = null; }
    if (!link) {
      link = document.createElement('link'); link.rel = 'stylesheet';
      link.href = retry ? `${href}?spa-retry=${++styleRetrySeq}` : href;
      link.dataset.pageStyle = pageStyle; link.dataset.loadState = 'pending';
    }
    return link;
  }
  async function awaitStylesheet(link, ticket) {
    if (link.dataset.loadState === 'failed') throw new Error(`CSS không tải được: ${link.href}`);
    if (link.sheet) { link.dataset.loadState = 'loaded'; return; }
    await new Promise((resolve, reject) => {
      let settled = false;
      const finish = (error) => {
        if (settled) return; settled = true; clearTimeout(timer);
        link.removeEventListener('load', onload); link.removeEventListener('error', onerror);
        if (error) reject(error); else resolve();
      };
      const onload = () => {
        if (!link.sheet) { onerror(); return; }
        link.dataset.loadState = 'loaded'; finish();
      };
      const onerror = () => { link.dataset.loadState = 'failed'; finish(new Error(`CSS không tải được: ${link.href}`)); };
      const timer = setTimeout(() => { link.dataset.loadState = 'failed'; finish(new Error(`Quá thời gian tải CSS: ${link.href}`)); }, 10000);
      link.addEventListener('load', onload, { once: true }); link.addEventListener('error', onerror, { once: true });
      if (!link.isConnected) document.head.append(link);
      if (link.sheet) { link.dataset.loadState = 'loaded'; finish(); }
    });
    if (ticket !== generation) return;
  }
  async function preloadStyles(entry, ticket) {
    const page = entry.page;
    const shared = page === 'chat' ? null : styleLink('/ui/share/app-shell.css', 'app-shell');
    const pageStyle = styleLink(entry.stylesheet, page);
    for (const link of [shared, pageStyle].filter(Boolean)) {
      if (!link.isConnected) link.media = 'print';
      await awaitStylesheet(link, ticket);
      if (ticket !== generation) return;
    }
  }
  function activateStyles(entry) {
    const page = entry.page;
    const shared = page === 'chat' ? null : styleLink('/ui/share/app-shell.css', 'app-shell');
    const pageStyle = styleLink(entry.stylesheet, page);
    for (const link of document.querySelectorAll('link[data-page-style]')) {
      const style = link.dataset.pageStyle;
      link.media = style === page || (page !== 'chat' && style === 'app-shell') ? 'all' : 'not all';
    }
    if (shared) shared.media = 'all';
    pageStyle.media = 'all';
    document.body.dataset.activePage = page;
    const navTitle = document.querySelector('#team-nav-title');
    if (navTitle) {
      if (['dashboard', 'memories', 'profile'].includes(page)) {
        navTitle.setAttribute('role', 'button');
        navTitle.tabIndex = 0;
        navTitle.title = 'Xem tất cả / chung';
      } else {
        navTitle.removeAttribute('role');
        navTitle.removeAttribute('tabindex');
        navTitle.removeAttribute('title');
      }
    }
  }
  function syncNavChrome(entry) {
    const page = entry.page;
    for (const link of document.querySelectorAll('[data-page-link]')) {
      const active = link.dataset.pageLink === page;
      link.classList.toggle('is-current', active);
      if (active) {
        link.setAttribute('aria-current', 'page');
        link.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      } else link.removeAttribute('aria-current');
    }
  }
  function contextFor(page, view) {
    const listeners = new Set();
    const ctx = {
      root: view,
      $: (s, base = view) => base.querySelector(s),
      $$: (s, base = view) => [...base.querySelectorAll(s)],
      route: { page, search: '', hash: '' },
      sidebar: document.querySelector('#chat-sidebar'),
      shellReady,
      navigate(pageId, parts = {}, options = {}) { return navigate(pageId, parts, options); },
      updateRoute(parts = {}) {
        const next = routeParts(page,
          Object.hasOwn(parts, 'search') ? parts.search : ctx.route.search,
          Object.hasOwn(parts, 'hash') ? parts.hash : ctx.route.hash);
        if (ctx.route.search === next.search && ctx.route.hash === next.hash) return;
        ctx.route = next;
        if (current?.page === page) {
          route = next;
          historyWrite('replaceState', historyState(route, history.state?.thycaReturn));
        }
      },
      returnTo(parts = {}) {
        const fallback = routeParts(page,
          Object.hasOwn(parts, 'search') ? parts.search : ctx.route.search,
          Object.hasOwn(parts, 'hash') ? parts.hash : '');
        const origin = validReturn(history.state?.thycaReturn, route);
        if (page === 'dashboard' && origin && origin.search === fallback.search) return history.back();
        return navigate(fallback.page, fallback, { replace: true });
      },
      highlightBot(id) { const entry = pages.get(page); if (entry) entry.highlighted = id && getBot(id) ? id : ''; if (current?.page === page) renderTeam(); },
      renderTeam() { if (current?.page === page) renderTeam(); },
      isActive() { return current?.page === page; },
      onRoute(listener) { listeners.add(listener); return () => listeners.delete(listener); },
      listeners,
    };
    return ctx;
  }
  function setWorkspace(entry, visible) {
    if (!entry?.view) return;
    entry.view.hidden = !visible; entry.view.inert = !visible;
    entry.view.setAttribute('aria-hidden', String(!visible));
  }
  function bindWorkspaceDialogs(view) {
    if (view.dataset.dialogsBound) return;
    view.dataset.dialogsBound = 'true';
    view.addEventListener('keydown', event => {
      if (event.key !== 'Escape') return;
      const dialog = [...view.querySelectorAll('dialog[open]')].at(-1);
      if (dialog) { event.preventDefault(); dialog.close(); }
    });
    view.addEventListener('click', event => {
      const close = event.target.closest('.dialog-close');
      const dialog = close?.closest('dialog') || (event.target.tagName === 'DIALOG' ? event.target : null);
      if (!dialog?.open) return;
      if (close) { dialog.close(); return; }
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
    });
  }
  async function navigate(requestedPage, parts = {}, options = {}) {
    const { replace = false, force = false } = options;
    let page = requestedPage;
    if (page === 'trace') {
      const savedDashboard = pages.get('dashboard')?.ctx?.route;
      const search = Object.hasOwn(parts, 'search') ? parts.search : (savedDashboard?.search || '');
      const hash = Object.hasOwn(parts, 'hash') ? parts.hash : (savedDashboard?.hash || '');
      parts = dashboardRoute(search, hash, true);
      page = 'dashboard';
    }
    if (!validPage(page)) return;
    if (setupState === 'vault_locked') return;
    if (setupState !== 'ready' && page !== 'provider') return setupProviderRoute();
    const entry = pages.get(page);
    if (!entry) { showError(host, new Error(`Màn hình ${page} chưa đăng ký`), () => {}); return; }
    const old = route || { page: 'chat', search: '', hash: '' };
    const saved = entry.ctx?.route || (old.page === page ? old : { page, search: '', hash: '' });
    const next = routeParts(page,
      Object.hasOwn(parts, 'search') ? parts.search : saved.search,
      Object.hasOwn(parts, 'hash') ? parts.hash : saved.hash);
    const destinationRouteChanged = !entry.ctx || saved.search !== next.search || saved.hash !== next.hash;
    const previous = current;
    const sameRoute = route?.page === next.page && route.search === next.search && route.hash === next.hash;
    if (!force && previous === entry && sameRoute) return;
    const pageChanged = !previous || previous.page !== page;
    let returnMarker;
    if (Object.hasOwn(options, 'returnTo')) returnMarker = validReturn(options.returnTo, next);
    else if (!replace && old.page === 'dashboard' && !parseTurnHash(old.hash) && parseTurnHash(next.hash) && old.search === next.search)
      returnMarker = { page: 'dashboard', search: old.search, hash: '' };
    else if (replace) returnMarker = validReturn(history.state?.thycaReturn, next);
    else returnMarker = null;
    route = next;
    if (!sameRoute || replace || Object.hasOwn(options, 'returnTo')) historyWrite(replace ? 'replaceState' : 'pushState', historyState(next, returnMarker));
    if (pageChanged) {
      for (const dialog of document.querySelectorAll('dialog[open]')) dialog.close();
      if (typeof closeMobile === 'function') closeMobile();
      previous?.controller?.onLeave?.();
    }
    const ticket = ++generation;
    if (force && previous === entry) setWorkspace(entry, false);
    current = entry;
    syncNavChrome(entry);
    if (!entry.view) {
      entry.view = page === 'chat' ? document.querySelector('#chat-workspace') : document.createElement('section');
      if (!entry.view) { showError(host, new Error('Không tìm thấy vùng nội dung')); return; }
      if (page !== 'chat') {
        entry.view.className = 'workspace app-workspace'; entry.view.dataset.pageWorkspace = page;
        entry.view.setAttribute('aria-label', `Nội dung ${page}`); entry.view.tabIndex = -1; entry.view.hidden = true; entry.view.inert = true;
        host.append(entry.view);
      }
      entry.ctx = contextFor(page, entry.view);
      bindWorkspaceDialogs(entry.view);
    }
    entry.ctx.route = { ...next };
    const applyShellChrome = () => {
      const shell = document.querySelector('.notebook-shell');
      if (shell) {
        for (const id of pages.keys()) shell.classList.remove(`${id}-shell`);
        shell.classList.add(`${page}-shell`);
        shell.setAttribute('aria-label', `Thyca — ${entry.title}`);
      }
      activateStyles(entry);
    };
    try { await preloadStyles(entry, ticket); }
    catch (err) {
      if (ticket !== generation || current !== entry) return;
      applyShellChrome();
      for (const item of pages.values()) setWorkspace(item, item === entry);
      showError(entry.view, err, () => { entry.view.querySelector('.spa-error')?.remove(); navigate(page, entry.ctx.route, { replace: true, force: true }); });
      return;
    }
    if (ticket !== generation || current !== entry) return;
    renderSetupNotice();
    if (!entry.controller) {
      try { entry.controller = entry.mount(entry.ctx) || {}; }
      catch (err) {
        applyShellChrome();
        showError(entry.view, err);
        for (const item of pages.values()) setWorkspace(item, item === entry);
        document.title = `Thyca — ${entry.title}`;
        return;
      }
      entry.ready = Promise.resolve(entry.controller.ready).catch(err => showError(entry.view, err));
    }
    if (destinationRouteChanged) notifyRoute(entry);
    await entry.ready;
    if (ticket !== generation || current !== entry) return;
    const applySwap = () => {
      applyShellChrome();
      for (const item of pages.values()) setWorkspace(item, item === entry);
      if (destinationRouteChanged) entry.controller?.onRoute?.(entry.ctx.route);
      entry.controller?.onEnter?.(entry.ctx.route);
      if (typeof syncSidebarCards === 'function') syncSidebarCards();
      else renderTeam();
      syncNavChrome(entry);
      document.title = `Thyca — ${entry.title}`;
    };
    const allowMotion = pageChanged
      && !document.body.classList.contains('motion-paused')
      && !matchMedia('(prefers-reduced-motion:reduce)').matches;
    let swapped = false;
    const runSwap = () => {
      if (swapped) return;
      swapped = true;
      applySwap();
    };
    if (allowMotion && previous?.view && !previous.view.hidden && typeof document.startViewTransition === 'function') {
      let vt = null;
      try {
        vt = document.startViewTransition(runSwap);
      } catch {}
      if (vt) {
        vt.ready?.catch(() => {});
        vt.finished?.catch(() => {});
        await vt.updateCallbackDone.catch(err => {
          if (err?.name !== 'AbortError') throw err;
        });
      }
      if (!swapped && ticket === generation && current === entry) runSwap();
    } else {
      runSwap();
      if (allowMotion && entry.view) {
        entry.view.classList.remove('page-entering');
        void entry.view.offsetWidth;
        entry.view.classList.add('page-entering');
        const clearEnter = () => entry.view?.classList.remove('page-entering');
        entry.view.addEventListener?.('animationend', clearEnter, { once: true });
        setTimeout(clearEnter, 260);
      }
    }
    if (ticket !== generation || current !== entry) return;
    if (pageChanged) {
      const heading = entry.view.querySelector('h1, [data-page-heading]') || entry.view;
      if (!heading.hasAttribute('tabindex')) heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    }
  }
  function historyWrite(method, state) {
    history[method](state, '', '/');
  }
  function navigateFromState(state) {
    const raw = state?.thycaSpa;
    const next = normalize(raw) || legacyRoute(location.pathname, location.search, location.hash);
    const returnMarker = validReturn(state?.thycaReturn, next);
    const out = historyState(next, returnMarker);
    historyWrite('replaceState', out);
    navigate(next.page, next, { replace: true, returnTo: returnMarker });
  }
  function dispatch(action, id, ...args) {
    if (setupState !== 'ready') return false;
    if (action === 'selectBot') return current?.controller?.selectBot?.(id);
    if (action === 'loadConversation') return current?.controller?.loadConversation?.(id, ...args);
  }
  window.ThycaRouter = {
    register(pageId, spec) {
      if (!validPage(pageId) || pages.has(pageId)) throw new Error(`duplicate/invalid SPA page: ${pageId}`);
      pages.set(pageId, { ...spec, page: pageId, view: null, controller: null, highlighted: '' });
    },
    navigate, dispatch, currentRoute, currentPage: () => current?.page || '',
    updateCurrent(parts) { current?.ctx?.updateRoute(parts); },
    highlightedBot: () => {
      if (current?.page !== 'chat') return current?.highlighted ?? '';
      return typeof currentConversation === 'string' && currentConversation.startsWith('group:') ? '' : selectedBot;
    },
    sidebarLabel(id, name, status) { return current?.controller?.sidebarLabel?.(id, name, status) || `Trò chuyện với ${name} · ${status}`; },
    get shellReady() { return shellReady; },
    setupState() { return setupState; },
  };
  addEventListener('popstate', e => navigateFromState(e.state));
  window.addEventListener('thyca:config-saved', () => {
    if (setupState !== 'ready') void startSetupCheck();
  });
  window.addEventListener('thyca:vault-changed', () => {
    void startSetupCheck();
  });
  document.addEventListener('click', e => {
    const link = e.target.closest('a[href]');
    if (!link || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || link.target) return;
    const dest = new URL(link.href, location.href);
    if (dest.origin !== location.origin || !/^\/ui\/(chat|memories|profile|provider|dashboard|trace)(?:\/index\.html|\/)?$/.test(dest.pathname)) return;
    e.preventDefault();
    const next = legacyRoute(dest.pathname, dest.search, dest.hash);
    navigate(next.page, dest.search || dest.hash ? next : {});
  });
  const initial = normalize(history.state?.thycaSpa) || legacyRoute(location.pathname, location.search, location.hash);
  startupRoute = { ...initial };
  startupReturn = validReturn(history.state?.thycaReturn, startupRoute);
  route = initial;
  historyWrite('replaceState', historyState(route, startupReturn));
  document.addEventListener('DOMContentLoaded', () => { void startSetupCheck(); }, { once: true });
})();

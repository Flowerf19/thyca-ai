'use strict';

function thycaConstellationMarkup() {
  return '<div class="shell-constellation" aria-hidden="true"><svg viewBox="0 0 1200 760" preserveAspectRatio="xMidYMid slice"><g fill="none" stroke="var(--ornament-stroke)" stroke-width="1"><circle cx="140" cy="110" r="88" stroke-dasharray="3 6"/><circle cx="1070" cy="640" r="118" stroke-dasharray="4 7"/><path d="M980 96 L1044 134 L1112 108 L1148 168" stroke-dasharray="2 5"/></g><g fill="var(--ornament-stroke)"><circle cx="980" cy="96" r="2.2"/><circle cx="1044" cy="134" r="2.6"/><circle cx="1112" cy="108" r="2"/><circle cx="1148" cy="168" r="2.4"/><circle cx="140" cy="22" r="2.2"/><circle cx="228" cy="110" r="2"/></g></svg></div>';
}

function thycaNavSidebar(current = 'chat') {
  return `<aside class="nav-sidebar" id="nav-sidebar" aria-label="Điều hướng trang"><nav class="page-links" id="page-links-nav" aria-label="Điều hướng">${pageLinksMarkup(current)}</nav></aside>`;
}

function thycaHeader(current = 'chat') {
  return `<header class="site-header"><div class="header-left"><button class="icon-button menu-button" id="sidebar-toggle" type="button" aria-label="Thu gọn thanh bot" aria-controls="chat-sidebar" aria-expanded="true" title="Thu gọn/Mở rộng thanh bot"><svg class="icon"><use href="#i-sidebar-left"/></svg></button><div class="header-rail-wrap" id="header-rail-wrap"><span class="header-rule"></span><nav class="rail-avatar-list" id="rail-avatar-list" aria-label="Bot trong đội"></nav></div></div><div class="header-right"><button class="icon-button vault-header-btn" id="vault-open-btn" type="button" aria-label="Két bảo mật" title="Két bảo mật" hidden><svg class="icon"><use href="#i-lock"/></svg></button><div class="nav-menu-anchor">${thycaNavSidebar(current)}<button class="icon-button nav-toggle" id="nav-toggle" type="button" aria-label="Mở điều hướng" aria-controls="nav-sidebar" aria-expanded="false" title="Mở điều hướng"><svg class="icon"><use href="#i-menu"/></svg></button></div></div></header>`;
}

function thycaSidebarMarkup() {
  const isDark = typeof prefs === 'object' && prefs?.theme === 'dark';
  const themeLabel = isDark ? 'Chuyển sang giao diện Sáng' : 'Chuyển sang giao diện Tối';
  return `<aside class="sidebar" id="chat-sidebar" aria-label="Đội bot">
 <div class="sessions-heading"><h2 id="team-nav-title">Đội</h2><span class="bot-count">0 người bạn</span><button class="new-session chat-only" id="team-shared-create" type="button" aria-label="Tạo nhóm chat" title="Tạo nhóm chat"><svg class="icon"><use href="#i-plus"/></svg></button></div>
 <div class="side-scroll"><nav class="session-list" id="team-bot-list" aria-label="Bot trong đội"></nav></div>
 <footer class="sidebar-footer" id="left-wing-footer"><div class="footer-brand"><span class="version-brand">thyca</span><span class="version-tag">v0.90.0.dev0</span></div><button type="button" class="theme-toggle-btn" id="theme-toggle" data-dock="left" aria-pressed="${isDark}" aria-label="${themeLabel}" title="${themeLabel}"><svg class="icon theme-icon-sun"><use href="#i-sun"/></svg><svg class="icon theme-icon-moon"><use href="#i-moon"/></svg></button></footer>
</aside>`;
}

function thycaRightSidebarMarkup() {
  return `<aside class="sidebar sidebar-right" id="chat-sidebar-right" aria-label="Đội bot mở rộng">
 <div class="sessions-heading"><h2>Mở rộng</h2><span class="bot-count" id="right-wing-count">0</span></div>
 <div class="side-scroll"><nav class="session-list" id="team-bot-list-right" aria-label="Bot mở rộng"></nav></div>
 <footer class="sidebar-footer sidebar-footer-right" id="right-wing-footer"></footer>
</aside>`;
}

function thycaDialogs() {
  return `<div class="mobile-overlay" id="mobile-overlay" hidden></div>
<dialog class="screen-dialog" id="expressions-dialog" aria-label="Xưởng Hành Tinh">
<button class="icon-button dialog-close expressions-close" aria-label="Đóng"><svg class="icon"><use href="#i-close"/></svg></button>
<div class="dialog-body"><div class="dialog-controls"><label for="expression-bot">Người bạn</label><select id="expression-bot"></select><div class="astro-toggles"><label><input type="checkbox" id="studio-ring-toggle">Vành đai</label><label><input type="checkbox" id="studio-moons-toggle" checked>Vệ tinh</label></div></div>
<div class="planet-row"><span class="shape-label" id="planet-label">Thiên thể (Hệ Mặt Trời)</span><div class="planet-picker" id="planet-picker" role="group" aria-labelledby="planet-label"></div></div>
<div class="studio-tabs" role="tablist" aria-label="Nhóm biểu cảm"><button type="button" class="studio-tab" id="work-tab" role="tab" aria-selected="true" aria-controls="lifecycle-panel">Khi làm việc <small>11</small></button><button type="button" class="studio-tab" id="sig-tab" role="tab" aria-selected="false" aria-controls="signature-panel" tabindex="-1">Thiên văn <small>2</small></button><button type="button" class="studio-tab" id="idle-tab" role="tab" aria-selected="false" aria-controls="idle-panel" tabindex="-1">Lúc rảnh &amp; Tương tác <small>17</small></button></div>
<section class="expression-stage" id="expression-stage" aria-label="Biểu cảm đang xem"><div class="stage-portrait" id="lab-portrait"></div><div class="stage-copy"><div class="stage-kicker"><span class="status-dot"></span><span id="lab-bot-name">thyca</span><span>·</span><span>Xưởng Hành Tinh</span></div><h3 id="lab-state"></h3><p id="lab-description"></p><p class="lab-speech" id="lab-speech"></p></div></section>
<div class="lab-actions"><button type="button" class="lab-primary" id="lab-play"><svg class="icon"><use href="#i-play"/></svg>Chạy trọn một lượt</button><button type="button" id="lab-replay"><svg class="icon"><use href="#i-retry"/></svg>Phát lại biểu cảm</button><button type="button" id="lab-done"><svg class="icon"><use href="#i-star"/></svg>Thử hoàn tất</button><button type="button" id="lab-stop" hidden>Dừng</button><span id="lab-playback-note">Chọn biểu cảm để xem chuyển động trực tiếp.</span></div>
<div id="lifecycle-panel" role="tabpanel" aria-labelledby="work-tab"><h3 class="expression-section-title">Tám nhịp làm việc <small>Gắn với trạng thái của bot</small></h3><div class="expression-grid" id="expression-grid"></div>
<h3 class="expression-section-title">Những phản xạ nhỏ <small>Khi được gọi, cần hỏi và cùng làm</small></h3><div class="expression-grid" id="expression-extras"></div>
<section class="group-preview" id="group-preview" hidden><p class="group-preview-title">Cùng một nhịp trên Hệ Mặt Trời. Chọn cả đội hoặc từng hành tinh đang nói.</p><div class="group-preview-members" id="group-preview-members"></div></section>
</div>
<section id="signature-panel" role="tabpanel" aria-labelledby="sig-tab" hidden><h3 class="expression-section-title">Tuyệt chiêu thiên văn <small>2 biểu cảm đặc trưng riêng cho thiên thể đang chọn</small></h3><div class="expression-grid" id="signature-expression-grid"></div></section>
<section id="idle-panel" role="tabpanel" aria-labelledby="idle-tab" hidden><h3 class="idle-panel-heading">Rảnh rỗi &amp; Tương tác hành tinh</h3><p class="idle-panel-copy">Chỉ hành tinh đang rảnh mới tự tung chiêu comic hoặc tuyệt chiêu thiên văn; nhận việc thật là ngắt tức thì.</p><div class="idle-controls"><label><input type="checkbox" id="idle-auto-toggle" checked>Tự động khi rảnh</label><label><input type="checkbox" id="rare-idle-toggle" checked>Tuyệt chiêu rảnh</label><label><input type="checkbox" id="comic-auto-toggle" checked>Tương tác comic</label><label><input type="checkbox" id="comic-captions-toggle" checked>Lời thoại bong bóng</label><button type="button" class="idle-random-button" id="idle-random"><svg class="icon"><use href="#i-retry"/></svg>Ngẫu nhiên ngay</button><button type="button" class="idle-random-button" id="studio-a2a-demo"><svg class="icon"><use href="#i-spark"/></svg>Thử PING–PONG A2A</button></div><h3 class="expression-section-title">17 sự kiện tương tác thiên thể <small>Bấm để xem trực tiếp trên thanh đội</small></h3><div class="comic-event-grid" id="comic-event-grid"></div><h3 class="expression-section-title">Cử chỉ nghỉ ngơi</h3><div id="idle-expression-grid"></div></section>
<p class="dialog-note">Mỗi bot hóa thân thành một thiên thể trong Hệ Mặt Trời với vành đai, vệ tinh quay 360°, biểu cảm theo trạng thái làm việc và sóng PING–PONG khi trao đổi A2A.</p></div></dialog>
<dialog class="screen-dialog" id="bot-drawer" aria-labelledby="bot-drawer-name"><div class="dialog-heading"><div><h2 id="bot-drawer-name">Thông tin bot</h2><p id="bot-drawer-subtitle">Một người bạn trong đội.</p></div><button class="icon-button dialog-close" aria-label="Đóng"><svg class="icon"><use href="#i-close"/></svg></button></div><div class="dialog-body" id="bot-drawer-body"></div></dialog>
<dialog class="screen-dialog" id="group-dialog" aria-labelledby="group-dialog-title"><div class="dialog-heading"><div><h2 id="group-dialog-title">Một cuộc trò chuyện chung.</h2><p>Chọn những người bạn sẽ cùng tham gia.</p></div><button class="icon-button dialog-close" aria-label="Đóng"><svg class="icon"><use href="#i-close"/></svg></button></div><form class="dialog-body group-form" id="group-form"><label class="group-name-label" for="group-name">Tên nhóm (không bắt buộc, nên 3–5 từ)</label><input type="text" id="group-name" name="group-name" maxlength="80" placeholder="Ví dụ: Đội hỗ trợ Discord" autocomplete="off"><small class="group-name-hint">Tên ngắn 3–5 từ; để trống nhóm sẽ hiện “Hội thoại chung”.</small><div id="group-options"></div><div class="dialog-actions"><button class="primary-action" type="submit">Tạo hội thoại</button></div></form></dialog>
<div class="toast" role="status" id="toast" hidden></div><div class="sr-only" role="status" aria-live="polite" id="announcer"></div>`;
}

const PREFS_KEY = 'thyca.ui.preferences';
const PREF_DEFAULTS = { typeScale: 'medium', reduceMotion: false, ornaments: true, theme: 'light' };

function readPrefs() {
  try {
    const saved = JSON.parse(localStorage.getItem(PREFS_KEY) || 'null');
    const next = saved && typeof saved === 'object' ? { ...PREF_DEFAULTS, ...saved } : { ...PREF_DEFAULTS };
    if (!['small', 'medium', 'large'].includes(next.typeScale)) next.typeScale = 'medium';
    if (!['light', 'dark'].includes(next.theme)) next.theme = 'light';
    return next;
  } catch { return { ...PREF_DEFAULTS }; }
}
let prefs = readPrefs();

function syncThemeChrome(theme) {
  const isDark = theme === 'dark';
  const meta = document.querySelector?.('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', isDark ? '#181513' : '#f7f3ea');
  const label = isDark ? 'Chuyển sang giao diện Sáng' : 'Chuyển sang giao diện Tối';
  for (const id of ['theme-toggle', 'vault-gate-theme-toggle']) {
    const btn = document.getElementById?.(id);
    if (!btn) continue;
    btn.setAttribute('aria-pressed', String(isDark));
    btn.setAttribute('aria-label', label);
    btn.title = label;
  }
}

function applyPrefs(next = prefs, { save = true } = {}) {
  const normalized = next && typeof next === 'object' ? { ...PREF_DEFAULTS, ...next } : { ...PREF_DEFAULTS };
  if (!['small', 'medium', 'large'].includes(normalized.typeScale)) normalized.typeScale = 'medium';
  if (!['light', 'dark'].includes(normalized.theme)) normalized.theme = 'light';
  const themeChanged = normalized.theme !== document?.documentElement?.dataset?.theme;
  prefs = normalized;
  try {
    if (typeof document === 'undefined' || !document.documentElement) return;
    document.documentElement.dataset.typeScale = normalized.typeScale;
    document.documentElement.dataset.ornaments = normalized.ornaments ? 'on' : 'off';
    document.documentElement.dataset.theme = normalized.theme;
    for (const view of document.querySelectorAll('.workspace')) view.dataset.ornaments = normalized.ornaments ? 'on' : 'off';
    motionPaused = Boolean(normalized.reduceMotion) || (typeof reduced !== 'undefined' && reduced.matches);
    document.body.classList.toggle('motion-paused', motionPaused);
    if (typeof syncSolarMotionPause === 'function') syncSolarMotionPause();
    syncThemeChrome(normalized.theme);
    if (themeChanged && typeof window !== 'undefined' && typeof window.ThycaThemeSync === 'function') {
      window.ThycaThemeSync();
    }
  } catch {  }
  if (save) try { localStorage.setItem(PREFS_KEY, JSON.stringify(normalized)); } catch {  }
}
function setPrefs(patch = {}) { applyPrefs({ ...prefs, ...patch }); return prefs; }
applyPrefs(prefs, { save: false });

function emitShell(current, { title = 'Thyca' } = {}) {
  const main = document.createElement('main');
  main.className = `notebook-shell ${current}-shell`;
  main.dataset.rightWing = 'false';
  main.setAttribute('aria-label', `${title} — ${current}`);
  main.innerHTML = `${thycaConstellationMarkup()}${thycaHeader(current)}<div class="main-grid">${thycaSidebarMarkup(current)}<section class="workspace" aria-label="Nội dung ${current}"></section>${thycaRightSidebarMarkup()}</div>`;
  document.body.prepend(main);
  document.body.insertAdjacentHTML('beforeend', thycaDialogs());
  syncThemeChrome(prefs.theme);
  return $('.workspace', main);
}

async function bootShell() {
  applyPrefs(readPrefs(), { save: false });
  await loadRoster();
  renderTeam();
  bots.forEach(updateCard);
  $('.bot-count').textContent = bots.length + ' người bạn';
  rebuildExpressionBots();
  try { await refreshConversations(); renderGroups(); renderHeaderBots(); } catch {}
}

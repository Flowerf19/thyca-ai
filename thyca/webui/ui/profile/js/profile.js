ThycaRouter.register('profile', { title: 'Hồ sơ', stylesheet: '/ui/profile/profilecss/profile.css', mount(ctx) {
  const root = ctx.root;
  const $ = (selector, base = root) => selector === '.workspace' ? root : base.querySelector(selector);
  const $$ = (selector, base = root) => [...base.querySelectorAll(selector)];

const CANONICAL_META = {
  'USER.md': { tab: 'Về người dùng', title: 'Về người dùng', description: 'Thông tin, sở thích và bối cảnh Thyca dùng khi trả lời.' },
  'SOUL.md': { tab: 'Giọng nói', title: 'Giọng nói của Thyca', description: 'Cách Thyca trò chuyện và hỗ trợ bạn.' },
  'IDENTITY.md': { tab: 'Danh tính', title: 'Danh tính Thyca', description: 'Danh tính và giới hạn của trợ lý.' },
};
const CANONICAL_ORDER = { 'USER.md': 0, 'SOUL.md': 1, 'IDENTITY.md': 2 };
const FALLBACK_DESCRIPTION = 'File hồ sơ được đưa vào ngữ cảnh của Thyca.';
const BASH_LABELS = { ask: 'Lệnh: hỏi trước', allow: 'Lệnh: tự chạy', deny: 'Lệnh: tắt' };
function selectCanonical(files) {
  return (Array.isArray(files) ? files : [])
    .filter(f => f && typeof f.name === 'string')
    .map(f => {
      const meta = CANONICAL_META[f.name] || { tab: f.name, title: f.name, description: FALLBACK_DESCRIPTION };
      return { name: f.name, content: String(f.content || ''), ...meta };
    })
    .sort((a, b) => (CANONICAL_ORDER[a.name] ?? 9) - (CANONICAL_ORDER[b.name] ?? 9) || a.name.localeCompare(b.name));
}

root.insertAdjacentHTML('beforeend', document.querySelector('#tpl-profile').innerHTML);

const el = {
  root: $('#profile-root'),
  title: $('#profile-title'),
  actions: $('#profile-actions'),
  status: $('#profile-status'),
};
const state = {
  files: [], tab: '', doc: '', busy: false, opener: null,
  editing: '', editBase: '', editDraft: '', editMode: 'split',
  sectionEdit: null, openSections: new Set(),
};
let bootTouched = false;
let rosterReady = false;

const FACE_MS = 5000;
function setStatus(node, text, kind = '') {
  if (!node) return;
  node.hidden = !text;
  node.className = 'page-status notice' + (kind ? ' ' + kind : '');
  node.textContent = text || '';
}

const contentHtml = text => window.formatMarkdown
  ? window.formatMarkdown(text)
  : escapeHTML(String(text || '')).split(/\n{2,}/).map(p => `<p>${p.replace(/\n/g, '<br>')}</p>`).join('');

function decodeHashValue(rawHash) {
  try { return decodeURIComponent(String(rawHash || '').replace(/^#/, '')); } catch { return ''; }
}
function decodeHash() {
  return decodeHashValue(ctx.route.hash);
}

function activeFile() {
  return state.files.find(f => f.name === state.doc) || state.files[0] || null;
}

const settings = ProfileSettings({ $, state, ctx });
const editor = ProfileEditor({ $, $$, el, state, contentHtml, setStatus, setBusy, renderContent, loadFiles });
const access = ProfileAccess({ $, state });
const { botCfg, botDrafts, loadBotCatalog, loadBotSettings, renderBotSettingsForm, fillBotSettingsFields, retainBotSettingsDraft, submitBotSettings } = settings;
const { confirmDiscardEdit, renderEditCard, bindInlineEditor, hasVisibleMarkdown, splitSections, renderSectionCard, renderSectionEditorForm, bindSectionEditor, openEdit, openSectionEdit, closeEdit, closeSectionEdit, setEditMode, submitEdit, submitSectionEdit } = editor;
const { botVault, loadBotSecurity } = access;

function renderShared() {
  const file = activeFile();
  if (!file) {
    el.root.innerHTML = '<p class="empty-note"><strong>Chưa có file hồ sơ.</strong></p>';
    return;
  }
  state.doc = file.name;
  const tabsHtml = `<div class="chip-list profile-doc-tabs" id="profile-doc-tabs" role="tablist" aria-label="Tài liệu hồ sơ">${
    state.files.map(item => {
      const active = item.name === file.name;
      return `<button type="button" class="chip" role="tab" data-doc="${escapeHTML(item.name)}" title="${escapeHTML(item.name)}" aria-selected="${active}" data-active="${active}"><span>${escapeHTML(item.tab)}</span></button>`;
    }).join('')
  }</div>`;

  if (state.editing === file.name) {
    el.root.innerHTML = tabsHtml + renderEditCard(file);
    bindInlineEditor();
    return;
  }

  const parsed = splitSections(file.content);
  const se = state.sectionEdit?.file === file.name ? state.sectionEdit : null;
  const hasContent = file.content.trim().length > 0;
  let bodyHtml = '';
  if (!hasContent && !se) {
    bodyHtml = '<p class="empty-note"><strong>File đang trống.</strong>Nhấn “Sửa toàn file” hoặc “+ Thêm mục” để viết nội dung cho trang này.</p>';
  } else if (parsed.sections.length === 0 && !se) {
    bodyHtml = `<article class="markdown-body profile-content">${contentHtml(file.content)}</article>`;
  } else {
    const introHtml = hasVisibleMarkdown(parsed.introBody)
      ? `<div class="markdown-body profile-doc-intro">${contentHtml(parsed.introBody)}</div>` : '';
    const cardsHtml = parsed.sections.map(sec => renderSectionCard(sec, Boolean(se && se.index === sec.index))).join('');
    const newCardHtml = se && se.index === -1
      ? `<article class="profile-section-edit" data-editing="true" data-section-index="-1">
           <h3>Mục mới</h3>
           ${renderSectionEditorForm(true)}
         </article>`
      : '';
    bodyHtml = `${introHtml}<div class="profile-section-grid">${cardsHtml}${newCardHtml}</div>`;
  }

  el.root.innerHTML = `${tabsHtml}<section class="paper-card profile-doc" id="file-${escapeHTML(file.name)}" aria-label="${escapeHTML(file.name)}">
    <div class="profile-doc-head">
      <div>
        <div class="profile-doc-title"><h2>${escapeHTML(file.title)}</h2><code class="tag">${escapeHTML(file.name)}</code></div>
        <p class="page-muted">${escapeHTML(file.description)}</p>
      </div>
      <div class="page-actions">
        <button class="quiet-button" data-add-section="${escapeHTML(file.name)}" type="button"${state.busy ? ' disabled' : ''}>+ Thêm mục</button>
        <button class="quiet-button" data-edit="${escapeHTML(file.name)}" type="button"${state.busy ? ' disabled' : ''}>Sửa toàn file</button>
      </div>
    </div>
    ${bodyHtml}
  </section>`;
  if (se) bindSectionEditor();
}

function botFacts(b) {
  return [
    b.bash ? (BASH_LABELS[b.bash] || `Lệnh: ${b.bash}`) : '',
    b.memory ? (b.memory.read && b.memory.write ? 'Bộ nhớ: đọc + ghi' : b.memory.read ? 'Bộ nhớ: chỉ đọc' : 'Bộ nhớ: tắt') : '',
    b.system ? 'Bot hệ thống' : '',
  ].filter(Boolean);
}

const faceTiles = b => [...primaryStates, ...extraStates].map(s => [s, states[s][0], states[s][2]])
  .concat(MOODS.map(id => [id, EXPRESSIONS.LIST[id].label, MOOD_NOTES[id]]))
  .map(([id, title, note]) => tileMarkup(b, `data-face="${id}"`, id, title, note)).join('');
let faceTimer = 0;
/** Lets the bot's cat wear one face for a moment, on its portrait and on the tile, then gives it back its real one. */
function tryFace(tile) {
  const b = getBot(state.tab), portrait = $('.profile-portrait planet-cat'), again = tile.getAttribute('aria-pressed') === 'true';
  clearTimeout(faceTimer);
  const rest = () => {
    $$('#profile-faces [aria-pressed="true"]').forEach(old => { old.setAttribute('aria-pressed', 'false'); $('planet-cat', old).dataset.still = 'true'; });
    if (portrait) syncAvatar(portrait, b);
  };
  rest();
  if (again || !portrait) return;
  tile.setAttribute('aria-pressed', 'true');
  $('planet-cat', tile).dataset.still = 'false';
  syncAvatar(portrait, b, { expression: tile.dataset.face });
  faceTimer = setTimeout(rest, FACE_MS);
}

function renderBotDossier(b) {
  const facts = botFacts(b);
  el.root.innerHTML = `<div class="profile-bot">
      <aside class="profile-column">
        <div class="profile-portrait">
          ${avatar(b, b.state, 'size-xl', { live: true })}
          <h2>${escapeHTML(b.name)}</h2>
          ${b.role ? `<p class="profile-bot-role">${escapeHTML(b.role)}</p>` : ''}
          ${b.description ? `<p class="profile-bot-desc">${escapeHTML(b.description)}</p>` : ''}
          ${facts.length ? `<ul class="profile-facts">${facts.map(f => `<li class="tag on-tint">${escapeHTML(f)}</li>`).join('')}</ul>` : ''}
        </div>
        <form id="bot-settings-form" class="paper-card profile-form" novalidate aria-label="Cấu hình bot">
          <div class="profile-form" id="bot-settings-fields"><p class="page-muted">Đang tải cài đặt bot…</p></div>
          <div class="inline-row">
            <button class="primary-action" type="submit" id="save-bot-settings" disabled>Lưu</button>
            <button class="quiet-button" type="button" id="cancel-bot-settings" hidden>Hủy</button>
            <span class="page-muted" id="bot-settings-hint"></span>
          </div>
        </form>
      </aside>
      <div class="profile-column">
        <section class="paper-card">
        <div class="profile-doc-head">
          <h2 title="TWIN.md">Tính cách</h2>
          <span class="page-muted">Chỉ đọc. Bot tự cập nhật qua chat.</span>
        </div>
        ${b.persona.trim()
          ? `<article class="markdown-body profile-content">${contentHtml(b.persona)}</article>`
          : '<p class="empty-note"><strong>Chưa có persona.</strong>Bot này chưa có mô tả tính cách.</p>'}
        </section>
        <section class="paper-card profile-faces" aria-label="Biểu cảm">
          <div class="profile-doc-head"><h2>Biểu cảm</h2><button class="quiet-button" type="button" id="open-studio">${icon('spark')}Đổi hành tinh, xem cảnh diễn</button></div>
          <div class="expression-grid" id="profile-faces">${faceTiles(b)}</div>
        </section>
        <details class="fold profile-panel" id="bot-access"${botVault.open ? ' open' : ''} hidden>
          <summary>${icon('chevron')}<h3 class="fold-title">Khóa và MCP</h3><span class="fold-note" id="bot-access-count"></span></summary>
          <div class="fold-body" id="bot-access-body"></div>
        </details>
      </div>
    </div>`;
  if (!settings.botCatalog) void loadBotCatalog();
  if (botCfg.bot === b.id && (botCfg.settings || botCfg.loading)) {
    const draft = botDrafts.get(b.id) || null;
    if (draft && botCfg.settings) fillBotSettingsFields(botCfg.settings, draft);
    else renderBotSettingsForm();
  } else {
    void loadBotSettings(b.id, botDrafts.get(b.id) || null);
  }
  void loadBotSecurity(b.id);
}

function renderUnknownBot(id) {
  el.root.innerHTML = `<section class="empty-note"><strong>Bot “${escapeHTML(id)}” không tồn tại</strong>Bot có thể đã bị xóa. Chọn một bot trên thanh nhân vật, hoặc về Hồ sơ chung.</section>`;
}

function renderHead(b) {
  el.title.textContent = b ? `Hồ sơ của ${b.name}` : state.tab ? 'Không tìm thấy bot' : 'Hồ sơ chung';
  el.actions.innerHTML = `${state.tab ? `<button class="quiet-button profile-back-shared" type="button" data-action="show-shared">${icon('arrow')}Hồ sơ chung</button>` : ''}`;
}
function renderContent() {
  const b = getBot(state.tab);
  renderHead(b);
  if (b) renderBotDossier(b);
  else if (state.tab) renderUnknownBot(state.tab);
  else renderShared();
}

function selectDoc(name) {
  if (!name || name === state.doc) return;
  if (!state.files.some(f => f.name === name)) return;
  if (!confirmDiscardEdit()) return;
  state.editing = ''; state.editBase = ''; state.editDraft = '';
  state.sectionEdit = null;
  state.openSections.clear();
  state.doc = name;
  renderContent();
  ctx.updateRoute({ search: '', hash: '#' + encodeURIComponent(name) });
  routeKey = ctx.route.search + ctx.route.hash;
}

function showShared(anchor = '') {
  if (!confirmDiscardEdit()) return false;
  retainBotSettingsDraft();
  bootTouched = true;
  state.editing = ''; state.editBase = ''; state.editDraft = '';
  state.sectionEdit = null;
  state.openSections.clear();
  state.tab = '';
  if (anchor) {
    const fileName = anchor.replace(/^file-/, '');
    if (state.files.some(f => f.name === fileName)) state.doc = fileName;
  }
  ctx.highlightBot('');
  renderContent();
  ctx.updateRoute({ search: '', hash: anchor ? '#' + encodeURIComponent(anchor.replace(/^file-/, '')) : '' });
  routeKey = ctx.route.search + ctx.route.hash;
  if (anchor) requestAnimationFrame(() => document.getElementById(anchor)?.scrollIntoView({ block: 'start' }));
  return true;
}

function showTab(id, anchor = '') {
  const b = getBot(id);
  if (!b) return false;
  if (!confirmDiscardEdit()) return false;
  if (state.tab && state.tab !== id) retainBotSettingsDraft(state.tab);
  bootTouched = true;
  state.editing = ''; state.editBase = ''; state.editDraft = '';
  state.sectionEdit = null;
  state.tab = id;
  ctx.highlightBot(id);
  renderContent();
  ctx.updateRoute({ search: '?bot=' + encodeURIComponent(id), hash: '' });
  routeKey = ctx.route.search + ctx.route.hash;
  if (anchor) requestAnimationFrame(() => document.getElementById(anchor)?.scrollIntoView({ block: 'start' }));
  return true;
}

function selectBot(id) {
  if (!id) { showShared(); return; }
  if (getBot(id)) showTab(id);
}
function loadConversation(id, botId) {
  const parts = convParts(id);
  if (parts?.kind === 'group') {
    void ctx.navigate('chat', { search: '?g=' + encodeURIComponent(parts.group_id), hash: '' });
    return;
  }
  if (botId) selectBot(botId);
}

async function loadFiles() {
  setStatus(el.status, 'Đang đọc hồ sơ…');
  try {
    const stats = await getJson('/api/memory/stats');
    state.files = selectCanonical(stats.files);
    if (state.files.length && !state.files.some(f => f.name === state.doc)) state.doc = state.files[0].name;
    setStatus(el.status, '');
    if (!state.tab || (!getBot(state.tab) && rosterReady)) renderContent();
    return true;
  } catch (err) {
    setStatus(el.status, 'Không tải được hồ sơ: ' + err.message, 's-error');
    return false;
  }
}

function setBusy(busy) {
  state.busy = busy;
  $$('#edit-form button, #edit-form textarea, #section-edit-form button, #section-edit-form input, #section-edit-form textarea, [data-edit], [data-doc], [data-edit-mode], [data-edit-section], [data-add-section]', el.root)
    .forEach(c => { c.disabled = busy; });
}

window.addEventListener('thyca:config-saved', () => {
  if (botCfg.savingFor || !ctx.isActive()) { settings.setCatalogDirty(true); return; }
  void loadBotCatalog();
});
el.root.addEventListener('toggle', e => {
  const details = e.target;
  if (!details || details.tagName !== 'DETAILS' || !details.classList?.contains('fold')) return;
  if (details.id === 'bot-access') { botVault.open = details.open; return; }
  const idx = Number(details.dataset?.sectionIndex);
  if (!Number.isInteger(idx)) return;
  if (details.open) state.openSections.add(idx);
  else state.openSections.delete(idx);
}, true);
el.root.addEventListener('click', async e => {
  const docBtn = e.target.closest('[data-doc]');
  if (docBtn) { selectDoc(docBtn.dataset.doc); return; }
  const modeBtn = e.target.closest('[data-edit-mode]');
  if (modeBtn) { setEditMode(modeBtn.dataset.editMode); return; }
  const addSecBtn = e.target.closest('[data-add-section]');
  if (addSecBtn) { openSectionEdit(addSecBtn.dataset.addSection, -1, addSecBtn); return; }
  const editSecBtn = e.target.closest('[data-edit-section]');
  if (editSecBtn) { openSectionEdit(state.doc, Number(editSecBtn.dataset.editSection), editSecBtn); return; }
  const editBtn = e.target.closest('[data-edit]');
  if (editBtn) { openEdit(editBtn.dataset.edit, editBtn); return; }
  const actionBtn = e.target.closest('[data-action]');
  if (actionBtn?.dataset.action === 'show-shared') { showShared(); return; }
  if (e.target.closest('#open-studio')) { openExpressionStudio(state.tab); return; }
  const face = e.target.closest('#profile-faces .expression-tile');
  if (face) { tryFace(face); return; }
  return access.handleClick(e);
});
el.actions.addEventListener('click', e => {
  if (e.target.closest('[data-action="show-shared"]')) showShared();
});
function applyRoute(nextTab = state.tab, hash = decodeHash()) {
  if (nextTab && getBot(nextTab)) return showTab(nextTab);
  if (nextTab) {
    if (!confirmDiscardEdit()) return false;
    retainBotSettingsDraft();
    state.editing = ''; state.editBase = ''; state.editDraft = '';
    state.sectionEdit = null;
    state.tab = nextTab;
    ctx.highlightBot('');
    renderContent();
    routeKey = ctx.route.search + ctx.route.hash;
    return true;
  }
  if (state.files.some(f => f.name === hash)) return showShared('file-' + hash);
  return showShared();
}
let routeKey = '';

function handleRoute(route) {
  const key = route.search + route.hash;
  if (key === routeKey) return;
  const nextTab = new URLSearchParams(route.search).get('bot') || '';
  const nextHash = decodeHashValue(route.hash);
  if (applyRoute(nextTab, nextHash) === false) {
    ctx.updateRoute({
      search: state.tab ? '?bot=' + encodeURIComponent(state.tab) : '',
      hash: !state.tab && state.doc ? '#' + encodeURIComponent(state.doc) : '',
    });
    routeKey = ctx.route.search + ctx.route.hash;
    return;
  }
  routeKey = ctx.route.search + ctx.route.hash;
}

async function boot() {
  const initialTab = new URLSearchParams(ctx.route.search).get('bot') || '';
  state.tab = initialTab;
  await loadFiles();
  try { await ctx.shellReady; }
  catch (err) { toast('Không tải được đội bot: ' + (err.message || '')); }
  rosterReady = true;
  void loadBotCatalog();
  routeKey = ctx.route.search + ctx.route.hash;
  applyRoute(initialTab, decodeHash());
}
  const ready = boot();
  return { ready, selectBot, loadConversation, actionLabel: (_id, name) => `Hồ sơ của ${name}`, onLeave() { retainBotSettingsDraft(); }, onEnter() { if (settings.isCatalogDirty() && !botCfg.savingFor) { settings.setCatalogDirty(false); void loadBotCatalog(); } }, onRoute(route) { handleRoute(route); } };
} });

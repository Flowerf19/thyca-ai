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
const BOT_LIMIT_DEFS = [
  { key: 'loopMax', label: 'Số vòng agent tối đa', min: 1, max: 200, def: 200 },
  { key: 'hotTailKB', label: 'Dung lượng nhớ nóng (KB)', min: 1, max: 64, def: 4 },
  { key: 'contextTokens', label: 'Ngữ cảnh (token)', min: 32000, max: 1000000, def: 272000 },
  { key: 'softTimeoutS', label: 'Soft timeout chờ tool (giây)', min: 1, max: 300, def: 60 },
];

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

let botCatalog = null;
let botCatalogError = '';
let botSchemaChoices = ['low', 'medium', 'high', 'xhigh', 'max'];
let botLimitDefs = BOT_LIMIT_DEFS.map(item => ({ ...item }));
let botCatalogSeq = 0;
let botCatalogDirty = false;
const botCfg = { bot: '', settings: null, seq: 0, loading: false, savingFor: null, error: '' };
const FACE_MS = 5000;
const botVault = { bot: '', keys: null, mcp: null, rules: null, seq: 0, loading: false, error: '', rulesError: '', open: false };
let botLoadedCfg = null;
const botDrafts = new Map();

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

function isEditDirty() {
  if (state.editing && state.editDraft !== state.editBase) return true;
  const se = state.sectionEdit;
  return Boolean(se) && (se.title !== se.baseTitle || se.body !== se.baseBody);
}

function confirmDiscardEdit() {
  if (!isEditDirty()) return true;
  return window.confirm('Có thay đổi chưa lưu. Bỏ bản nháp hiện tại?');
}

function defaultEditMode() {
  return (typeof window.matchMedia === 'function' && window.matchMedia('(max-width: 850px)').matches)
    ? 'write' : 'split';
}

function extractBotCatalog(payload) {
  const values = payload?.values || {};
  const sections = payload?.schema?.sections || [];
  const allFields = sections.flatMap(s => s.fields || []);
  const effortField = allFields.find(f => f.key === 'provider.reasoningEffort');
  botCatalog = {
    models: (values.models && typeof values.models === 'object') ? values.models : {},
    defaultModel: typeof values.defaultModel === 'string' ? values.defaultModel : '',
    defaultProvider: typeof values.defaultProvider === 'string' ? values.defaultProvider : '',
    providers: (values.providers && typeof values.providers === 'object') ? values.providers : {},
    limits: (values.limits && typeof values.limits === 'object') ? values.limits : {},
  };
  botSchemaChoices = Array.isArray(effortField?.choices) ? effortField.choices : ['low', 'medium', 'high', 'xhigh', 'max'];
  botLimitDefs = BOT_LIMIT_DEFS.map(item => {
    const schema = allFields.find(f => f.key === `limits.${item.key}`);
    return {
      key: item.key,
      label: item.label,
      min: Number.isInteger(schema?.min) ? schema.min : item.min,
      max: Number.isInteger(schema?.max) ? schema.max : item.max,
      def: Number.isInteger(schema?.default) ? schema.default : item.def,
    };
  });
}

function botModelIds() {
  const models = botCatalog?.models && typeof botCatalog.models === 'object' ? botCatalog.models : {};
  const def = typeof botCatalog?.defaultModel === 'string' ? botCatalog.defaultModel : '';
  return [...new Set(['default', def, ...Object.keys(models)].filter(Boolean))];
}

function botModelLabel(id) {
  const def = botCatalog?.defaultModel || '';
  return id === 'default' ? (def ? `${def} (mặc định)` : 'Mặc định') : id;
}

function botEffortChoices(modelId) {
  const registered = botCatalog?.models?.[modelId];
  const own = Array.isArray(registered?.reasoningEfforts) ? registered.reasoningEfforts.filter(Boolean) : [];
  return own.length ? own : botSchemaChoices;
}

function botDraftProviderId(modelId) {
  const models = botCatalog?.models && typeof botCatalog.models === 'object' ? botCatalog.models : {};
  const defProvider = typeof botCatalog?.defaultProvider === 'string' ? botCatalog.defaultProvider : '';
  if (modelId === 'default') {
    const dm = botCatalog?.defaultModel || '';
    const entry = dm ? models[dm] : null;
    return (entry?.provider && botCatalog?.providers?.[entry.provider]) ? entry.provider : defProvider;
  }
  if (!Object.hasOwn(models, modelId)) {
    return modelId === botCatalog?.defaultModel ? defProvider : '';
  }
  const entry = models[modelId];
  return (entry?.provider && botCatalog?.providers?.[entry.provider]) ? entry.provider : defProvider;
}

function botModelKnown(id) {
  const models = botCatalog?.models && typeof botCatalog.models === 'object' ? botCatalog.models : {};
  const def = botCatalog?.defaultModel || '';
  return id === 'default' || Object.hasOwn(models, id) || (!!def && id === def);
}

function hasCustomBotLimits(limits) {
  if (!limits || typeof limits !== 'object') return false;
  return BOT_LIMIT_DEFS.some(item => limits[item.key] !== null && limits[item.key] !== undefined && String(limits[item.key]).trim() !== '');
}

function normalizeBotLimitStrings(limits) {
  const out = {};
  for (const item of BOT_LIMIT_DEFS) {
    const raw = limits && typeof limits === 'object' ? limits[item.key] : null;
    out[item.key] = (raw === null || raw === undefined) ? '' : String(raw);
  }
  return out;
}

function botLimitsEqual(a, b) {
  return BOT_LIMIT_DEFS.every(item => String(a?.[item.key] ?? '') === String(b?.[item.key] ?? ''));
}

function botEffectiveLimitFallback(key, effective) {
  const eff = effective?.limits?.[key];
  if (Number.isInteger(eff)) return eff;
  const globalVal = botCatalog?.limits?.[key];
  if (Number.isInteger(globalVal)) return globalVal;
  return botLimitDefs.find(item => item.key === key)?.def ?? '';
}

function readBotLimitInputs() {
  const out = {};
  for (const item of BOT_LIMIT_DEFS) {
    const input = $(`#bot-limit-${item.key}`);
    out[item.key] = input ? String(input.value ?? '').trim() : '';
  }
  return out;
}

function loadedBotSnapshot(id, settings) {
  const configured = settings?.model || { id: 'default', thinking: null };
  return {
    bot: id,
    model: configured.id || 'default',
    thinking: configured.thinking ?? null,
    limits: normalizeBotLimitStrings(settings?.limits),
    advOpen: false,
  };
}

function botFormDraft(forBot = state.tab) {
  const m = $('#bot-model'), t = $('#bot-thinking');
  if (!m || !t || !botLoadedCfg || !forBot || botLoadedCfg.bot !== forBot) return null;
  const limits = readBotLimitInputs();
  const adv = $('#bot-advanced');
  const cur = { model: m.value, thinking: t.value || null, limits, advOpen: Boolean(adv?.open) };
  const changed = cur.model !== botLoadedCfg.model
    || cur.thinking !== botLoadedCfg.thinking
    || !botLimitsEqual(cur.limits, botLoadedCfg.limits);
  return changed ? cur : null;
}

function retainBotSettingsDraft(forBot = botCfg.bot || state.tab) {
  if (!botLoadedCfg?.bot || !forBot || botLoadedCfg.bot !== forBot) return;
  const draft = botFormDraft(forBot);
  if (draft) botDrafts.set(botLoadedCfg.bot, draft);
  else if ($('#bot-model')) botDrafts.delete(botLoadedCfg.bot);
}

function updateBotSave({ clearError = false } = {}) {
  const save = $('#save-bot-settings');
  const cancel = $('#cancel-bot-settings');
  const hint = $('#bot-settings-hint');
  const sel = $('#bot-model');
  if (!save) return;
  const active = state.tab;
  const dirty = Boolean(botFormDraft(active));
  const ready = !botCfg.loading && !botCfg.savingFor && !!active && !!getBot(active)
    && !!botCatalog && !!botCfg.settings && !!sel && botModelKnown(sel.value);
  save.disabled = !ready || !dirty;
  if (cancel) cancel.hidden = !dirty || botCfg.loading || !!botCfg.savingFor;
  if (hint && !botCfg.loading && !botCfg.savingFor) {
    if (dirty) {
      if (clearError || !hint.textContent || hint.textContent === 'Đã lưu.') hint.textContent = 'Chưa lưu';
    } else if (hint.textContent && hint.textContent !== 'Đã lưu.') {
      hint.textContent = '';
    }
  }
}

function botInheritedThinking(modelId, effective) {
  const pid = botDraftProviderId(modelId);
  const provEffort = pid ? (botCatalog?.providers?.[pid]?.reasoningEffort || '') : '';
  if (provEffort) return provEffort;
  if (botLoadedCfg && botLoadedCfg.thinking === null && modelId === botLoadedCfg.model) {
    return effective?.thinking || '';
  }
  return '';
}

function botThinkingLabel(modelId, effective) {
  const inherited = botInheritedThinking(modelId, effective);
  return inherited ? `${inherited} (mặc định)` : 'Mặc định';
}

function syncBotLimitsChrome() {
  const badge = $('#bot-limits-badge');
  const resetBtn = $('#bot-limits-reset');
  const custom = hasCustomBotLimits(readBotLimitInputs());
  if (badge) {
    badge.textContent = custom ? 'Tự cấu hình' : 'Mặc định';
    badge.classList.toggle('is-ok', custom);
  }
  if (resetBtn) resetBtn.hidden = !custom;
}

function botFieldsHtml(modelId, thinking, effective, limitValues, advOpen) {
  const ids = botModelIds();
  const def = botCatalog.defaultModel || '';
  const known = botModelKnown(modelId);
  const list = known ? ids : [...ids, modelId];
  const choices = botEffortChoices(modelId === 'default' ? def : modelId);
  const custom = hasCustomBotLimits(limitValues);
  const limitsHtml = botLimitDefs.map(item => {
    const val = limitValues?.[item.key] ?? '';
    const placeholder = botEffectiveLimitFallback(item.key, effective);
    return `<label class="field" for="bot-limit-${item.key}"><span class="bot-model-meta"><span>${escapeHTML(item.label)}</span><small>${item.min} – ${item.max}</small></span><input id="bot-limit-${item.key}" type="number" step="1" min="${item.min}" max="${item.max}" inputmode="numeric" value="${escapeHTML(val)}" placeholder="${escapeHTML(placeholder)}"></label>`;
  }).join('');
  return `
    <label class="field" for="bot-model"><span>Model</span>
     <span class="select-box"><select id="bot-model">${list.map(id => `<option value="${escapeHTML(id)}"${id === modelId ? ' selected' : ''}>${escapeHTML(botModelLabel(id) + (!known && id === modelId ? ' (không còn trong danh mục)' : ''))}</option>`).join('')}</select><svg class="icon" aria-hidden="true"><use href="#i-chevron"/></svg></span></label>
    <label class="field" for="bot-thinking"><span>Mức suy luận</span>
     <span class="select-box"><select id="bot-thinking"><option value="">${escapeHTML(botThinkingLabel(modelId, effective))}</option>${choices.map(c => `<option value="${escapeHTML(c)}"${String(thinking) === String(c) ? ' selected' : ''}>${escapeHTML(c)}</option>`).join('')}</select><svg class="icon" aria-hidden="true"><use href="#i-chevron"/></svg></span></label>
   <p class="status s-error" id="bot-model-notice"${known ? ' hidden' : ''}>${known ? '' : 'Model đã lưu không còn trong danh mục — chọn model khác rồi lưu.'}</p>
   <details class="fold" id="bot-advanced"${advOpen ? ' open' : ''}>
    <summary>${icon('chevron')}<span class="fold-title">Nâng cao</span><span class="tag${custom ? ' is-ok' : ''}" id="bot-limits-badge">${custom ? 'Tự cấu hình' : 'Mặc định'}</span></summary>
    <div class="fold-body">
     <div class="profile-form" id="bot-limits-fields">${limitsHtml}</div>
     <div class="fold-foot">
      <span class="page-muted">Để trống để dùng mặc định hệ thống.</span>
      <button type="button" class="quiet-button" id="bot-limits-reset"${custom ? '' : ' hidden'}>Dùng mặc định</button>
     </div>
    </div>
   </details>`;
}

function bindBotSettingsControls() {
  const form = $('#bot-settings-form');
  if (form) form.onsubmit = e => { e.preventDefault(); void submitBotSettings(); };
  const def = botCatalog?.defaultModel || '';
  const modelSel = $('#bot-model');
  const thinkSel = $('#bot-thinking');
  const cancelBtn = $('#cancel-bot-settings');
  if (cancelBtn) {
    cancelBtn.onclick = () => {
      if (state.tab) botDrafts.delete(state.tab);
      renderBotSettingsForm();
    };
  }
  if (!modelSel) return;
  modelSel.onchange = () => {
    const next = $('#bot-thinking');
    const keep = next.value;
    const list = botEffortChoices(modelSel.value === 'default' ? def : modelSel.value);
    next.replaceChildren(
      Object.assign(document.createElement('option'), { value: '', textContent: botThinkingLabel(modelSel.value, botCfg.settings?.effective) }),
      ...list.map(c => Object.assign(document.createElement('option'), { value: c, textContent: c })),
    );
    next.value = list.includes(keep) ? keep : '';
    updateBotSave({ clearError: true });
  };
  if (thinkSel) {
    thinkSel.onchange = () => {
      updateBotSave({ clearError: true });
    };
  }
  for (const item of BOT_LIMIT_DEFS) {
    const input = $(`#bot-limit-${item.key}`);
    if (input) input.oninput = () => { syncBotLimitsChrome(); updateBotSave({ clearError: true }); };
  }
  const resetBtn = $('#bot-limits-reset');
  if (resetBtn) {
    resetBtn.onclick = () => {
      for (const item of BOT_LIMIT_DEFS) {
        const input = $(`#bot-limit-${item.key}`);
        if (input) input.value = '';
      }
      syncBotLimitsChrome();
      updateBotSave({ clearError: true });
    };
  }
  syncBotLimitsChrome();
  updateBotSave();
}

function renderBotSettingsForm() {
  const host = $('#bot-settings-fields');
  const hint = $('#bot-settings-hint');
  if (!host || !hint) return;
  const id = state.tab;
  const b = id && getBot(id);
  if (!b || !botCatalog) {
    host.innerHTML = !b
      ? ''
      : botCatalogError
        ? `<p class="empty-note"><strong>Không tải được danh mục model.</strong> ${escapeHTML(botCatalogError)}</p>`
        : '<p class="empty-note">Đang tải danh mục model…</p>';
    hint.textContent = '';
    updateBotSave();
    return;
  }
  const s = botCfg.settings;
  if (!s || botCfg.bot !== id) {
    host.innerHTML = botCfg.loading
      ? '<p class="empty-note">Đang tải cài đặt bot…</p>'
      : `<p class="empty-note"><strong>Không tải được cài đặt bot.</strong>${escapeHTML(botCfg.error || 'Máy chủ bận.')} — thử lại sau.</p>`;
    hint.textContent = '';
    updateBotSave();
    return;
  }
  const snap = loadedBotSnapshot(id, s);
  botLoadedCfg = snap;
  host.innerHTML = botFieldsHtml(snap.model, snap.thinking ?? '', s.effective || {}, snap.limits, false);
  const modelSel = $('#bot-model'), thinkSel = $('#bot-thinking');
  if (modelSel) modelSel.value = snap.model;
  if (thinkSel) thinkSel.value = snap.thinking ?? '';
  for (const item of BOT_LIMIT_DEFS) {
    const input = $(`#bot-limit-${item.key}`);
    if (input) input.value = snap.limits[item.key];
  }
  hint.textContent = '';
  bindBotSettingsControls();
}

function fillBotSettingsFields(settings, draft) {
  const host = $('#bot-settings-fields');
  const hint = $('#bot-settings-hint');
  if (!host || !hint || !settings || !botCatalog) { renderBotSettingsForm(); return; }
  const id = state.tab;
  const snap = loadedBotSnapshot(id, settings);
  botLoadedCfg = snap;
  const limits = draft.limits ? normalizeBotLimitStrings(draft.limits) : snap.limits;
  const advOpen = Boolean(draft.advOpen);
  host.innerHTML = botFieldsHtml(draft.model, draft.thinking ?? '', settings.effective || {}, limits, advOpen);
  const modelSel = $('#bot-model'), thinkSel = $('#bot-thinking');
  if (modelSel) modelSel.value = draft.model;
  if (thinkSel) thinkSel.value = draft.thinking ?? '';
  for (const item of BOT_LIMIT_DEFS) {
    const input = $(`#bot-limit-${item.key}`);
    if (input) input.value = limits[item.key];
  }
  hint.textContent = '';
  bindBotSettingsControls();
}

function repaintBotSettings() {
  if (!state.tab || !getBot(state.tab) || botCfg.savingFor) return;
  const current = state.tab;
  if (botCfg.bot !== current) return;
  const formLive = !!$('#bot-model') && botLoadedCfg?.bot === current;
  const draft = formLive ? botFormDraft(current) : (botDrafts.get(current) || null);
  if (draft && draft.model && botCfg.settings) fillBotSettingsFields(botCfg.settings, draft);
  else renderBotSettingsForm();
}

async function loadBotCatalog() {
  const seq = ++botCatalogSeq;
  try {
    const data = await getJson('/api/config');
    if (seq !== botCatalogSeq) return;
    botCatalogError = '';
    extractBotCatalog(data);
    repaintBotSettings();
  } catch (err) {
    if (seq !== botCatalogSeq) return;
    botCatalogError = err?.message || 'Máy chủ bận.';
    repaintBotSettings();
  }
}

async function loadBotSettings(id, preserved = null) {
  if (!id || !getBot(id)) {
    botCfg.bot = '';
    botCfg.settings = null;
    botLoadedCfg = null;
    botCfg.loading = false;
    renderBotSettingsForm();
    return;
  }
  const seq = ++botCfg.seq;
  botCfg.bot = id;
  botCfg.loading = true;
  botCfg.settings = null;
  botCfg.error = '';
  botLoadedCfg = null;
  renderBotSettingsForm();
  const save = $('#save-bot-settings');
  if (save) save.disabled = true;
  const hint = $('#bot-settings-hint');
  if (hint) hint.textContent = 'Đang tải…';
  try {
    const data = await getJson(`/api/bots/${encodeURIComponent(id)}/settings`);
    if (seq !== botCfg.seq || state.tab !== id) return;
    botCfg.settings = data;
  } catch (err) {
    if (seq !== botCfg.seq || state.tab !== id) return;
    botCfg.error = err.message;
  } finally {
    if (seq === botCfg.seq && state.tab === id) {
      botCfg.loading = false;
      if (botCfg.settings) botLoadedCfg = loadedBotSnapshot(id, botCfg.settings);
      const draft = preserved || botDrafts.get(id) || null;
      if (draft && botCfg.settings) fillBotSettingsFields(botCfg.settings, draft);
      else renderBotSettingsForm();
    }
  }
}

function parseBotLimitsPayload() {
  const hadCustom = hasCustomBotLimits(botCfg.settings?.limits);
  const parsed = {};
  let anySet = false;
  for (const item of botLimitDefs) {
    const input = $(`#bot-limit-${item.key}`);
    if (input?.validity?.badInput) {
      return { ok: false, error: `${item.label} phải là số nguyên (${item.min} – ${item.max}).` };
    }
    const raw = input ? String(input.value ?? '').trim() : '';
    if (!raw) {
      parsed[item.key] = null;
      continue;
    }
    if (!/^-?\d+$/.test(raw)) {
      return { ok: false, error: `${item.label} phải là số nguyên (${item.min} – ${item.max}).` };
    }
    const num = Number(raw);
    if (!Number.isSafeInteger(num) || num < item.min || num > item.max) {
      return { ok: false, error: `${item.label} chỉ nhận từ ${item.min} đến ${item.max}.` };
    }
    parsed[item.key] = num;
    anySet = true;
  }
  if (!anySet) {
    return hadCustom ? { ok: true, include: true, value: null } : { ok: true, include: false, value: null };
  }
  return { ok: true, include: true, value: parsed };
}

async function submitBotSettings() {
  const id = state.tab;
  const b = id && getBot(id);
  const modelSel = $('#bot-model'), thinkSel = $('#bot-thinking');
  if (!id || !b || !botCatalog || !modelSel || !thinkSel) return;
  if (!botCfg.settings || botCfg.loading || botCfg.savingFor || !botModelKnown(modelSel.value)) return;
  const limitsCheck = parseBotLimitsPayload();
  const hint = $('#bot-settings-hint');
  if (!limitsCheck.ok) {
    const adv = $('#bot-advanced');
    if (adv) adv.open = true;
    if (hint) hint.textContent = limitsCheck.error;
    return;
  }
  const seq = ++botCfg.seq;
  botCfg.savingFor = { bot: id, seq };
  const save = $('#save-bot-settings');
  if (save) save.disabled = true;
  if (hint) hint.textContent = 'Đang lưu…';
  const payload = { model: { id: modelSel.value, thinking: thinkSel.value || null } };
  if (limitsCheck.include) payload.limits = limitsCheck.value;
  try {
    const data = await postJson(`/api/bots/${encodeURIComponent(id)}/settings`, payload);
    botDrafts.delete(id);
    const live = getBot(id);
    if (live) {
      live.model = data.model;
      live.limits = data.limits;
    }
    window.dispatchEvent(new CustomEvent('thyca:bot-settings-saved', { detail: { botId: id, model: data.model, limits: data.limits, effective: data.effective } }));
    if (seq !== botCfg.seq || state.tab !== id) return;
    botCfg.settings = data;
    renderBotSettingsForm();
    const h = $('#bot-settings-hint');
    if (h) h.textContent = 'Đã lưu.';
    toast(`Đã lưu cài đặt cho ${b.name}.`);
  } catch (err) {
    if (seq !== botCfg.seq || state.tab !== id) return;
    const h = $('#bot-settings-hint');
    if (h) h.textContent = 'Không lưu được: ' + err.message;
  } finally {
    if (botCfg.savingFor && botCfg.savingFor.seq === seq) {
      botCfg.savingFor = null;
      if (state.tab === id) {
        const h = $('#bot-settings-hint');
        if (h && h.textContent === 'Đang lưu…') {
          h.textContent = '';
          renderBotSettingsForm();
        } else {
          updateBotSave();
        }
      } else {
        updateBotSave();
      }
    }
    if (botCatalogDirty && !botCfg.savingFor && ctx.isActive()) {
      botCatalogDirty = false;
      void loadBotCatalog();
    }
  }
}

function paintEditPreview() {
  const preview = $('#edit-preview'), meta = $('#edit-meta'), dirty = $('#edit-dirty');
  if (preview) {
    preview.innerHTML = state.editDraft.trim()
      ? contentHtml(state.editDraft)
      : '<p class="page-muted">Nội dung đang trống.</p>';
  }
  if (meta) {
    const lines = state.editDraft ? state.editDraft.split(/\r?\n/).length : 0;
    const chars = state.editDraft.length;
    meta.textContent = `${lines} dòng · ${chars} ký tự · Ctrl+S lưu`;
  }
  if (dirty) dirty.hidden = !isEditDirty();
}

function bindInlineEditor() {
  const form = $('#edit-form'), field = $('#edit-content'), cancel = $('#edit-cancel');
  if (!form || !field) return;
  field.value = state.editDraft;
  paintEditPreview();
  form.onsubmit = submitEdit;
  if (cancel) cancel.onclick = () => closeEdit();
  field.oninput = () => {
    state.editDraft = field.value;
    paintEditPreview();
  };
  field.onkeydown = e => {
    if ((e.ctrlKey || e.metaKey) && String(e.key || '').toLowerCase() === 's') {
      e.preventDefault();
      void submitEdit(e);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      closeEdit();
    }
  };
}

function hasVisibleMarkdown(text) {
  return String(text || '').replace(/<!--[\s\S]*?-->/g, '').trim().length > 0;
}

function splitSections(raw) {
  const normalized = String(raw || '').replace(/\r\n/g, '\n');
  if (!normalized) return { preamble: '', introBody: '', sections: [] };
  const lines = normalized.match(/[^\n]*\n|[^\n]+/g) || [];
  let fence = null;
  let preamble = '';
  const sections = [];
  for (const rawLine of lines) {
    const lineNoNl = rawLine.endsWith('\n') ? rawLine.slice(0, -1) : rawLine;
    const fenceMatch = lineNoNl.match(/^\s*(`{3,}|~{3,})/);
    if (fenceMatch) {
      const marker = fenceMatch[1];
      if (!fence) fence = { ch: marker[0], len: marker.length };
      else if (marker[0] === fence.ch && marker.length >= fence.len && /^\s*(`{3,}|~{3,})\s*$/.test(lineNoNl)) fence = null;
    }
    if (!fence && /^##\s+(.+?)\s*$/.test(lineNoNl)) {
      sections.push({
        index: sections.length,
        headingLine: rawLine,
        title: lineNoNl.replace(/^##\s+/, '').trim(),
        rawBody: '',
      });
    } else if (sections.length === 0) {
      preamble += rawLine;
    } else {
      sections[sections.length - 1].rawBody += rawLine;
    }
  }
  for (const sec of sections) {
    sec.editBody = sec.rawBody.replace(/^\n+/, '').replace(/\n+$/, '');
  }
  const introBody = preamble.replace(/^\s*#\s+[^\n]*\n?/, '').trim();
  return { preamble, introBody, sections };
}

function mergeSection(raw, index, newTitle, newBody) {
  const normalized = String(raw || '').replace(/\r\n/g, '\n');
  const title = String(newTitle || '').trim();
  const cleanBody = String(newBody || '').replace(/\r\n/g, '\n').replace(/^\n+/, '').replace(/\n+$/, '');
  if (index === -1) {
    const prefix = normalized.trimEnd();
    const heading = title || 'Mục mới';
    const block = cleanBody ? `## ${heading}\n\n${cleanBody}\n` : `## ${heading}\n`;
    return prefix ? `${prefix}\n\n${block}` : block;
  }
  const parsed = splitSections(normalized);
  const target = parsed.sections[index];
  if (!target) return normalized;
  const finalTitle = title || target.title;
  const sep = index < parsed.sections.length - 1 ? '\n\n' : '\n';
  const chunk = cleanBody ? `## ${finalTitle}\n\n${cleanBody}${sep}` : `## ${finalTitle}${sep}`;
  let preamble = parsed.preamble;
  if (index === 0 && preamble && !preamble.endsWith('\n')) preamble += '\n\n';
  const parts = parsed.sections.map((sec, idx) => (idx === index ? chunk : `${sec.headingLine}${sec.rawBody}`));
  return preamble + parts.join('');
}

function renderEditCard(file) {
  const modeButton = (mode, label) => `<button type="button" class="chip" data-edit-mode="${mode}" aria-pressed="${state.editMode === mode}">${label}</button>`;
  return `<section class="paper-card profile-doc" data-editing="true" id="file-${escapeHTML(file.name)}" aria-label="${escapeHTML(file.name)}">
    <div class="profile-doc-head">
      <div>
        <div class="profile-doc-title"><h2>${escapeHTML(file.title)}</h2><code class="tag">${escapeHTML(file.name)}</code></div>
        <p class="page-muted">${escapeHTML(file.description)}</p>
      </div>
      <div class="page-actions">
        <span class="tag is-warn" id="edit-dirty"${isEditDirty() ? '' : ' hidden'}>Chưa lưu</span>
        <div class="chip-list profile-edit-modes" role="group" aria-label="Chế độ soạn thảo">${modeButton('write', 'Viết')}${modeButton('split', 'Song song')}${modeButton('preview', 'Xem trước')}</div>
      </div>
    </div>
    <form class="profile-inline-editor" id="edit-form" data-mode="${escapeHTML(state.editMode)}">
      <input type="hidden" id="edit-name" value="${escapeHTML(file.name)}">
      <div class="profile-editor-panes">
        <div class="profile-editor-write">
          <label class="sr-only" for="edit-content">Nội dung ${escapeHTML(file.name)}</label>
          <textarea id="edit-content" spellcheck="false"></textarea>
        </div>
        <div class="profile-editor-preview">
          <p class="fold-note">Xem trước</p>
          <article class="markdown-body profile-content" id="edit-preview"></article>
        </div>
      </div>
      <p class="page-status notice" id="edit-status" role="status" hidden></p>
      <div class="profile-editor-footer">
        <button class="primary-action" type="submit" id="edit-save">Lưu file</button>
        <button class="quiet-button" type="button" id="edit-cancel">Hủy</button>
        <span class="profile-editor-hint" id="edit-meta"></span>
      </div>
    </form>
  </section>`;
}

function renderSectionEditorForm(isNew) {
  return `<form class="profile-form" id="section-edit-form">
    <label class="field">
      <span>Tên mục</span>
      <input id="section-edit-title" type="text" autocomplete="off" placeholder="Ví dụ: Thói quen làm việc">
    </label>
    <label class="field">
      <span>Nội dung markdown</span>
      <textarea id="section-edit-body" spellcheck="false" placeholder="Ghi ý chính dạng gạch đầu dòng hoặc đoạn ngắn..."></textarea>
    </label>
    <p class="page-status notice" id="section-edit-status" role="status" hidden></p>
    <div class="profile-editor-footer">
      <button class="primary-action" type="submit" id="section-edit-save">${isNew ? 'Thêm mục' : 'Lưu mục'}</button>
      <button class="quiet-button" type="button" id="section-edit-cancel">Hủy</button>
      <span class="profile-editor-hint">Ctrl+S lưu</span>
    </div>
  </form>`;
}

function renderSectionCard(sec, isEditingSection) {
  if (isEditingSection) {
    return `<article class="profile-section-edit" data-editing="true" data-section-index="${sec.index}">
      <h3>${escapeHTML(sec.title)}</h3>
      ${renderSectionEditorForm(false)}
    </article>`;
  }
  const hasVisible = hasVisibleMarkdown(sec.editBody);
  const isOpen = state.openSections.has(sec.index);
  return `<details class="fold"${hasVisible ? '' : ' data-empty="true"'} data-section-index="${sec.index}"${isOpen ? ' open' : ''}>
    <summary>
      ${icon('chevron')}
      <h3 class="fold-title">${escapeHTML(sec.title)}</h3>
      ${hasVisible ? '' : '<span class="fold-note">Trống</span>'}
    </summary>
    <div class="fold-body">
      ${hasVisible
        ? `<div class="markdown-body">${contentHtml(sec.editBody)}</div>`
        : '<p class="page-muted">Chưa có nội dung — nhấn Sửa để điền.</p>'}
      <div class="fold-foot">
        <button class="quiet-button" type="button" data-edit-section="${sec.index}"${state.busy ? ' disabled' : ''}>Sửa</button>
      </div>
    </div>
  </details>`;
}

function bindSectionEditor() {
  const form = $('#section-edit-form'), titleEl = $('#section-edit-title'),
    bodyEl = $('#section-edit-body'), cancel = $('#section-edit-cancel');
  if (!form || !bodyEl || !state.sectionEdit) return;
  if (titleEl) {
    titleEl.value = state.sectionEdit.title;
    titleEl.oninput = () => { if (state.sectionEdit) state.sectionEdit.title = titleEl.value; };
  }
  bodyEl.value = state.sectionEdit.body;
  bodyEl.oninput = () => { if (state.sectionEdit) state.sectionEdit.body = bodyEl.value; };
  form.onsubmit = submitSectionEdit;
  if (cancel) cancel.onclick = () => closeSectionEdit();
  const onKey = e => {
    if ((e.ctrlKey || e.metaKey) && String(e.key || '').toLowerCase() === 's') {
      e.preventDefault();
      void submitSectionEdit(e);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      closeSectionEdit();
    }
  };
  bodyEl.onkeydown = onKey;
  if (titleEl) titleEl.onkeydown = onKey;
}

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

function mcpStatusLabel(st) {
  if (!st) return { text: 'Chưa khởi động', cls: '' };
  if (st.live) return { text: `Đang chạy (${st.toolCount || 0} tool)`, cls: 'is-ok' };
  if (st.status === 'vault_locked') return { text: 'Chờ mở khóa két', cls: 'is-warn' };
  if (st.status === 'key_missing' || st.status === 'key_denied' || st.status === 'key_expired') return { text: 'Chờ chìa khóa', cls: 'is-warn' };
  return { text: st.status || 'Lỗi', cls: 'is-danger' };
}

const tagRow = targets => `<div class="inline-row">${(targets || []).map(t => `<span class="tag">${escapeHTML(t)}</span>`).join('')}</div>`;
function ownedKeyRow(item) {
  const keyId = escapeHTML(item.key_id), grants = (item.grants || []).map(g => `<li><span>Chia sẻ cho <strong>${escapeHTML(g.grantee_bot_id)}</strong> · <code>${escapeHTML((g.targets || []).join(', '))}</code></span><button type="button" class="quiet-button" data-revoke-grant data-key-id="${keyId}" data-grantee-id="${escapeHTML(g.grantee_bot_id)}">Thu hồi</button></li>`).join('');
  return `<article class="bot-key-row">
    <div class="bot-key-top">
      <div class="inline-row"><strong>${escapeHTML(item.label || item.key_id)}</strong><code>${escapeHTML(item.handle)}</code><span class="tag">${item.storage === 'ram' ? 'Chỉ RAM' : 'Két mã hóa'}</span>${item.expires_at ? `<span class="tag">Hết hạn: ${escapeHTML(item.expires_at.slice(0, 16).replace('T', ' '))}</span>` : ''}</div>
      <button type="button" class="quiet-button is-danger" data-delete-key="${keyId}">Xóa</button>
    </div>
    ${tagRow(item.targets)}
    ${grants ? `<ul class="bot-grant-list">${grants}</ul>` : ''}
  </article>`;
}
function sharedKeyRow(item) {
  return `<article class="bot-key-row">
    <div class="inline-row"><strong>${escapeHTML(item.label || item.key_id)}</strong><code>${escapeHTML(item.handle)}</code><span class="tag">Của ${escapeHTML(item.owner_bot_id)}</span><span class="tag">Chỉ được dùng</span></div>
    ${tagRow(item.targets)}
  </article>`;
}
function mcpRow(name, cfg, status) {
  const st = mcpStatusLabel(status), env = Object.entries(cfg.env || {}).map(([k, v]) => `<code>${escapeHTML(k)}=${escapeHTML(v || '(ẩn)')}</code>`).join(' ');
  return `<article class="bot-key-row">
    <div class="bot-key-top">
      <div class="inline-row"><strong>${escapeHTML(name)}</strong><span class="tag ${st.cls}">${escapeHTML(st.text)}</span></div>
      <button type="button" class="quiet-button is-danger" data-delete-mcp="${escapeHTML(name)}">Xóa</button>
    </div>
    <div class="bot-mcp-cmd"><code>${escapeHTML([cfg.command, ...(cfg.args || [])].filter(Boolean).join(' '))}</code></div>
    ${env ? `<div class="bot-mcp-env">${env}</div>` : ''}
  </article>`;
}
function ruleRow(rule, index) {
  return `<article class="bot-key-row">
    <div class="bot-key-top">
      <div class="bot-mcp-cmd"><code class="exact-text">${exactHTML(rule.command || '')}</code></div>
      <button type="button" class="quiet-button is-danger" data-delete-rule="${index}">Xóa</button>
    </div>
    <div class="bot-mcp-env">Thư mục: <code class="exact-text">${exactHTML(rule.cwd || '')}</code></div>
  </article>`;
}
/** The bot asks for keys and proposes MCP servers in its own chat. The profile only shows what it holds, to look at or take back, so a bot with nothing shows nothing. */
function renderBotAccess() {
  const panel = $('#bot-access'), { keys, mcp, rules, error, rulesError } = botVault;
  if (!panel) return;
  const owned = keys?.owned || [], shared = keys?.shared || [], servers = Object.entries(mcp?.mcpServers || {});
  const ruleList = Array.isArray(rules) ? rules : [];
  const part = (title, rows) => (rows.length ? `<section class="bot-keyring"><p class="page-muted">${title}</p>${rows.join('')}</section>` : '');
  const rulesPart = rulesError
    ? `<section class="bot-keyring"><p class="page-muted">Lệnh luôn cho phép</p><p class="page-muted">${escapeHTML(rulesError)}</p></section>`
    : part('Lệnh luôn cho phép', ruleList.map(ruleRow));
  const count = [[owned.length + shared.length, 'khóa'], [servers.length, 'MCP'], [ruleList.length, 'lệnh']].filter(([n]) => n).map(([n, what]) => `${n} ${what}`).join(' · ');
  panel.hidden = !count && !error && !rulesError;
  $('#bot-access-count').textContent = count;
  $('#bot-access-body').innerHTML = `${error ? `<p class="page-muted">${escapeHTML(error)}</p>` : ''}${part('Khóa của bot', owned.map(ownedKeyRow))}${part('Khóa được chia sẻ', shared.map(sharedKeyRow))}${part('MCP riêng', servers.map(([name, cfg]) => mcpRow(name, cfg || {}, mcp.statuses?.[name])))}${rulesPart}`;
}

async function loadBotSecurity(botId) {
  const seq = ++botVault.seq;
  botVault.bot = botId;
  botVault.loading = true;
  botVault.error = '';
  botVault.rulesError = '';
  const [keysRes, mcpRes, rulesRes] = await Promise.allSettled([
    getJson(`/api/bots/${encodeURIComponent(botId)}/keys`),
    getJson(`/api/bots/${encodeURIComponent(botId)}/mcp`),
    getJson(`/api/bots/${encodeURIComponent(botId)}/commands/rules`),
  ]);
  if (seq !== botVault.seq || state.tab !== botId) return;
  botVault.loading = false;
  botVault.keys = keysRes.status === 'fulfilled' ? keysRes.value : null;
  botVault.mcp = mcpRes.status === 'fulfilled' ? mcpRes.value : null;
  botVault.rules = rulesRes.status === 'fulfilled' ? (rulesRes.value?.rules || []) : null;
  const failed = [keysRes, mcpRes].find(res => res.status === 'rejected');
  if (failed) botVault.error = `Không tải được đủ khóa và MCP: ${failed.reason?.message || 'máy chủ bận'}`;
  if (rulesRes.status === 'rejected') botVault.rulesError = `Không tải được lệnh luôn cho phép: ${rulesRes.reason?.message || 'máy chủ bận'}`;
  renderBotAccess();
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
  if (!botCatalog) void loadBotCatalog();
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

function openEdit(name, opener) {
  const file = state.files.find(f => f.name === name);
  if (!file) return false;
  if (((state.editing && state.editing !== name) || state.sectionEdit) && !confirmDiscardEdit()) return false;
  state.sectionEdit = null;
  state.opener = opener;
  state.doc = file.name;
  state.editing = file.name;
  state.editBase = file.content;
  state.editDraft = file.content;
  state.editMode = defaultEditMode();
  setStatus(el.status, '');
  renderContent();
  $('#edit-content')?.focus();
  return true;
}

function openSectionEdit(fileName, index, opener) {
  const file = state.files.find(f => f.name === fileName);
  if (!file) return false;
  const same = state.sectionEdit && state.sectionEdit.file === fileName && state.sectionEdit.index === index;
  if (!same && (state.editing || state.sectionEdit) && !confirmDiscardEdit()) return false;
  state.editing = ''; state.editBase = ''; state.editDraft = '';
  state.opener = opener;
  state.doc = file.name;
  let initTitle = '';
  let initBody = '';
  if (index >= 0) {
    const sec = splitSections(file.content).sections[index];
    if (!sec) return false;
    initTitle = sec.title;
    initBody = sec.editBody;
    state.openSections.add(index);
  }
  state.sectionEdit = {
    file: file.name, index,
    baseTitle: initTitle, baseBody: initBody,
    title: initTitle, body: initBody,
  };
  setStatus(el.status, '');
  renderContent();
  (index === -1 ? $('#section-edit-title') : $('#section-edit-body'))?.focus();
  return true;
}

function closeSectionEdit({ force = false, restoreFocus = true } = {}) {
  if (!state.sectionEdit) return false;
  if (!force && !confirmDiscardEdit()) return false;
  const { file, index } = state.sectionEdit;
  state.sectionEdit = null;
  renderContent();
  if (restoreFocus) {
    const target = index >= 0
      ? el.root.querySelector(`[data-edit-section="${index}"]`)
      : el.root.querySelector(`[data-add-section="${file}"]`);
    (target || state.opener)?.focus?.();
  }
  return true;
}

async function submitSectionEdit(e) {
  e?.preventDefault?.();
  if (state.busy || !state.sectionEdit) return false;
  const se = state.sectionEdit;
  const file = state.files.find(f => f.name === se.file);
  if (!file) return false;
  const title = ($('#section-edit-title')?.value ?? se.title).trim();
  const body = $('#section-edit-body')?.value ?? se.body;
  se.title = title;
  se.body = body;
  if (!title) {
    setStatus($('#section-edit-status'), 'Vui lòng nhập tiêu đề mục.', 's-error');
    $('#section-edit-title')?.focus();
    return false;
  }
  const content = mergeSection(file.content, se.index, title, body);
  const savedIndex = se.index >= 0 ? se.index : splitSections(content).sections.length - 1;
  setBusy(true);
  setStatus($('#section-edit-status'), 'Đang lưu…');
  let focusAfterSave = null;
  try {
    await postJson('/api/memory/canonical', { name: file.name, content });
    file.content = content;
    state.sectionEdit = null;
    state.openSections.add(savedIndex);
    const reloaded = await loadFiles();
    if (!reloaded) renderContent();
    const nextOpener = [...el.root.querySelectorAll('[data-edit-section]')]
      .find(btn => Number(btn.dataset.editSection) === savedIndex);
    if (nextOpener) { state.opener = nextOpener; focusAfterSave = nextOpener; }
    setStatus(
      el.status,
      reloaded ? `Đã lưu ${file.name}.` : `Đã lưu ${file.name}, nhưng chưa tải lại được hồ sơ.`,
      reloaded ? 's-ok' : 's-error',
    );
    return true;
  } catch (err) {
    setStatus($('#section-edit-status'), 'Không lưu được mục: ' + err.message, 's-error');
    return false;
  } finally {
    setBusy(false);
    focusAfterSave?.focus();
  }
}

function closeEdit({ force = false, restoreFocus = true } = {}) {
  if (!state.editing) return false;
  if (!force && !confirmDiscardEdit()) return false;
  const edited = state.editing;
  state.editing = ''; state.editBase = ''; state.editDraft = '';
  renderContent();
  if (restoreFocus) {
    const target = el.root.querySelector(`[data-edit="${edited}"]`) || state.opener;
    target?.focus?.();
  }
  return true;
}

function setEditMode(mode) {
  if (!['write', 'split', 'preview'].includes(mode)) return;
  state.editMode = mode;
  const form = $('#edit-form');
  if (form) form.dataset.mode = mode;
  $$('[data-edit-mode]', el.root).forEach(btn => btn.setAttribute('aria-pressed', String(btn.dataset.editMode === mode)));
  if (mode !== 'write') paintEditPreview();
}

async function submitEdit(e) {
  e?.preventDefault?.();
  if (state.busy) return false;
  const name = $('#edit-name')?.value || state.editing;
  const content = $('#edit-content')?.value ?? state.editDraft;
  state.editDraft = content;
  if (!content.trim() && !confirm(`Xoá trắng nội dung “${name}”?`)) return false;
  setBusy(true);
  setStatus($('#edit-status'), 'Đang lưu…');
  let focusAfterSave = null;
  try {
    await postJson('/api/memory/canonical', { name, content });
    const targetFile = state.files.find(f => f.name === name);
    if (targetFile) targetFile.content = content;
    state.editing = ''; state.editBase = ''; state.editDraft = '';
    state.openSections.clear();
    const reloaded = await loadFiles();
    if (!reloaded) renderContent();
    const nextOpener = [...el.root.querySelectorAll('[data-edit]')].find(button => button.dataset.edit === name);
    if (nextOpener) { state.opener = nextOpener; focusAfterSave = nextOpener; }
    setStatus(
      el.status,
      reloaded ? `Đã lưu ${name}.` : `Đã lưu ${name}, nhưng chưa tải lại được hồ sơ.`,
      reloaded ? 's-ok' : 's-error',
    );
    return true;
  } catch (err) {
    setStatus($('#edit-status'), 'Không lưu được file: ' + err.message, 's-error');
    return false;
  } finally {
    setBusy(false);
    focusAfterSave?.focus();
  }
}

window.addEventListener('thyca:config-saved', () => {
  if (botCfg.savingFor || !ctx.isActive()) { botCatalogDirty = true; return; }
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
  const revokeBtn = e.target.closest('[data-revoke-grant]');
  if (revokeBtn && state.tab) {
    const keyId = revokeBtn.dataset.keyId;
    const grantee = revokeBtn.dataset.granteeId;
    revokeBtn.disabled = true;
    try {
      await removeJson(`/api/bots/${encodeURIComponent(state.tab)}/keys/${encodeURIComponent(keyId)}/grants/${encodeURIComponent(grantee)}`);
      toast(`Đã thu hồi quyền dùng ${keyId} của ${grantee}.`);
      await loadBotSecurity(state.tab);
    } catch (err) {
      revokeBtn.disabled = false;
      toast(err?.message || 'Thu hồi thất bại.');
    }
    return;
  }
  const delKeyBtn = e.target.closest('[data-delete-key]');
  if (delKeyBtn && state.tab) {
    const keyId = delKeyBtn.dataset.deleteKey;
    if (!window.confirm(`Xóa chìa khóa “${keyId}” của ${state.tab}? Mọi lượt chia sẻ liên quan cũng sẽ bị thu hồi.`)) return;
    delKeyBtn.disabled = true;
    try {
      await removeJson(`/api/bots/${encodeURIComponent(state.tab)}/keys/${encodeURIComponent(keyId)}`);
      toast(`Đã xóa chìa khóa ${keyId}.`);
      await loadBotSecurity(state.tab);
    } catch (err) {
      delKeyBtn.disabled = false;
      toast(err?.message || 'Xóa chìa khóa thất bại.');
    }
    return;
  }
  const delMcpBtn = e.target.closest('[data-delete-mcp]');
  if (delMcpBtn && state.tab) {
    const name = delMcpBtn.dataset.deleteMcp;
    const current = { ...(botVault.mcp?.mcpServers || {}) };
    delete current[name];
    delMcpBtn.disabled = true;
    try {
      await postJson(`/api/bots/${encodeURIComponent(state.tab)}/mcp`, { mcpServers: current });
      toast(`Đã xóa MCP riêng “${name}”.`);
      await loadBotSecurity(state.tab);
      scheduleRosterSync();
    } catch (err) {
      delMcpBtn.disabled = false;
      toast(err?.message || 'Xóa MCP thất bại.');
    }
    return;
  }
  const delRuleBtn = e.target.closest('[data-delete-rule]');
  if (delRuleBtn && state.tab) {
    const rule = (botVault.rules || [])[Number(delRuleBtn.dataset.deleteRule)];
    if (!rule) return;
    delRuleBtn.disabled = true;
    try {
      await getJson(`/api/bots/${encodeURIComponent(state.tab)}/commands/rules`, {
        method: 'DELETE', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ command: rule.command, cwd: rule.cwd }),
      });
      toast('Đã xóa lệnh luôn cho phép.');
      await loadBotSecurity(state.tab);
    } catch (err) {
      delRuleBtn.disabled = false;
      toast(err?.message || 'Xóa lệnh luôn cho phép thất bại.');
    }
  }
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
  return { ready, selectBot, loadConversation, actionLabel: (_id, name) => `Hồ sơ của ${name}`, onLeave() { retainBotSettingsDraft(); }, onEnter() { if (botCatalogDirty && !botCfg.savingFor) { botCatalogDirty = false; void loadBotCatalog(); } }, onRoute(route) { handleRoute(route); } };
} });

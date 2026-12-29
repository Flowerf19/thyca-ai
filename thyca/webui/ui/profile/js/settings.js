const ProfileSettings = page => {
  const { $, state, ctx } = page;

const BOT_LIMIT_DEFS = [
  { key: 'loopMax', label: 'Số vòng agent tối đa', min: 1, max: 200, def: 200 },
  { key: 'hotTailKB', label: 'Dung lượng nhớ nóng (KB)', min: 1, max: 64, def: 4 },
  { key: 'contextTokens', label: 'Ngữ cảnh (token)', min: 32000, max: 1000000, def: 272000 },
  { key: 'softTimeoutS', label: 'Soft timeout chờ tool (giây)', min: 1, max: 300, def: 60 },
];

let botCatalog = null;
let botCatalogError = '';
let botSchemaChoices = ['low', 'medium', 'high', 'xhigh', 'max'];
let botLimitDefs = BOT_LIMIT_DEFS.map(item => ({ ...item }));
let botCatalogSeq = 0;
let botCatalogDirty = false;
const botCfg = { bot: '', settings: null, seq: 0, loading: false, savingFor: null, error: '' };
let botLoadedCfg = null;
const botDrafts = new Map();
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

  return {
    botCfg,
    botDrafts,
    get botCatalog() { return botCatalog; },
    isCatalogDirty() { return botCatalogDirty; },
    setCatalogDirty(value) { botCatalogDirty = value; },
    retainBotSettingsDraft,
    fillBotSettingsFields,
    renderBotSettingsForm,
    loadBotCatalog,
    loadBotSettings,
    submitBotSettings,
  };
};

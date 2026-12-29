const ProfileEditor = page => {
  const { $, $$, el, state, contentHtml, setStatus, setBusy, renderContent, loadFiles } = page;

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

  return {
    confirmDiscardEdit,
    renderEditCard,
    bindInlineEditor,
    hasVisibleMarkdown,
    splitSections,
    renderSectionCard,
    renderSectionEditorForm,
    bindSectionEditor,
    openEdit,
    openSectionEdit,
    closeSectionEdit,
    setEditMode,
    closeEdit,
    submitSectionEdit,
    submitEdit,
  };
};

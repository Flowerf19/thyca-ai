'use strict';

function field(label, control, hint = '') {
  return `<label class="field"><span>${escapeHTML(label)}</span>${control}${hint ? `<small>${escapeHTML(hint)}</small>` : ''}</label>`;
}

function selectField(label, options, attributes = '') {
  const items = Array.isArray(options)
    ? options.map(o => `<option value="${escapeHTML(String(o.value))}"${o.selected ? ' selected' : ''}>${escapeHTML(String(o.label))}</option>`).join('')
    : options;
  const control = `<span class="select-box"><select${attributes ? ' ' + attributes : ''}>${items}</select><svg class="icon" aria-hidden="true"><use href="#i-chevron"/></svg></span>`;
  return field(label, control);
}

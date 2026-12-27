'use strict';

function statusLine(attributes = '') {
  return `<p class="status"${attributes ? ' ' + attributes : ''} role="status" hidden></p>`;
}

function showStatus(el, text, tone = '') {
  if (!el) return;
  el.textContent = text || '';
  el.classList.remove('s-ok', 's-warn', 's-error');
  if (tone) el.classList.add(`s-${tone}`);
  el.hidden = !text;
}

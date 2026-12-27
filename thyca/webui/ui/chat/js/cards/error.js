'use strict';

function renderErrorCard(card, botId, answered) {
  const steps = [];
  for (const step of Array.isArray(card.progress) ? card.progress : []) {
    const label = typeof step === 'string' ? step.trim() : String(step?.label || '').trim();
    if (!label) continue;
    const state = typeof step === 'object' ? String(step.state || '') : '';
    const mark = state === 'done' ? '\u2713' : state === 'stuck' ? '!' : '\u25cb';
    steps.push(`<li class="card-progress-row is-${escapeHTML(state || 'todo')}"><span class="card-progress-mark" aria-hidden="true">${mark}</span>${escapeHTML(label)}</li>`);
  }
  const hint = typeof card.hint === 'string' && card.hint.trim()
    ? `<p class="card-sub">${escapeHTML(card.hint.trim())}</p>` : '';
  const hook = (option, label) => `data-card-label="${escapeHTML(label)}"`;
  return `<section class="user-card card-error" aria-label="Bot gặp lỗi"><h3>Làm dở tới đâu</h3><ul class="card-progress">${steps.join('')}</ul><h3>Làm tiếp thế nào?</h3>${hint}${cardChoices(card, answered, botId, hook)}</section>`;
}

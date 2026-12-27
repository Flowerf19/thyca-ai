'use strict';

function cardLabelOf(option) {
  const label = typeof option === 'string' ? option : String(option?.label || option?.id || '');
  return label.trim();
}
function cardChoices(card, answered, botId, choiceHook) {
  const options = Array.isArray(card.options) ? card.options
    : Array.isArray(card.choices) ? card.choices : [];
  const chips = [];
  for (const option of options) {
    const label = cardLabelOf(option);
    if (!label) continue;
    chips.push(`<button type="button" class="card-choice"${answered ? ' disabled' : ''} data-card-bot="${escapeHTML(botId)}" ${choiceHook(option, label)}>${escapeHTML(label)}</button>`);
  }
  if (!chips.length) return '';
  return `<div class="card-choices">${chips.join('')}</div>`;
}
function renderQuestionCard(card, botId, answered) {
  const title = String(card.title || 'Chọn một cách');
  const sub = typeof card.subtitle === 'string' && card.subtitle.trim()
    ? `<p class="card-sub">${escapeHTML(card.subtitle.trim())}</p>` : '';
  const hook = (option, label) => card.private_followup?.pending_id
    ? `data-pf-choice="${escapeHTML(String(option?.id || label))}" data-pending-id="${escapeHTML(String(card.private_followup.pending_id))}" data-revision="${escapeHTML(String(card.private_followup.revision ?? ''))}"`
    : `data-card-label="${escapeHTML(label)}"`;
  return `<section class="user-card card-question" aria-label="${escapeHTML(title)}"><h3>${escapeHTML(title)}</h3>${sub}${cardChoices(card, answered, botId, hook)}</section>`;
}

cardClickActions.set('[data-card-label]', chip => { answerCardLabel(chip.dataset.cardLabel, chip); });
cardClickActions.set('[data-pf-choice]', chip => { void decidePrivateFollowup(chip.dataset.pendingId, chip.dataset.revision, chip.dataset.pfChoice, chip); });

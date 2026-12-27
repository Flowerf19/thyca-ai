'use strict';

function setSecretShown(input, show) {
  if (!input) return;
  input.type = show ? 'text' : 'password';
  const button = input.closest('.secret-field')?.querySelector('button');
  if (!button) return;
  button.textContent = show ? 'Ẩn' : 'Hiện';
  button.setAttribute('aria-pressed', String(show));
  if (button.dataset.secretName) button.setAttribute('aria-label', `${button.textContent} ${button.dataset.secretName}`);
}

function hideSecret(input) {
  setSecretShown(input, false);
}

function bindSecretToggle(input, button, { onToggle, onReset, resetOnBlur = true } = {}) {
  if (!input || !button) return;
  button.addEventListener('click', () => {
    const show = input.type === 'password';
    setSecretShown(input, show);
    onToggle?.(show);
  });
  if (resetOnBlur) input.addEventListener('blur', () => {
    setTimeout(() => {
      if (document.activeElement !== input && document.activeElement !== button) {
        hideSecret(input);
        onReset?.();
      }
    }, 0);
  });
}

function secretField(label, inputAttributes, hint = '') {
  const name = escapeHTML(label);
  const control = `<div class="secret-field"><input type="password" aria-label="${name}" ${inputAttributes}><button type="button" data-secret-toggle data-secret-name="${name}" aria-label="Hiện ${name}" aria-pressed="false">Hiện</button></div>`;
  return field(label, control, hint);
}

document.addEventListener('click', event => {
  const button = event.target.closest?.('[data-secret-toggle]');
  if (!button || button.disabled) return;
  const input = button.closest('.secret-field')?.querySelector('input');
  if (input) setSecretShown(input, input.type === 'password');
});

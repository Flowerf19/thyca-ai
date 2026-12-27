'use strict';

function setSecretShown(input, show, labels) {
  if (!input) return;
  input.type = show ? 'text' : 'password';
  const button = input.closest('.secret-field')?.querySelector('button');
  if (!button) return;
  button.textContent = show ? 'Ẩn' : 'Hiện';
  button.setAttribute('aria-pressed', String(show));
  if (labels) button.setAttribute('aria-label', show ? labels.show : labels.hide);
}

function hideSecret(input, labels) {
  setSecretShown(input, false, labels);
}

function bindSecretToggle(input, button, { labels, onToggle, onReset, resetOnBlur = true } = {}) {
  if (!input || !button) return;
  button.addEventListener('click', () => {
    const show = input.type === 'password';
    setSecretShown(input, show, labels);
    onToggle?.(show);
  });
  if (resetOnBlur) input.addEventListener('blur', () => {
    setTimeout(() => {
      if (document.activeElement !== input && document.activeElement !== button) {
        hideSecret(input, labels);
        onReset?.();
      }
    }, 0);
  });
}

function secretField(label, inputAttributes, hint = '') {
  const control = `<div class="secret-field"><input type="password" ${inputAttributes}><button type="button" data-secret-toggle aria-pressed="false">Hiện</button></div>`;
  return field(label, control, hint);
}

document.addEventListener('click', event => {
  const button = event.target.closest?.('[data-secret-toggle]');
  if (!button || button.disabled) return;
  const input = button.closest('.secret-field')?.querySelector('input');
  if (input) setSecretShown(input, input.type === 'password');
});

'use strict';

async function sendForm({ root, status, busyText = '', send, failText }) {
  const scope = root || status?.closest('form') || document;
  const controls = [...scope.querySelectorAll('input, select, button')];
  controls.forEach(control => { control.disabled = true; });
  showStatus(status, busyText, busyText ? 'ok' : '');
  try {
    await send();
    return true;
  } catch (err) {
    controls.forEach(control => { control.disabled = false; });
    showStatus(status, err?.message || failText, 'error');
    return false;
  }
}

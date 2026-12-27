'use strict';

function keyOptionSummary(targetsText, storage, ttl) {
  const place = storage === 'ram' ? 'Chỉ giữ tạm' : 'Lưu trong két';
  return `Dùng cho ${targetsText} · ${place} · ${durationLabel(ttl, 'Không giới hạn')}`;
}

function syncKeyOptionNote(card) {
  if (!card) return;
  const note = $('[data-key-options-note]', card);
  if (!note) return;
  const targets = $('[data-key-targets]', card)?.value || '';
  const storage = $('[data-key-storage]', card)?.value || 'vault';
  const ttl = $('[data-key-ttl]', card)?.value || '';
  note.textContent = keyOptionSummary(targets, storage, ttl);
}

document.addEventListener('input', event => {
  const input = event.target.closest?.('[data-key-targets]');
  if (input) syncKeyOptionNote(input.closest('.card-key-box'));
});
document.addEventListener('change', event => {
  const select = event.target.closest?.('[data-key-storage],[data-key-ttl]');
  if (select) syncKeyOptionNote(select.closest('.card-key-box'));
});

function renderKeyBoxCard(card, botId) {
  const reqId = String(card.request_id || '');
  const owner = String(card.bot_id || botId || '');
  const keyId = String(card.key_id || '');
  const label = String(card.label || keyId || 'Chìa khóa');
  const reason = String(card.reason || '');
  const targets = Array.isArray(card.targets) ? card.targets : [];
  const state = resolvedKeyRequests.get(reqId) || '';
  const attrs = `data-key-request-id="${escapeHTML(reqId)}" data-key-owner="${escapeHTML(owner)}"`;
  if (state === 'fulfilled') {
    return compactCard({ cls: 'card-key-box', attrs, ariaLabel: label, label, ok: true, text: 'Đã lưu chìa khóa' });
  }
  if (state === 'denied' || state === 'cancelled' || state === 'expired') {
    return compactCard({ cls: 'card-key-box', attrs, ariaLabel: label, label, ok: false, text: state === 'expired' ? 'Đã hết hạn' : 'Đã từ chối' });
  }
  const storageOptions = [
    { value: 'vault', label: 'Trong két', selected: true },
    { value: 'ram', label: 'Chỉ giữ tạm, tắt Thyca là mất' },
  ];
  const targetValue = escapeHTML(targets.join(', '));
  return `<section class="user-card card-key-box" ${attrs} aria-label="${escapeHTML(label)}">
    <header class="card-top"><h3>${icon('key')}<span>${escapeHTML(label)}</span></h3></header>
    ${reason ? `<p class="card-sub">${escapeHTML(reason)}</p>` : ''}
    <form class="card-form" data-key-box-form data-request-id="${escapeHTML(reqId)}" data-bot-id="${escapeHTML(owner)}" data-key-id="${escapeHTML(keyId)}" data-label="${escapeHTML(label)}" novalidate>
      ${secretField('API key hoặc token', 'autocomplete="off" data-key-value placeholder="Dán API key hoặc token…" required', 'Gửi thẳng vào két, không lưu trong tin nhắn.')}
      <details class="fold"><summary><svg class="icon" aria-hidden="true"><use href="#i-chevron"/></svg><span class="fold-title">Tùy chọn</span> <span class="card-option-note" data-key-options-note>${escapeHTML(keyOptionSummary(targets.join(', '), 'vault', ''))}</span></summary>
        <div class="fold-body card-form">
          ${field('Dùng cho', `<input type="text" autocomplete="off" data-key-targets value="${targetValue}" placeholder="mcp:discord, tool:web_fetch">`, 'Mỗi mục cách nhau bằng dấu phẩy, ví dụ mcp:discord.')}
          ${selectField('Nơi lưu', storageOptions, 'data-key-storage')}
          ${selectField('Thời hạn', durationOptions('', 'Không giới hạn'), 'data-key-ttl')}
          <p class="card-sub">Mã để bot gọi: <code>{{key:${escapeHTML(keyId)}}}</code></p>
        </div>
      </details>
      ${statusLine('data-key-status')}
      <div class="card-actions"><button type="submit" class="primary-action" data-key-submit>Cấp chìa khóa</button><button type="button" class="quiet-button" data-key-deny>Từ chối</button></div>
    </form>
  </section>`;
}

function clearKeyInput(form) {
  const input = $('[data-key-value]', form);
  if (input) input.value = '';
  hideSecret(input);
}

async function submitKeyBoxForm(form) {
  const reqId = form.dataset.requestId || '';
  const botId = form.dataset.botId || '';
  const keyId = form.dataset.keyId || '';
  const label = form.dataset.label || keyId;
  const valInput = $('[data-key-value]', form);
  const targetsInput = $('[data-key-targets]', form);
  const statusEl = $('[data-key-status]', form);
  const value = valInput?.value || '';
  clearKeyInput(form);
  if (!value) {
    showStatus(statusEl, 'Vui lòng nhập API key hoặc token.', 'error');
    valInput?.focus();
    return false;
  }
  const targets = parseKeyTargets(targetsInput?.value || '');
  if (!targets.length) {
    const fold = $('details.fold', form);
    if (fold) fold.open = true;
    showStatus(statusEl, 'Vui lòng nhập ít nhất một nơi được phép dùng (ví dụ: mcp:discord).', 'error');
    targetsInput?.focus();
    return false;
  }
  const storageEl = $('[data-key-storage]', form);
  const ttlEl = $('[data-key-ttl]', form);
  const ttlSeconds = ttlEl?.value ? Number(ttlEl.value) : null;
  const ok = await sendForm({
    root: cardRoot(form), status: statusEl, failText: 'Không lưu được chìa khóa.',
    send: () => postJson(`/api/bots/${encodeURIComponent(botId)}/keys/fulfill`, {
      request_id: reqId, value, targets,
      storage: storageEl ? storageEl.value : 'vault',
      ttl_mode: ttlSeconds ? 'fixed' : 'persistent', ttl_seconds: ttlSeconds,
    }),
  });
  if (!ok) return false;
  resolvedKeyRequests.set(reqId, 'fulfilled');
  redrawCard('key', reqId, renderKeyBoxCard({ request_id: reqId, bot_id: botId, key_id: keyId, label }, botId));
  toast('Đã lưu chìa khóa.');
  wakeBotAfterToolAction(botId, `Đã lưu chìa khóa ${keyDescription(label, keyId)} (phạm vi: ${targets.join(', ')}). Tiếp tục nhé.`);
  return true;
}

async function denyKeyBoxForm(form) {
  const reqId = form.dataset.requestId || '';
  const botId = form.dataset.botId || '';
  const keyId = form.dataset.keyId || '';
  const label = form.dataset.label || keyId;
  clearKeyInput(form);
  const ok = await sendForm({
    root: cardRoot(form), status: $('[data-key-status]', form), failText: 'Thao tác thất bại.',
    send: () => postJson(`/api/bots/${encodeURIComponent(botId)}/keys/deny`, { request_id: reqId }),
  });
  if (!ok) return false;
  resolvedKeyRequests.set(reqId, 'denied');
  redrawCard('key', reqId, renderKeyBoxCard({ request_id: reqId, bot_id: botId, key_id: keyId, label }, botId));
  toast('Đã từ chối yêu cầu chìa khóa.');
  wakeBotAfterToolAction(botId, `Mình đã từ chối cấp chìa khóa ${keyDescription(label, keyId)}.`);
  return true;
}

cardClickActions.set('[data-key-deny]', button => {
  const form = button.closest('[data-key-box-form]');
  if (form) void denyKeyBoxForm(form);
});
cardSubmitActions.set('[data-key-box-form]', form => { void submitKeyBoxForm(form); });

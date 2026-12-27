'use strict';

function renderKeyShareCard(card, botId) {
  const reqId = String(card.request_id || '');
  const owner = String(card.owner_bot_id || botId || '');
  const keyId = String(card.key_id || '');
  const grantee = String(card.grantee_bot_id || '');
  const reason = String(card.reason || '');
  const targets = Array.isArray(card.targets) ? card.targets : [];
  const ttl = Number.isInteger(card.ttl_seconds) ? String(card.ttl_seconds) : '';
  const state = resolvedShareRequests.get(reqId) || '';
  const handle = `{{key:${owner}/${keyId}}}`;
  const granteeName = peerDisplayName(grantee);
  const shareLabel = keyId ? `Chia sẻ “${keyId}” cho ${granteeName}` : `Chia sẻ cho ${granteeName}`;
  const attrs = `data-share-request-id="${escapeHTML(reqId)}" data-share-owner="${escapeHTML(owner)}"`;
  if (state === 'approved') {
    return compactCard({ cls: 'card-key-share', attrs, ariaLabel: 'Chia sẻ chìa khóa', label: shareLabel, ok: true, text: 'Đã chia sẻ' });
  }
  if (state === 'denied' || state === 'cancelled' || state === 'expired') {
    const msg = state === 'expired' ? 'Đã hết hạn' : 'Đã từ chối';
    return compactCard({ cls: 'card-key-share', attrs, ariaLabel: 'Chia sẻ chìa khóa', label: shareLabel, ok: false, text: msg });
  }
  return `<section class="user-card card-key-share" ${attrs} aria-label="Phê duyệt chia sẻ chìa khóa">
    <header class="card-top"><h3>${icon('key')}<span>Cho phép chia sẻ cho ${escapeHTML(granteeName)}?</span></h3><code>${escapeHTML(handle)}</code></header>
    ${reason ? `<p class="card-sub">${escapeHTML(reason)}</p>` : ''}
    <form class="card-form" data-share-approval-form data-request-id="${escapeHTML(reqId)}" data-owner-id="${escapeHTML(owner)}" data-key-id="${escapeHTML(keyId)}" data-grantee-id="${escapeHTML(grantee)}" novalidate>
      ${field('Dùng cho', `<input type="text" autocomplete="off" data-share-targets value="${escapeHTML(targets.join(', '))}">`, 'Chỉ một phần của những gì chìa khóa gốc cho phép.')}
      ${selectField('Thời hạn chia sẻ', durationOptions(ttl, 'Theo khóa gốc'), 'data-share-ttl')}
      ${statusLine('data-share-status')}
      <div class="card-actions"><button type="submit" class="primary-action" data-share-approve>Cho phép chia sẻ</button><button type="button" class="quiet-button" data-share-deny>Từ chối</button></div>
    </form>
  </section>`;
}

async function submitKeyShareForm(form) {
  const reqId = form.dataset.requestId || '';
  const owner = form.dataset.ownerId || '';
  const keyId = form.dataset.keyId || '';
  const grantee = form.dataset.granteeId || '';
  const targetsInput = $('[data-share-targets]', form);
  const ttlEl = $('[data-share-ttl]', form);
  const statusEl = $('[data-share-status]', form);
  const targets = parseKeyTargets(targetsInput?.value || '');
  if (!targets.length) {
    showStatus(statusEl, 'Vui lòng nhập ít nhất một nơi được phép dùng để chia sẻ.', 'error');
    targetsInput?.focus();
    return false;
  }
  const ttlSeconds = ttlEl?.value ? Number(ttlEl.value) : null;
  const ok = await sendForm({
    root: cardRoot(form), status: statusEl, failText: 'Không phê duyệt được chia sẻ.',
    send: () => postJson(`/api/bots/${encodeURIComponent(owner)}/keys/share/approve`, { request_id: reqId, targets, ttl_seconds: ttlSeconds }),
  });
  if (!ok) return false;
  resolvedShareRequests.set(reqId, 'approved');
  redrawCard('share', reqId, renderKeyShareCard({ request_id: reqId, owner_bot_id: owner, key_id: keyId, grantee_bot_id: grantee }, owner));
  const granteeName = peerDisplayName(grantee);
  toast(`Đã chia sẻ chìa khóa cho ${granteeName}.`);
  wakeBotAfterToolAction(owner, `Đã cho phép chia sẻ chìa khóa “${keyId}” cho ${granteeName} (phạm vi: ${targets.join(', ')}). Tiếp tục nhé.`);
  return true;
}

async function denyKeyShareForm(form) {
  const reqId = form.dataset.requestId || '';
  const owner = form.dataset.ownerId || '';
  const keyId = form.dataset.keyId || '';
  const grantee = form.dataset.granteeId || '';
  const ok = await sendForm({
    root: cardRoot(form), status: $('[data-share-status]', form), failText: 'Thao tác thất bại.',
    send: () => postJson(`/api/bots/${encodeURIComponent(owner)}/keys/share/deny`, { request_id: reqId }),
  });
  if (!ok) return false;
  resolvedShareRequests.set(reqId, 'denied');
  redrawCard('share', reqId, renderKeyShareCard({ request_id: reqId, owner_bot_id: owner, key_id: keyId, grantee_bot_id: grantee }, owner));
  const granteeName = peerDisplayName(grantee);
  toast('Đã từ chối chia sẻ chìa khóa.');
  wakeBotAfterToolAction(owner, `Mình đã từ chối chia sẻ chìa khóa “${keyId}” cho ${granteeName}.`);
  return true;
}

cardClickActions.set('[data-share-deny]', button => {
  const form = button.closest('[data-share-approval-form]');
  if (form) void denyKeyShareForm(form);
});
cardSubmitActions.set('[data-share-approval-form]', form => { void submitKeyShareForm(form); });
